"""The Surface side of the `clips` command. The Mac calls it over SSH; it never calls the Mac.

  python -m clips.run discover <link>       list the pages of the project that starts at this link
  python -m clips.run start <link> <name> [page ...]   start a run in the background (refused while another run is active)
  python -m clips.run redo <name> [clip ...]   redraw named clips of an earlier run (no names: those in redo.txt)
  python -m clips.run clips <name>          list the clips of an earlier run, one per line (CLIP <name> | <kind> | <summary>)
  python -m clips.run kill                  stop the run that is active, and everything it started (clips already finished are kept)
  python -m clips.run status                the state of the run, in plain words
  python -m clips.run poll                  the same for the Mac's collector, one fact per line
  python -m clips.run collected <name> <figure>   the Mac has a proven copy: delete the Surface copy

A run: download the page, fetch its fonts, read it, draw one figure at a time. Each finished clip is put in
~/clips-work/<name>/ready and the run waits there, with no time limit, until the Mac has collected it."""
import json, os, re, shutil, subprocess, sys, time, urllib.request

ROOT = os.path.expanduser("~/clips-work")
CURRENT = os.path.join(ROOT, "current")                        # holds the name of the latest run
FONT_DIR = os.path.expanduser("~/.local/share/fonts/clips")
BROWSER_PY = os.path.expanduser("~/measure-env/bin/python")   # Playwright and Chromium live here, apart from Manim
BROWSER = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Clips"}
ACTIVE = ("starting", "downloading the page", "fetching the fonts", "reading the page", "cooling", "drawing", "drawn",
          "waiting for the Mac", "waiting for approval")
NAME_OK = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def folder(name):
    return os.path.join(ROOT, name)


def load(name=None):
    """The status of a run (the latest one when no name is given), or None."""
    try:
        name = name or open(CURRENT).read().strip()
        return json.load(open(os.path.join(folder(name), "status.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save(status):
    status["updated"] = time.time()
    path = os.path.join(folder(status["name"]), "status.json")
    with open(path + ".part", "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=1)
    os.replace(path + ".part", path)


def alive(pid):
    """True only if that process is still a clips run (a number reused after a restart does not count)."""
    try:
        return b"clips.run" in open(f"/proc/{int(pid)}/cmdline", "rb").read()
    except (OSError, TypeError, ValueError):
        return False


def condition(status):
    """One word for the Mac: none, active, done, stopped, failed, or died (the run vanished without finishing)."""
    if not status:
        return "none"
    if status["state"] in ACTIVE:
        return "active" if alive(status.get("pid")) else "died"
    return status["state"]


def waiting_clips(name):
    try:
        return sorted(f[:-3] for f in os.listdir(os.path.join(folder(name), "ready")) if f.endswith(".ok"))
    except OSError:
        return []


# ---------------------------------------------------------------- fonts

def font_files(css):
    """(file name, address) for every font in a Google Fonts style sheet."""
    found = []
    for block in re.findall(r"@font-face\s*\{(.*?)\}", css, flags=re.S):
        family = re.search(r"font-family:\s*['\"]?([^;'\"]+)", block)
        address = re.search(r"url\((https://[^)]+?\.(ttf|otf))\)", block)
        if not family or not address:
            continue
        weight = (re.search(r"font-weight:\s*(\w+)", block) or [0, "400"])[1]
        style = (re.search(r"font-style:\s*(\w+)", block) or [0, "normal"])[1]
        base = re.sub(r"[^A-Za-z0-9]+", "", family.group(1))
        found.append((f"{base}-{weight}-{style}.{address.group(2)}", address.group(1)))
    return found


def fetch_fonts(link, notes):
    """Download the fonts named by the page's own font link. Ones already here are not downloaded again."""
    if not link:
        return
    try:
        # asked without a browser name, Google answers with plain .ttf files, which Manim can use
        css = urllib.request.urlopen(urllib.request.Request(link, headers={"User-Agent": "Clips"}), timeout=60).read().decode("utf-8", "replace")
        os.makedirs(FONT_DIR, exist_ok=True)
        new = 0
        for name, address in font_files(css):
            path = os.path.join(FONT_DIR, name)
            if os.path.exists(path):
                continue
            data = urllib.request.urlopen(urllib.request.Request(address, headers=BROWSER), timeout=120).read()
            with open(path + ".part", "wb") as f:
                f.write(data)
            os.replace(path + ".part", path)
            new += 1
        if new:
            subprocess.run(["fc-cache", "-f"], check=False, timeout=300)
    except Exception as problem:
        notes.append(f"The page's fonts could not be downloaded ({str(problem)[:120]}). Fonts already installed are used.")


def fetch_house_fonts(notes):
    """The two fonts of the house look (look.FONT_FILES), fetched once into the font folder; the Google Fonts style sheet is the fallback."""
    from . import look
    os.makedirs(FONT_DIR, exist_ok=True)
    new = failed = 0
    for name, address in look.FONT_FILES:
        path = os.path.join(FONT_DIR, name)
        if os.path.exists(path):
            continue
        try:
            data = urllib.request.urlopen(urllib.request.Request(address, headers=BROWSER), timeout=120).read()
            with open(path + ".part", "wb") as f:
                f.write(data)
            os.replace(path + ".part", path)
            new += 1
        except Exception:
            failed += 1
    if failed:
        fetch_fonts("https://fonts.googleapis.com/css2?family=Unbounded:wght@600;700&family=IBM+Plex+Mono:wght@400;500&display=swap", notes)
    elif new:
        subprocess.run(["fc-cache", "-f"], check=False, timeout=300)
    missing = missing_fonts(look.FONT_FAMILIES)
    if missing:
        notes.append(f'The house fonts {", ".join(missing)} are not installed on the Surface; the clips use stand-in fonts.')


def missing_fonts(names):
    """Of these font families, the ones this machine does not have."""
    try:
        listing = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, timeout=60).stdout.lower()
    except Exception:
        return []
    have = {part.strip() for line in listing.splitlines() for part in line.split(",")}
    return sorted(f for f in names if f and f.lower() not in have)


# ---------------------------------------------------------------- the browser

def browser_styles(link, here, notes):
    """What the page's own CSS gives every shape in its drawings (browser_read.py), or None if that could not be had.
    The run goes on without it: shapes then take their colours from their own attributes only, as before."""
    out = os.path.join(here, "styles.json")
    if not os.path.exists(BROWSER_PY):
        notes.append("The browser is not installed on the Surface, so the page's style rules were not read.")
        return None
    try:
        done = subprocess.run([BROWSER_PY, "-m", "clips.browser_read", link, out], capture_output=True, text=True, timeout=180,
                              cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if done.returncode:
            raise RuntimeError((done.stderr or done.stdout).strip()[-200:])
        return json.load(open(out, encoding="utf-8"))
    except Exception as problem:
        notes.append(f"The browser could not read the page ({str(problem).replace(chr(10), ' ')[:160]}); colours come from the shapes' own attributes.")
        return None


# ---------------------------------------------------------------- the run

def download(address):
    raw = urllib.request.urlopen(urllib.request.Request(address, headers=BROWSER), timeout=60)
    return raw.read().decode(raw.headers.get_content_charset() or "utf-8", "replace")


def work(link, name, *addresses):
    """One run: every page of the project is downloaded and read first (so the whole list of clips is known), then the
    figures are drawn page by page, one at a time."""
    here = folder(name)
    status = load(name)
    status["pid"] = os.getpid()
    save(status)
    from . import look, pages as pagelist, read_page, render
    notes = status["notes"]

    def step(state, **more):
        status.update(state=state, **more)
        status["temperature"] = round(render.hottest())
        save(status)

    try:
        project = pagelist.numbered([pagelist.normal(a) for a in addresses] or [pagelist.normal(link)])
        step("fetching the fonts")
        fetch_house_fonts(notes)
        unbuilt = []                                            # (page number, item) found but not built yet
        read = []                                               # (page number, place in the list, page.json path, page)
        for position, (number, address) in enumerate(project, 1):
            label = f"page {number:02d}: " if len(project) > 1 else ""
            step("downloading the page", page=number, position=position)
            try:
                html = download(address)
            except Exception as problem:
                notes.append(f"{label}{address} could not be downloaded ({str(problem)[:100]}); it was skipped.")
                continue
            if len(project) == 1 or position == 1:
                with open(os.path.join(here, "page.html"), "w", encoding="utf-8") as f:
                    f.write(html)
            step("reading the page")
            page = read_page.read(html, browser_styles(address, here, notes))
            notes.extend(label + n for n in page.pop("notes", []))
            unbuilt.extend((number, item) for item in page.pop("listed", []))
            for fig in page["figures"]:
                fig["file"] = pagelist.file_name(number, fig)
                if fig["not_drawn"]:
                    notes.append(f'{label}{fig["id"]}: not drawn: {", ".join(fig["not_drawn"])}.')
            path = os.path.join(here, f"page{number:02d}.json")
            if page["figures"]:
                read.append((number, position, path, page))
        groups = look.assign_groups([page for _, _, _, page in read])          # one palette colour per colour group, project-wide
        if len(groups) > len(look.SLOTS):
            notes.append(f"The project has {len(groups)} colour groups; the palette has {len(look.SLOTS)}, so colours repeat after that.")
        for number, position, path, page in read:
            page["groups"], page["project"] = groups, name
            json.dump(page, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        extra = [(f["file"], f) for _, _, _, page in read for f in page["figures"] if f.get("kind") in ("cards", "table", "simulation", "intro", "profiles", "callouts", "statement", "sequence", "stories", "pipeline", "panels", "stats", "deck")]
        if extra:
            extra_files = approve_parts(here, extra, unbuilt, step, notes)
            for number, position, path, page in read:
                page["figures"] = [f for f in page["figures"] if f.get("kind") not in ("cards", "table", "simulation", "intro", "profiles", "callouts", "statement", "sequence", "stories", "pipeline", "panels", "stats", "deck") or f["file"] in extra_files]
                json.dump(page, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            read = [r for r in read if r[3]["figures"]]
        status["figures"] = [f["file"] for _, _, _, page in read for f in page["figures"]]
        total = len(status["figures"])
        if not total:
            step("done", result="No figures were found on the page, so there are no clips." if len(project) == 1
                 else f"No figures were found on any of the {len(project)} pages, so there are no clips.")
            return 0

        done, code = 0, 0
        for number, position, path, page in read:
            figs = page["figures"]
            offset = done

            def tell(state, fig, n, _total, line=None, ok=None):
                if line:
                    status["lines"].append(line)
                    status["drawn" if ok else "failed_figures"].append(fig)
                step(state, figure=fig, number=offset + n, total=total, page=number, position=position)

            code = render.main(path, os.path.join(here, "work"), [], ready=os.path.join(here, "ready"), tell=tell, notes=notes)
            if code:
                break
            done += len(figs)
        good = len(status["drawn"])
        if code:
            step("stopped", result=f"Stopped: the Surface did not cool below {render.COOL_START_C} C in "
                                   f"{render.COOL_WAIT_S // 60} minutes. {good} of {total} clips were drawn. Run it again later.")
        else:
            bad = status["failed_figures"]
            step("done", result=f"{good} of {total} clips drawn." + (f" Failed: {', '.join(bad)}." if bad else ""))
        return code
    except Exception as problem:
        step("failed", result=f"Failed while {status['state']}: {str(problem)[:200]}")
        return 1
    finally:
        shutil.rmtree(os.path.join(here, "work"), ignore_errors=True)


def approve_parts(here, extra, unbuilt, step, notes):
    """Write parts.txt and wait, with no time limit, for parts.approved.txt (put there by `clips approve`). Returns the file names kept."""
    from . import approval
    approved_path = os.path.join(here, "parts.approved.txt")
    if os.path.exists(approved_path):
        os.remove(approved_path)
    with open(os.path.join(here, "parts.txt"), "w", encoding="utf-8") as f:
        f.write(approval.listing(extra, unbuilt))
    step("waiting for approval")
    while not os.path.exists(approved_path):
        time.sleep(5)
    time.sleep(1)
    keep = approval.approved(open(approved_path, encoding="utf-8").read())
    known = {file for file, _ in extra}
    for stray in sorted(keep - known):
        notes.append(f"The approved list names {stray}, which is not a part found on the pages; it was ignored.")
    skipped = len(known - keep)
    if skipped:
        notes.append(f"{skipped} of {len(known)} parts were left out when the list was approved.")
    step("reading the page")
    return keep & known


def discover(link):
    """For the Mac: the pages of the project that starts at this link, one per line (PAGE <address>), then CAPPED if there
    are more than the limit, or ERROR <why> if the landing page could not be read."""
    from . import pages as pagelist
    found, capped, problems = pagelist.discover(link, download)
    if not found:
        print("ERROR the page could not be read: " + (problems[0] if problems else link))
        return 0
    for address in found:
        print("PAGE", address)
    if capped:
        print("CAPPED", pagelist.MAX_PAGES)
    for problem in problems:
        print("SKIPPED", problem)
    return 0


def start(link, name, *addresses):
    if not NAME_OK.match(name):
        print(f"REFUSED the name {name!r} is not usable")
        return 2
    now = load()
    if condition(now) == "active":
        print(f"BUSY {now['name']}")
        return 3
    here = folder(name)
    for old in ("work", "ready"):                               # a run of the same page starts clean
        shutil.rmtree(os.path.join(here, old), ignore_errors=True)
    os.makedirs(os.path.join(here, "ready"), exist_ok=True)
    save({"name": name, "link": link, "pages": list(addresses), "pid": None, "state": "starting", "started": time.time(), "figure": "", "number": 0,
          "total": 0, "figures": [], "drawn": [], "failed_figures": [], "lines": [], "notes": [], "result": "", "temperature": 0, "mode": "full"})
    log = open(os.path.join(here, "run.log"), "w")
    subprocess.Popen([sys.executable, "-m", "clips.run", "work", link, name, *addresses], stdin=subprocess.DEVNULL,
                             stdout=log, stderr=log, start_new_session=True, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for _ in range(100):                                        # wait until the run has signed in, at most 10 s
        if (load(name) or {}).get("pid"):
            break
        time.sleep(0.1)
    else:
        print("REFUSED the run did not start; see run.log on the Surface")
        return 4
    with open(CURRENT + ".part", "w") as f:
        f.write(name)
    os.replace(CURRENT + ".part", CURRENT)
    print(f"STARTED {name}")
    return 0


def page_files(name):
    """The page.json files of an earlier run, in page order."""
    here = folder(name)
    try:
        return sorted(os.path.join(here, f) for f in os.listdir(here) if re.fullmatch(r"page\d\d\.json", f))
    except OSError:
        return []


def known_clips(name):
    """[(page.json path, figure dict)] for every clip an earlier run of this project made a plan for."""
    out = []
    for path in page_files(name):
        try:
            out.extend((path, f) for f in json.load(open(path, encoding="utf-8"))["figures"] if f.get("file"))
        except (OSError, ValueError, KeyError):
            continue
    return out


def clip_list(name):
    for _, f in known_clips(name):
        print(f'CLIP {f["file"]} | {f.get("kind") or "diagram"} | {f.get("summary") or f.get("title") or f.get("label") or ""}')
    return 0


def asked_for(name, clips):
    """The clip names to redraw: those given, else those left in redo.txt."""
    from . import approval
    if clips:
        return set(clips)
    try:
        return approval.approved(open(os.path.join(folder(name), "redo.txt"), encoding="utf-8").read())
    except OSError:
        return set()


def redo_instructions(name):
    """({clip name: edits}, problems) from the uncommented lines of redo.txt of this project (clips/edits.py)."""
    from . import edits
    try:
        return edits.parse(open(os.path.join(folder(name), "redo.txt"), encoding="utf-8").read())
    except OSError:
        return {}, []


def rework(name, *clips):
    """A partial run: only the named clips are drawn again, from the page files an earlier run left on the Surface. The pages
    are not downloaded or read again, and nothing already on the Mac is deleted."""
    here = folder(name)
    status = load(name)
    status["pid"] = os.getpid()
    save(status)
    from . import render
    notes = status["notes"]

    def step(state, **more):
        status.update(state=state, **more)
        status["temperature"] = round(render.hottest())
        save(status)

    try:
        wanted = asked_for(name, clips)
        known = known_clips(name)
        plan = {}
        for path, f in known:
            if f["file"] in wanted:
                plan.setdefault(path, []).append(f)
        for missing in sorted(wanted - {f["file"] for _, f in known}):
            notes.append(f"{missing} is not a clip of this project; it was skipped.")
        status["figures"] = [f["file"] for fs in plan.values() for f in fs]
        from . import edits as edit_words
        edits_by_name = redo_instructions(name)[0]
        for path, figs in plan.items():
            for f in figs:
                if any(edits_by_name.get(f["file"], {}).values()):
                    notes.append(f'{f["file"]}: drawn {edit_words.describe(edits_by_name[f["file"]])} (redo.txt).')
        total = len(status["figures"])
        if not total:
            step("done", result="None of the named clips exist in this project, so nothing was drawn.")
            return 0
        done, code = 0, 0
        for number, (path, figs) in enumerate(plan.items(), 1):
            offset = done
            page_number = int(re.search(r"page(\d\d)\.json", path).group(1))

            def tell(state, fig, n, _total, line=None, ok=None):
                if line:
                    status["lines"].append(line)
                    status["drawn" if ok else "failed_figures"].append(fig)
                step(state, figure=fig, number=offset + n, total=total, page=page_number)

            asked = {f["id"]: edits_by_name[f["file"]] for f in figs if any(edits_by_name.get(f["file"], {}).values())}
            code = render.main(path, os.path.join(here, "work"), [f["id"] for f in figs], ready=os.path.join(here, "ready"), tell=tell, notes=notes, edits=asked)
            if code:
                break
            done += len(figs)
        good = len(status["drawn"])
        if code:
            step("stopped", result=f"Stopped: the Surface did not cool below {render.COOL_START_C} C in "
                                   f"{render.COOL_WAIT_S // 60} minutes. {good} of {total} clips were drawn. Run it again later.")
        else:
            bad = status["failed_figures"]
            step("done", result=f"{good} of {total} clips drawn again." + (f" Failed: {', '.join(bad)}." if bad else ""))
        return code
    except Exception as problem:
        step("failed", result=f"Failed while {status['state']}: {str(problem)[:200]}")
        return 1
    finally:
        shutil.rmtree(os.path.join(here, "work"), ignore_errors=True)


def redo(name, *clips):
    if not NAME_OK.match(name):
        print(f"REFUSED the name {name!r} is not usable")
        return 2
    now = load()
    if condition(now) == "active":
        print(f"BUSY {now['name']}")
        return 3
    before = load(name)
    if not before or not known_clips(name):
        print("REFUSED no earlier run of this project is on the Surface; run the whole project first")
        return 4
    problems = redo_instructions(name)[1]
    if problems:
        print("REFUSED " + problems[0])
        return 4
    wanted = asked_for(name, clips)
    if not wanted:
        print("REFUSED no clips are named (redo.txt has no line without a #)")
        return 4
    found = wanted & {f["file"] for _, f in known_clips(name)}
    if not found:
        print("REFUSED none of the named clips exist in this project")
        return 4
    os.makedirs(os.path.join(folder(name), "ready"), exist_ok=True)               # what is waiting there is kept, not wiped
    save({"name": name, "link": before["link"], "pages": before.get("pages", []), "pid": None, "state": "starting", "started": time.time(), "figure": "",
          "number": 0, "total": 0, "figures": [], "drawn": [], "failed_figures": [], "lines": [], "notes": [], "result": "", "temperature": 0, "mode": "partial"})
    log = open(os.path.join(folder(name), "run.log"), "w")
    subprocess.Popen([sys.executable, "-m", "clips.run", "rework", name, *clips], stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                     start_new_session=True, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for _ in range(100):
        if (load(name) or {}).get("pid"):
            break
        time.sleep(0.1)
    else:
        print("REFUSED the run did not start; see run.log on the Surface")
        return 4
    with open(CURRENT + ".part", "w") as f:
        f.write(name)
    os.replace(CURRENT + ".part", CURRENT)
    print(f"STARTED {name} {len(found)} of {len(wanted)} named clips")
    return 0


def kill():
    """Stop the active run: the run, and the Manim and ffmpeg it started (one process group), then say so in its status. Clips already in
    ready are kept for the Mac to collect; nothing on the Mac is touched."""
    import signal
    status = load()
    if condition(status) != "active":
        print("NONE")
        return 0
    pid = int(status["pid"])
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pid, sig)
        except OSError:
            pass
        for _ in range(50):                                     # up to 5 s to end after each signal
            if not alive(pid):
                break
            time.sleep(0.1)
        if not alive(pid):
            break
    gone = not alive(pid)
    shutil.rmtree(os.path.join(folder(status["name"]), "work"), ignore_errors=True)
    if gone:
        status.update(state="stopped", pid=None,
                      result=f"Stopped by clips kill. {len(status['drawn'])} of {status['total'] or 'the'} clips had been drawn.")
        save(status)
        print("KILLED", status["name"], len(status["drawn"]))
        return 0
    print("FAILED the run did not end; see ps on the Surface")
    return 5


def poll():
    status = load()
    print("STATE", condition(status))
    if status:
        print("NAME", status["name"])
        print("FIGURES", *status["figures"])
        print("RESULT", status["result"] or ("The run on the Surface ended without finishing. See ~/clips-work/"
                                             f"{status['name']}/run.log on the Surface." if condition(status) == "died" else ""))
        print("MODE", status.get("mode", "full"))
        print("NOTES", len(status["notes"]))
        if status["state"] == "waiting for approval" and condition(status) == "active":
            print("APPROVAL", "yes")
        for fig in waiting_clips(status["name"]):
            print("READY", fig)
    return 0


def show():
    from . import render
    status = load()
    if not status:
        print("No run has been started yet.")
        return 0
    state, where = condition(status), ""
    if status["total"]:
        where = f" {status['figure']} ({status['number']} of {status['total']})"
    many = len(status.get("pages") or []) > 1 and status.get("position")
    if many and status["state"] in ("downloading the page", "reading the page", "fetching the fonts"):
        where = f" {status['position']} of {len(status['pages'])}"
    elif many:
        where = f" page {status['page']:02d} ({status['position']} of {len(status['pages'])})," + where
    words = {"active": status["state"] + (where if status["state"] in ("cooling", "drawing", "drawn", "waiting for the Mac", "downloading the page", "reading the page", "fetching the fonts") else "")
             + (" (a list of parts is waiting on the Mac: edit ~/Movies/Clips/" + status["name"] + "/parts.txt, then type: clips approve)" if status["state"] == "waiting for approval" else ""),
             "died": "ended without finishing (see run.log on the Surface)"}.get(state, state)
    print(f"Page:     {status['name']}  ({status['link']})")
    if len(status.get("pages") or []) > 1:
        print(f"Pages:    {len(status['pages'])} in this project")
    print(f"State:    {words}")
    if status["result"]:
        print(f"Result:   {status['result']}")
    print(f"Started:  {time.strftime('%d %b %H:%M', time.localtime(status['started']))}")
    print(f"Surface:  {render.hottest():.0f} C now")
    waiting = waiting_clips(status["name"])
    if waiting:
        print(f"Waiting for the Mac to collect: {', '.join(waiting)}")
    if status["lines"]:
        print("Clips so far:")
        for line in status["lines"]:
            print("  " + line)
    if status["notes"]:
        print("Notes:")
        for note in status["notes"]:
            print("  " + note)
    return 0


def collected(name, fig):
    if not NAME_OK.match(name) or not re.match(r"^[A-Za-z0-9_-]+$", fig):
        return 2
    for ending in ("_solid.mp4", "_clear.mov", ".ok"):
        try:
            os.remove(os.path.join(folder(name), "ready", fig + ending))
        except OSError:
            pass
    print("DELETED", fig)
    return 0


if __name__ == "__main__":
    commands = {"start": start, "work": work, "poll": poll, "status": show, "collected": collected, "discover": discover,
                "redo": redo, "rework": rework, "clips": clip_list, "kill": kill}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    os.makedirs(ROOT, exist_ok=True)
    sys.exit(commands[sys.argv[1]](*sys.argv[2:]))
