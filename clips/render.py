"""Render stage: draw figures from page.json, one at a time, each as a solid MP4 and a transparent ProRes 4444.
Each figure is drawn once; both files are made from that one lossless drawing.
Usage:  python -m clips.render page.json outdir [figure-id ...]

When run.py drives it, a hand-over folder is used as well: a finished clip is moved there complete, with a list of
checksums written last, and the next figure starts only when the Mac has collected it and the folder is empty."""
import glob, hashlib, json, os, resource, shutil, subprocess, sys, threading, time

from . import edits as edit_words, look

HERE = os.path.dirname(os.path.abspath(__file__))
COOL_START_C = 60        # the next clip may start only when the machine is cooler than this
COOL_WAIT_S = 600        # give up and stop the run if it has not cooled after this long
CONVERT_THREADS = "2"    # the two video conversions are the hot part; keep them to two threads


def hottest():
    temps = []
    for path in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            temps.append(int(open(path).read()) / 1000)
        except (OSError, ValueError):
            pass
    return max(temps) if temps else 0.0


def cool_down(limit=None, wait=None, pause=5):
    """Wait until the machine is cool enough. Returns the seconds waited, or None if it never cooled."""
    limit, wait = COOL_START_C if limit is None else limit, COOL_WAIT_S if wait is None else wait
    waited = 0
    while hottest() >= limit:
        if waited >= wait:
            return None
        time.sleep(pause)
        waited += pause
    return waited


def sha256(path):
    total = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            total.update(block)
    return total.hexdigest()


def hand_over(out, ready, fig):
    """Move a finished clip into the hand-over folder. The checksum list goes last: it is the sign that the clip is whole."""
    names = [fig + "_solid.mp4", fig + "_clear.mov"]
    sums = "".join(f"{sha256(os.path.join(out, n))}  {n}\n" for n in names)
    for n in names:
        os.replace(os.path.join(out, n), os.path.join(ready, n))
    with open(os.path.join(ready, fig + ".ok.part"), "w") as f:
        f.write(sums)
    os.replace(os.path.join(ready, fig + ".ok.part"), os.path.join(ready, fig + ".ok"))


def wait_collected(ready, pause=5):
    """Wait, with no time limit, until the Mac has taken everything out of the hand-over folder."""
    while os.listdir(ready):
        time.sleep(pause)


DEFAULTS = edit_words.load_defaults()[0]                    # defaults.txt: what every clip gets (record section 32)


def manim(page, figure, work, name, extra, limit=900, notes_file="", edits=None):
    env = dict(os.environ, CLIPS_PAGE=os.path.abspath(page), CLIPS_FIGURE=figure, CLIPS_NOTES=notes_file, CLIPS_EDITS=json.dumps(edits or {}))
    cmd = [sys.executable, "-W", "ignore", "-m", "manim", "render", "--resolution", "1920,1080", "--fps", "25",
           "--media_dir", work, "--disable_caching", "-v", "ERROR", "--progress_bar", "none", "-o", name, *extra,
           os.path.join(HERE, "draw_figure.py"), "Figure"]
    done = subprocess.run(cmd, env=env, timeout=limit, capture_output=True, text=True)
    found = glob.glob(os.path.join(work, "videos", "**", name + ".*"), recursive=True)
    if done.returncode or not found:
        raise RuntimeError((done.stderr or done.stdout).strip()[-600:] or "no file was written")
    return found[0]


def main(page, out, wanted, ready=None, tell=None, notes=None, edits=None):
    """ready: the hand-over folder (None = leave the clips in out, as before). tell: called with every change of state.
    edits: {figure id: edits asked for on its redo.txt line} (clips/edits.py)."""
    tell = tell or (lambda *a, **k: None)
    data = json.load(open(page, encoding="utf-8"))
    figures = [f["id"] for f in data["figures"]]
    names = {f["id"]: f.get("file", f["id"]) for f in data["figures"]}      # the name of a clip's files (page07_fig01_...)
    os.makedirs(out, exist_ok=True)
    todo = [f for f in figures if not wanted or f in wanted]
    for number, fig in enumerate(todo, 1):
        shown = names[fig]
        if ready and os.listdir(ready):
            tell("waiting for the Mac", shown, number, len(todo))
            wait_collected(ready)
        tell("cooling", shown, number, len(todo))
        waited = cool_down()
        if waited is None:
            tell("stopped", shown, number, len(todo))
            print(f"STOPPED before {shown}: still {hottest():.0f}C after waiting {COOL_WAIT_S}s for {COOL_START_C}C. "
                  f"Finished clips are safe. Run again later.", flush=True)
            return 2
        tell("drawing", shown, number, len(todo))
        work, t0, peak, stop = os.path.join(out, "_work"), time.time(), [hottest()], threading.Event()
        start_temp = peak[0]
        threading.Thread(target=lambda: [peak.__setitem__(0, max(peak[0], hottest())) for _ in iter(lambda: stop.wait(1), True)],
                         daemon=True).start()
        try:
            notes_file = os.path.join(out, f"_notes_{fig}.txt")
            master = manim(page, fig, work, fig, ["--transparent", "--format", "mov"], notes_file=notes_file, edits=edit_words.merge(DEFAULTS, (edits or {}).get(fig)))     # drawn once, lossless
            if notes is not None and os.path.exists(notes_file):
                notes.extend(n for n in open(notes_file, encoding="utf-8").read().splitlines() if n and n not in notes)
                os.remove(notes_file)
            colour = "0x" + look.BG.lstrip("#")           # the solid file gets the house ground; the clear file has none
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", CONVERT_THREADS, "-filter_complex_threads", "1", "-f", "lavfi", "-i", f"color=c={colour}:s=1920x1080:r=25", "-i", master,
                            "-filter_complex", "[0][1]overlay=shortest=1,format=yuv420p", "-c:v", "libx264", "-crf", "16",
                            "-preset", "medium", "-threads", CONVERT_THREADS, "-an", os.path.join(out, shown + "_solid.mp4")], check=True, timeout=900)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", CONVERT_THREADS, "-i", master, "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt",
                            "yuva444p10le", "-vendor", "apl0", "-alpha_bits", "8", "-qscale:v", "9", "-threads", CONVERT_THREADS, "-an", os.path.join(out, shown + "_clear.mov")], check=True, timeout=900)
            if ready:
                hand_over(out, ready, shown)
            state = "ok"
        except Exception as problem:            # one bad figure never stops the others
            state = "FAILED: " + str(problem).replace("\n", " ")[-300:]
        stop.set()
        shutil.rmtree(work, ignore_errors=True)
        mem = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
        line = (f"{shown}: {state}  cooled={waited}s  time={time.time() - t0:.0f}s  peak_memory={mem:.0f}MB  "
                f"temp_start={start_temp:.0f}C  temp_peak={peak[0]:.0f}C")
        print(line, flush=True)
        tell("drawn", shown, number, len(todo), line=line, ok=state == "ok")
    if ready and os.listdir(ready):
        tell("waiting for the Mac", names[todo[-1]], len(todo), len(todo))
        wait_collected(ready)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
