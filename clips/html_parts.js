// Finds the HTML parts of a page that Clips can draw: card grids and tables (and marks diagrams it cannot draw yet).
// Runs inside the page (clips/browser_read.py). Rules, in the decision record section 20:
//   - repeated sibling boxes with the same tag and classes, big enough and with at least two text lines, are a card grid;
//   - a <table> with at least two rows is a table;
//   - data-clip="skip" | "cards" | "table" | "diagram" on an element overrides the guess; data-clip-text="all" shows all text.
() => {
  const norm = s => (s || '').replace(/\s+/g, ' ').trim();
  const px = v => parseFloat(v) || 0;
  const shown = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 0 && r.height > 0 && c.display !== 'none' && c.visibility !== 'hidden'; };
  const NOT_PARTS = 'nav, footer, script, style, noscript, button, svg, .sim-box, .callout, [data-clip="skip"]';     // .sim-box: a scripted simulation, read below
  const skipped = e => !!e.closest(NOT_PARTS);
  const hasDirectText = n => [...n.childNodes].some(c => c.nodeType === 3 && c.textContent.trim());
  const textOf = n => {
    let s = '';
    for (const c of n.childNodes) {
      if (c.nodeType === 3) s += c.textContent;
      else if (c.nodeType === 1) {
        if (c.tagName === 'BR') s += ' ';
        else if (/^(DIV|P|LI|H[1-6])$/.test(c.tagName)) s += ' ' + textOf(c) + ' ';
        else s += textOf(c);
      }
    }
    return norm(s);
  };
  const blocksOf = el => {
    const out = [];
    (function walk(n) {
      if (!shown(n) || n.matches(NOT_PARTS)) return;
      if (hasDirectText(n)) {
        const c = getComputedStyle(n);
        out.push({text: textOf(n), size: px(c.fontSize), weight: parseInt(c.fontWeight) || 400, color: c.color,
                  family: c.fontFamily.split(',')[0].replace(/["']/g, '').trim(), upper: c.textTransform === 'uppercase'});
        return;
      }
      for (const k of n.children) walk(k);
    })(el);
    return out.filter(b => b.text);
  };
  const emphasisOf = el => {
    if (!el) return [];
    const words = [];
    el.querySelectorAll('em, i, strong, b, mark').forEach(t => norm(t.textContent).split(' ').forEach(w => w && words.push(w)));
    return words;
  };
  const page = r => ({x: r.x + scrollX, y: r.y + scrollY, w: r.width, h: r.height});
  const marked = (e, kind) => { const m = e.closest('[data-clip]'); return !!m && m.getAttribute('data-clip') === kind; };
  const wantsAll = e => !!e.closest('[data-clip-text="all"]');

  // the heading, label and lead that belong to a part: found around the part's first element
  const headings = [...document.querySelectorAll('h1, h2, h3, [class*="title"], [class*="heading"]')]
    .filter(h => shown(h) && !skipped(h) && norm(h.textContent).length >= 3 && norm(h.textContent).length <= 160);
  const insideCard = el => (typeof kept !== 'undefined') && kept.some(k => k.members.some(m => m.contains(el)));
  const around = first => {
    let head = null;
    for (const h of headings) {
      if (h.contains(first) || first.contains(h) || insideCard(h)) continue;
      if (h.compareDocumentPosition(first) & Node.DOCUMENT_POSITION_FOLLOWING) head = h;
    }
    const sib = (e, dir) => { const out = []; let n = dir === 'prev' ? e.previousElementSibling : e.nextElementSibling; for (let i = 0; n && i < 3; i++) { out.push(n); n = dir === 'prev' ? n.previousElementSibling : n.nextElementSibling; } return out; };
    let label = '', lead = '';
    if (head) {
      const l = sib(head, 'prev').find(e => /label|kicker|eyebrow/i.test(e.className || '') && norm(e.textContent).length <= 90);
      if (l) label = norm(l.textContent);
      const d = sib(head, 'next').find(e => /lead|sub|intro|desc/i.test(e.className || '') && norm(e.textContent).length <= 700);
      if (d) lead = norm(d.textContent);
    }
    return {heading: head ? textOf(head) : '', emphasis: emphasisOf(head), label, lead};
  };

  // The project intro (decision record section 36): the page's own title (name and expansion) and its first strip of
  // big numbers, read from the first visible h1 and the header around it. Nothing is invented.
  let intro = null, heroStatParent = null;
  const h1 = [...document.querySelectorAll('h1')].find(h => shown(h) && !skipped(h));
  if (h1) {
    const root = h1.closest('header') || h1.parentElement;
    const em = h1.querySelector('em, i');
    const clean = t => norm(t).replace(/^[\u2014\u2013-]\s*/, '');
    const whole = textOf(h1);
    let name = '', expansion = '';
    if (em) {
      expansion = clean(textOf(em));
      name = norm(whole.split(norm(textOf(em)))[0]).replace(/[\u2014\u2013-]\s*$/, '').trim() || whole;
    } else {
      const m = whole.split(/\s[\u2014\u2013]\s|:\s/);
      name = m[0]; expansion = m.slice(1).join(' ');
    }
    // the strip of big numbers: a parent whose children each hold a short value with a digit and a longer label
    let stats = [];
    root.querySelectorAll('*').forEach(par => {
      if (stats.length || !shown(par)) return;
      const cells = [...par.children].filter(shown);
      if (cells.length < 2 || cells.length > 8) return;
      const parts = cells.map(c => blocksOf(c));
      if (!parts.every(b => b.length === 2 && b[0].text.length <= 16 && /\d/.test(b[0].text) && b[1].text.length >= 3)) return;
      stats = cells.map((c, i) => { const v = c.querySelector('*') && [...c.querySelectorAll('*')].find(e => hasDirectText(e) && textOf(e) === parts[i][0].text);
        return {value: parts[i][0].text, label: parts[i][1].text, color: getComputedStyle(v || c).color}; });
      heroStatParent = par;
    });
    if (whole.length >= 3 && stats.length >= 2) {
      intro = {title: whole, name, expansion, stats};
    } else { heroStatParent = null; }
  }

  // Call-outs (decision record section 40): boxes with a label and a body (class "callout", a colour class for the failures, quotes and the like, no colour class
  // for the section's key statement) and the paragraphs around them, in page order, per section. Python makes the clips.
  const calloutSections = [];
  document.querySelectorAll('section').forEach(sec => {
    if (!shown(sec) || sec.closest('[data-clip="skip"]')) return;
    const flow = [];
    sec.querySelectorAll('.callout, .body-text, table').forEach(e => {
      if (!shown(e) || e.closest('.sim-box') || e.closest('[data-clip="skip"]')) return;
      if (e.tagName === 'TABLE') { flow.push({type: 'table'}); return; }
      if (e.classList.contains('callout')) {
        const lab = e.querySelector('[class*="label"]'), body = e.querySelector('[class*="body"]');
        if (!lab || !body) return;
        const mods = [...e.classList].filter(c => c !== 'callout');
        const nxt = e.nextElementSibling, fl = nxt && nxt.classList.contains('figure') ? nxt.querySelector('.figure-label') : null;   // the figure that supports it
        flow.push({type: 'callout', plain: mods.length === 0, label: textOf(lab), body: textOf(body), color: getComputedStyle(lab).color, figure: fl ? textOf(fl) : '',
          mark: e.getAttribute('data-clip') || '', bold: [...body.querySelectorAll('strong, b')].map(b => textOf(b))});
      } else {
        const strong = e.querySelector('strong, b');
        let before = '', after = '', seen = false;
        for (const n of e.childNodes) {
          if (n === strong) { seen = true; continue; }
          const t = n.nodeType === 3 ? n.textContent : (n.nodeType === 1 ? textOf(n) : '');
          if (seen) after += ' ' + t; else before += ' ' + t;
        }
        flow.push({type: 'para', text: textOf(e), strong: strong ? textOf(strong) : '', before: norm(before), after: norm(after)});
      }
    });
    if (!flow.some(f => f.type === 'callout')) return;
    const head = sec.querySelector('h2, h3'), kick = sec.querySelector('.section-kicker');
    calloutSections.push({heading: head ? textOf(head) : '', kicker: kick ? textOf(kick) : '', flow});
  });

  // card grids
  const MODIFIER = /^(reveal|visible|active|selected|is-|has-)/;
  const sig = e => e.tagName + '.' + ([...e.classList].find(c => !MODIFIER.test(c)) || '');
  const qualifies = (e, relaxed) => {
    const r = e.getBoundingClientRect();
    if (r.width < 120 || r.height < 56 || r.height > 600) return false;
    if (/^(A|LI|TR|TD|TH|BUTTON|NAV|FOOTER|TABLE|THEAD|TBODY)$/.test(e.tagName)) return false;
    const b = blocksOf(e);
    return relaxed ? b.length >= 1 : (b.length >= 2 && b.reduce((s, x) => s + x.text.length, 0) >= 20);
  };
  const candidates = [];
  document.querySelectorAll('body *').forEach(parent => {
    if (!shown(parent) || skipped(parent) || parent.closest('table') || (heroStatParent && parent === heroStatParent)) return;
    const force = parent.getAttribute('data-clip') === 'cards';
    const groups = {};
    for (const c of parent.children) {
      if (!shown(c) || skipped(c)) continue;
      if (!force && !c.classList.length) continue;
      (groups[force ? 'all' : sig(c)] = groups[force ? 'all' : sig(c)] || []).push(c);
    }
    for (const key in groups) {
      const ms = groups[key].filter(c => qualifies(c, force));
      if (ms.length >= 2) candidates.push({parent, members: ms});
    }
  });
  const ARROW = /^[→←↔↑↓⇒⇐+›»]$/;
  const kept = [];
  const arrowDiagrams = [];
  for (const c of candidates) {
    if (kept.some(k => k.members.some(m => m.contains(c.parent) || m.contains(c.members[0])))) continue;       // inside a card already taken
    if (c.members.some(m => blocksOf(m).filter(b => ARROW.test(b.text)).length >= 2)) { arrowDiagrams.push(c); kept.push(c); continue; }      // boxes joined by arrow characters: a diagram, not cards
    kept.push(c);
  }
  // a profile card: a head (name, role) and fields that start with a short bold label (Goal, Measured by, Resistance, Success ...)
  const profileOf = m => {
    const fields = [];
    m.querySelectorAll('*').forEach(e => {
      const f = e.firstElementChild;
      if (f && /^(STRONG|B|DT)$/.test(f.tagName) && norm(f.textContent).length <= 20 && shown(e)) {
        const own = [...e.childNodes].filter(n => n !== f && n.nodeType === 3).map(n => n.textContent).join(' ');
        if (norm(own).length >= 3) fields.push({label: norm(f.textContent), text: norm(own), el: e});
      }
    });
    if (fields.length < 2) return null;
    const inField = el => fields.some(f => f.el.contains(el));
    const heads = [...m.querySelectorAll('*')].filter(e => hasDirectText(e) && shown(e) && !inField(e));
    if (!heads.length) return null;
    const role = heads[1];
    const c = role ? getComputedStyle(role) : null;
    return {name: textOf(heads[0]), role: role ? textOf(role) : '', roleColor: c ? c.color : '', roleBg: c ? c.backgroundColor : '',
            fields: fields.map(f => ({label: f.label, text: f.text}))};
  };
  const cards = kept.filter(c => !arrowDiagrams.includes(c)).map(({parent, members}) => {
    const rects = members.map(m => page(m.getBoundingClientRect()));
    const ux = Math.min(...rects.map(r => r.x)), uy = Math.min(...rects.map(r => r.y));
    const ur = Math.max(...rects.map(r => r.x + r.w)), ub = Math.max(...rects.map(r => r.y + r.h));
    // the figure right after the group (a user-story section ends with its story map): its label and the repeated boxes with their lines
    let figure = null;
    let nxt = members[members.length - 1].nextElementSibling;
    if (!(nxt && nxt.classList.contains('figure'))) {          // a grid of numbers is followed by a paragraph or two, then its figure: look among the grid's next siblings
      nxt = null;
      let n = parent.nextElementSibling;
      for (let i = 0; n && i < 3 && !nxt; i++, n = n.nextElementSibling) if (n.classList.contains('figure')) nxt = n;
    }
    if (nxt && nxt.classList.contains('figure') && shown(nxt)) {
      const lab = nxt.querySelector('.figure-label'), body = nxt.querySelector('.figure-body') || nxt;
      const repeat = root => {
        const kids = [...root.children].filter(shown);
        if (kids.length >= 2 && kids.every(k => k.tagName === kids[0].tagName && k.className === kids[0].className && norm(k.textContent))) return kids;
        for (const k of kids) { const r = repeat(k); if (r) return r; }
        return null;
      };
      const boxes = repeat(body);
      figure = {label: lab ? textOf(lab) : '', boxes: boxes ? boxes.map(b => blocksOf(b).map(x => x.text)) : []};
    }
    return Object.assign({figure, rect: {x: ux, y: uy, w: ur - ux, h: ub - uy}, all: wantsAll(parent) || members.some(wantsAll),
      cards: members.map((m, i) => { const c = getComputedStyle(m); return {rect: rects[i], blocks: blocksOf(m), profile: profileOf(m), bg: c.backgroundColor,
        borderTop: [c.borderTopColor, px(c.borderTopWidth)], borderLeft: [c.borderLeftColor, px(c.borderLeftWidth)]}; })}, around(members[0]));
  });

  const tables = [];
  document.querySelectorAll('table').forEach(t => {
    if (!shown(t) || skipped(t)) return;
    const rows = [...t.querySelectorAll('tr')].filter(shown).map(tr => ({cells: [...tr.children].filter(c => /^T[DH]$/.test(c.tagName)).map(c => textOf(c)),
                                                                        head: [...tr.children].every(c => c.tagName === 'TH') && tr.children.length > 0,
                                                                        widths: [...tr.children].map(c => c.getBoundingClientRect().width)}));
    if (rows.length < 2 && !marked(t, 'table')) return;
    const cap = t.querySelector('caption');
    tables.push(Object.assign({rect: page(t.getBoundingClientRect()), rows, caption: cap ? textOf(cap) : ''}, around(t)));
  });

  const diagrams = [...document.querySelectorAll('[data-clip="diagram"]')].filter(e => shown(e) && !skipped(e))
    .map(e => Object.assign({rect: page(e.getBoundingClientRect()), marked: true}, around(e)))
    .concat(arrowDiagrams.map(({parent, members}) => Object.assign({rect: page(parent.getBoundingClientRect()), marked: false}, around(members[0]))));
  // A scripted simulation (decision record section 33): a box with scenario buttons, stages and an output block, whose words and times are
  // in the page's own script (a global array `scenarios` of {desc, timings, output}). Read from the page itself, nothing is invented.
  const simulations = [];
  document.querySelectorAll('.sim-box').forEach(box => {
    if (!shown(box) || box.closest('[data-clip="skip"]')) return;
    const sec = box.closest('section');
    const head = sec ? sec.querySelector('h2, h3') : null;
    const lead = sec ? sec.querySelector('.section-kicker, p') : null;
    let data = null;
    try { if (typeof scenarios !== 'undefined' && Array.isArray(scenarios)) data = scenarios.map(x => ({desc: String(x.desc || ''), timings: x.timings || [], output: x.output || []})); } catch (e) {}
    simulations.push({heading: head ? textOf(head) : '', lead: lead ? textOf(lead) : '',
      buttons: [...box.querySelectorAll('.scenario-btn')].map(b => norm(b.textContent)),
      stages: [...box.querySelectorAll('.sim-stage')].map(st => ({name: norm((st.querySelector('.stage-name') || {}).textContent), owner: norm((st.querySelector('.stage-owner') || {}).textContent)})),
      scenarios: data});
  });
  // The order of tables, figures and marked text in each section (record section 49): a section with tables, then a figure of two or more
  // graphs and a text marked data-clip="text" becomes one clip. Python matches the tables and the drawings by their titles and captions.
  const sectionItems = [];
  document.querySelectorAll('section').forEach(sec => {
    if (!shown(sec) || sec.closest('[data-clip="skip"]')) return;
    const items = [];
    sec.querySelectorAll('table, .figure, [data-clip="text"]').forEach(e => {
      if (!shown(e) || e.closest('[data-clip="skip"]') || e.closest('.sim-box')) return;
      if (e.tagName === 'TABLE') {
        if (e.closest('.figure')) return;
        items.push({type: 'table', title: around(e).heading || ''});
      } else if (e.classList.contains('figure')) {
        const lab = e.querySelector('.figure-label');
        const panels = [...e.querySelectorAll('svg')].filter(shown).map(sv => {
          const prev = sv.previousElementSibling;
          return prev && !/^svg$/i.test(prev.tagName) ? textOf(prev) : '';
        });
        if (panels.length) items.push({type: 'figure', label: lab ? textOf(lab) : '', panels});
      } else {
        const prev = e.previousElementSibling;
        items.push({type: 'text', heading: prev && /^(H[1-6])$/.test(prev.tagName) ? textOf(prev) : (prev && /heading|title/i.test(prev.className) ? textOf(prev) : ''), text: textOf(e)});
      }
    });
    if (items.length) { const head = sec.querySelector('h2, h3'); sectionItems.push({heading: head ? textOf(head) : '', items}); }
  });
  // A slide deck shown as a carousel (record section 52): buttons that name the slides and one panel per slide (headline, sub-line, text, note). The panels that
  // are not shown on the page are read from their text all the same.
  const decks = [];
  document.querySelectorAll('.carousel').forEach(c => {
    if (!shown(c) || c.closest('[data-clip="skip"]')) return;
    const buttons = [...c.querySelectorAll('.slide-btn')].map(b => norm(b.textContent));
    const panels = [...c.querySelectorAll('.slide-panel')].map(pn => {
      const pick = sel => { const e = pn.querySelector(sel); return e ? textOf(e) : ''; };
      return {headline: pick('.slide-headline'), sub: pick('.slide-sub'), body: [...pn.querySelectorAll('.body-text')].map(textOf).join(' '), note: pick('.slide-note')};
    });
    const sec = c.closest('section'), head = sec ? sec.querySelector('h2, h3') : null;
    if (buttons.length && panels.length) decks.push({heading: head ? textOf(head) : '', buttons, panels});
  });
  return {title: document.title, tables, cards, diagrams, simulations, intro, callouts: calloutSections, sections: sectionItems, decks};
}
