#!/usr/bin/env python3
"""receipts.py - a report where every number can show where it came from. MIT, AIUNIQreate.

  python3 receipts.py look  data.csv                    what is in the file, and what looks wrong
  python3 receipts.py facts report.json                 work out every number and print it
  python3 receipts.py build report.json --out out.html  check the words, then write the report

Python 3.9+, no packages to install. Nothing leaves this computer.
"""
import argparse, csv, hashlib, html, json, re, sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

TODAY = None
class Stop(Exception): pass

def num(v):
    """'$1,204.50' -> Decimal. '(12)' -> -12. '4.5%' -> 4.5. Blank or text -> None."""
    s = str(v).strip().replace('\u00a0', '').replace(' ', '')
    if not s or s in ('-', '--', 'n/a', 'N/A', 'null'): return None
    neg = s.startswith('(') and s.endswith(')')
    s = re.sub(r'^[(\-+]*|\)$', lambda m: '-' if '-' in m.group() else '', s)
    s = re.sub(r'^(-?)[$€£₹¥]', r'\1', s).rstrip('%')
    if re.fullmatch(r'-?\d{1,3}(,\d{2,3})*,\d{3}(\.\d+)?', s): s = s.replace(',', '')
    if not re.fullmatch(r'-?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?', s): return None
    try: d = Decimal(s)
    except InvalidOperation: return None
    return -d if neg else d

def read(path):
    p = Path(path)
    if not p.exists(): raise Stop(f'File not found: {p}')
    raw = p.read_bytes()
    text = None
    for enc in (('utf-16',) if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else ('utf-8-sig', 'cp1252')):
        try: text = raw.decode(enc); break
        except UnicodeDecodeError: pass
    if text is None: raise Stop(f'Cannot read {p.name}. Save it again as "CSV UTF-8".')
    if not text.strip(): raise Stop(f'{p.name} is empty')
    first = text.lstrip().splitlines()[0]
    delim = max(',;\t|', key=first.count)
    rd = csv.reader(text.splitlines(keepends=True), delimiter=delim)
    head, rows = None, []
    for r in rd:
        if not any(c.strip() for c in r): continue
        if head is None:
            head = [c.strip() for c in r]
            if len(set(head)) != len(head): raise Stop(f'{p.name} has two columns with the same name')
            continue
        if len(r) != len(head): raise Stop(f'{p.name} line {rd.line_num} has {len(r)} cells but the header has {len(head)}. Remove title or total lines, then try again.')
        rows.append((rd.line_num, dict(zip(head, (c.strip() for c in r)))))
    if not rows: raise Stop(f'{p.name} has a header but no rows')
    return {'name': p.name, 'head': head, 'rows': rows, 'sha': hashlib.sha256(raw).hexdigest()}

def look(t):
    out = [f"{t['name']}: {len(t['rows'])} rows, {len(t['head'])} columns"]
    for h in t['head']:
        vals = [r[h] for _, r in t['rows']]; ns = [num(v) for v in vals]; good = [n for n in ns if n is not None]; blank = sum(v == '' for v in vals)
        if good and len(good) >= .6 * (len(vals) - blank or 1):
            bad = [(ln, r[h]) for (ln, r), n in zip(t['rows'], ns) if n is None and r[h] != '']
            out.append(f"  {h}: numbers {min(good)} to {max(good)}, total {sum(good)}" + (f", {blank} blank" if blank else '') + (f"  << NOT NUMBERS: {bad[:3]}" if bad else ''))
        else:
            u = sorted(set(vals)); out.append(f"  {h}: {len(u)} different, e.g. {', '.join(u[:6])}" + (f", {blank} blank" if blank else ''))
            near = {}
            for v in u: near.setdefault(re.sub(r'\W+', '', v).lower(), []).append(v)
            for g in near.values():
                if len(g) > 1: out.append(f"  << SAME THING SPELLED TWO WAYS in {h}: {g}")
    seen, dup = {}, []
    for ln, r in t['rows']:
        k = tuple(r.values()); dup.append((seen[k], ln)) if k in seen else seen.setdefault(k, ln)
    if dup: out.append(f"  << {len(dup)} EXACT DUPLICATE ROWS, e.g. lines {dup[:3]}")
    tot = [ln for ln, r in t['rows'] if re.match(r'(grand )?totals?\b', next(iter(r.values())), re.I)]
    if tot: out.append(f"  << LOOKS LIKE A TOTAL ROW on lines {tot[:3]}. It would be counted twice.")
    return out

OPS = {'is': lambda a, b: a == str(b), 'not': lambda a, b: a != str(b), 'in': lambda a, b: a in [str(x) for x in b], 'from': lambda a, b: cmp(a, b) >= 0, 'to': lambda a, b: cmp(a, b) <= 0, 'has': lambda a, b: str(b).lower() in a.lower()}
def cmp(a, b):
    x, y = num(a), num(b)
    if x is None or y is None:
        iso = r'\d{4}-\d\d(-\d\d)?([ T].*)?'
        if not (re.fullmatch(iso, a) and re.fullmatch(iso, str(b))): raise Stop(f'Cannot compare "{a}" with "{b}". Dates must look like 2026-11-30.')
        y = str(b); x = a[:len(y)]  # so 'to 2026-11-30' keeps the whole of that day
    return (x > y) - (x < y)

def where(t, w, fid):
    rows = t['rows']
    for col, rule in (w or {}).items():
        if col not in t['head']: raise Stop(f'{fid}: no column "{col}" in {t["name"]}. Columns: {", ".join(t["head"])}')
        rule = rule if isinstance(rule, dict) else {'is': rule}
        for op, v in rule.items():
            if op not in OPS: raise Stop(f'{fid}: unknown rule "{op}". Use: {", ".join(OPS)}')
            rows = [(ln, r) for ln, r in rows if OPS[op](r[col], v)]
    return rows

def say_where(w):
    word = {'is': 'is', 'not': 'is not', 'in': 'is one of', 'from': 'from', 'to': 'up to', 'has': 'contains'}
    return '; '.join(f'{c} ' + ' '.join(f"{word[o]} {', '.join(map(str, v)) if isinstance(v, list) else v}" for o, v in (r if isinstance(r, dict) else {'is': r}).items()) for c, r in (w or {}).items()) or 'every row'

def show(v, f, cur):
    q = lambda n: v.quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP)
    d = {'whole': 0, 'money': 2, 'money0': 0, 'percent': 1, 'change': 1, 'times': 2, 'decimal': 2}
    if f not in d: raise Stop(f'Unknown format "{f}". Use: {", ".join(d)}')
    if f in ('percent', 'change'): v = v * 100
    x = q(d[f]); s = f'{abs(x):,}'; neg = x < 0
    if f == 'percent': return ('-' if neg else '') + s + '%'
    if f == 'change': return ('-' if neg else '+' if x > 0 else '') + s + '%'
    if f == 'times': return ('-' if neg else '') + s + 'x'
    return ('-' if neg else '') + (cur if f.startswith('money') else '') + s

def work(spec, base):
    tables = {k: read(base / v) for k, v in spec.get('data', {}).items()}
    if not tables: raise Stop('report.json needs "data": {"ads": "file.csv"}')
    cur, facts, busy = spec.get('currency', '$'), {}, set()
    defs = spec.get('facts', {})
    def get(fid, by=None):
        if fid in facts: return facts[fid]
        if fid not in defs: raise Stop(f'{by or "The report"} uses "{fid}", but there is no fact with that name')
        if fid in busy: raise Stop(f'"{fid}" depends on itself')
        busy.add(fid); f = defs[fid]; kinds = [k for k in ('sum', 'count', 'divide', 'change', 'minus') if k in f]
        if len(kinds) != 1: raise Stop(f'{fid}: needs exactly one of sum, count, divide, change, minus')
        k = kinds[0]; o = {'id': fid, 'label': f.get('label', fid.replace('_', ' ').capitalize()), 'kind': k}
        if k in ('sum', 'count'):
            tn = f.get('data', next(iter(tables)))
            if tn not in tables: raise Stop(f'{fid}: no data called "{tn}"')
            t = tables[tn]; rows = where(t, f.get('where'), fid)
            if not rows and not f.get('zero_ok'): raise Stop(f'{fid}: no rows match ({say_where(f.get("where"))}). Check the spelling, or add "zero_ok": true if none is the true answer.')
            if k == 'sum':
                c = f['sum']
                if c not in t['head']: raise Stop(f'{fid}: no column "{c}" in {t["name"]}. Columns: {", ".join(t["head"])}')
                v, blank = Decimal(0), 0
                for ln, r in rows:
                    n = num(r[c])
                    if n is None:
                        if r[c] == '': blank += 1; continue
                        raise Stop(f'{fid}: {t["name"]} line {ln} has "{r[c]}" in {c}, which is not a number')
                    v += n
                o['how'] = f'Add up {c}'; o['blank'] = blank; o['col'] = c
            else: v = Decimal(len(rows)); o['how'] = 'Count the rows'
            o.update(table=tn, where=say_where(f.get('where')), lines=[ln for ln, _ in rows], value=v); fmt = f.get('format', 'whole')
        else:
            pair = f[k]
            if not isinstance(pair, list) or len(pair) != 2: raise Stop(f'{fid}: "{k}" needs two fact names')
            a, b = get(pair[0], fid), get(pair[1], fid)
            if k != 'minus' and b['value'] == 0: raise Stop(f'{fid}: cannot divide, because {b["id"]} is 0. Say so in words instead.')
            if k == 'change' and b['value'] < 0: raise Stop(f'{fid}: a percent change from a negative number misleads. Use "minus".')
            v = a['value'] / b['value'] if k == 'divide' else (a['value'] - b['value']) / b['value'] if k == 'change' else a['value'] - b['value']
            o.update(value=v, parts=pair, how={'divide': '{0} ÷ {1}', 'change': '({0} − {1}) ÷ {1}', 'minus': '{0} − {1}'}[k]); fmt = f.get('format', 'change' if k == 'change' else 'decimal' if k == 'divide' else 'whole')
        o['shown'] = show(v, fmt, cur); busy.discard(fid); facts[fid] = o; return o
    for fid in defs: get(fid)
    return tables, facts

TOKEN = re.compile(r'\{\{\s*([\w-]+)\s*\}\}'); LOOSE = re.compile(r'(?<![\w#])[$€£₹¥]?\d[\d,.]*\s?(?:%|x\b|k\b|m\b|bn\b)?', re.I)
WORDS = re.compile(r'\b(doubled|tripled|quadrupled|halved|half of|a third|a quarter|two[- ]thirds|three[- ]quarters|most of|majority|zero|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand|million|billion) (?:percent|per cent|times|orders|sales|leads|clicks|customers|dollars|people|visits))\b', re.I)

def texts(spec):
    yield 'title', spec.get('title', ''); yield 'summary', spec.get('summary', '')
    for i, s in enumerate(spec.get('sections', []), 1):
        for k in ('title', 'text', 'note'): yield f'section {i} {k}', s.get(k, '')
        for j, a in enumerate(s.get('list', []), 1): yield f'section {i} item {j}', a
        for b in s.get('bars', []): yield f'section {i} chart title', b.get('title', '')
    for k, f in spec.get('facts', {}).items(): yield f'label of {k}', f.get('label', '')

def check(spec, facts):
    """Any figure typed by hand, or claimed in words, must be a fact or be explained."""
    allow = spec.get('allow', {}); probs, used = [], set()
    if not isinstance(allow, dict): raise Stop('"allow" must be {"text": "why it is fine"}')
    for w, t in texts(spec):
        for f in TOKEN.findall(t):
            if f not in facts: probs.append(f'{w}: {{{{{f}}}}} is not a fact')
            used.add(f)
        plain = TOKEN.sub(' ', t)
        for a in sorted(allow, key=len, reverse=True): plain = plain.replace(a, ' ')
        for rx in (LOOSE, WORDS):
            for m in rx.finditer(plain): probs.append(f'{w}: "{m.group().strip()}" has no receipt. Make it a fact, or add it to "allow" with the reason.')
    for i, s in enumerate(spec.get('sections', []), 1):
        for f in s.get('cards', []) + [x for b in s.get('bars', []) for x in b.get('facts', [])]:
            if f not in facts: probs.append(f'section {i}: "{f}" is not a fact')
            used.add(f)
        for b in s.get('bars', []):
            v = [facts[f]['value'] for f in b.get('facts', []) if f in facts]
            if any(x < 0 for x in v): probs.append(f'section {i}: bars cannot show a negative number')
    return probs, used

def build(spec, tables, facts, used):
    e = lambda s: html.escape(str(s)); theme = spec.get('color', '#1f5eff')
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', theme): raise Stop('"color" must look like #1f5eff')
    rgb = [int(theme[i:i + 2], 16) / 255 for i in (1, 3, 5)]; lin = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]; lum = .2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2]
    ink = theme if lum < .18 else '#%02x%02x%02x' % tuple(int(c * 255 * (.18 / lum) ** .55) for c in rgb)
    chip = lambda f, c='n': f'<button type="button" class="{c}" data-f="{e(f)}" aria-haspopup="dialog">{e(facts[f]["shown"])}</button>'
    rich = lambda t: ''.join(f'<p>{TOKEN.sub(lambda m: chip(m.group(1)), re.sub(r"[*][*](.+?)[*][*]", r"<strong>\1</strong>", e(p)))}</p>' for p in re.split(r'\n\s*\n', t.strip()) if p) if t.strip() else ''
    line = lambda t: TOKEN.sub(lambda m: chip(m.group(1)), e(t)); body = []
    for s in spec.get('sections', []):
        b = [f'<section><h2>{line(s["title"])}</h2>' if s.get('title') else '<section>']
        if s.get('cards'): b.append('<div class="cards">' + ''.join(f'<div class="card"><span class="lab">{e(facts[f]["label"])}</span>{chip(f, "n big")}</div>' for f in s['cards']) + '</div>')
        b.append(rich(s.get('text', '')))
        for c in s.get('bars', []):
            top = max((facts[f]['value'] for f in c['facts']), default=Decimal(1)) or Decimal(1)
            b.append(f'<figure><figcaption>{line(c.get("title", ""))}</figcaption>' + ''.join(f'<div class="bar"><span>{e(facts[f]["label"])}</span><i><b style="width:{float(facts[f]["value"] / top * 100):.2f}%"></b></i>{chip(f)}</div>' for f in c['facts']) + '</figure>')
        if s.get('list'): b.append('<ol>' + ''.join(f'<li><span>{line(x)}</span></li>' for x in s['list']) + '</ol>')
        if s.get('note'): b.append(f'<p class="note">{line(s["note"])}</p>')
        body.append(''.join(b) + '</section>')
    need = set(used); stack = list(used)
    while stack:
        for p in facts[stack.pop()].get('parts', []):
            if p not in need: need.add(p); stack.append(p)
    fx = {k: {q: (str(v[q]) if q == 'value' else v[q]) for q in v if q != 'id'} for k, v in facts.items() if k in need}
    keep = {}
    for f in fx.values():
        if 'table' in f: keep.setdefault(f['table'], set()).update(f['lines'])
    hide = set(spec.get('hide_columns', []))
    for h in hide:
        if not any(h in t['head'] for t in tables.values()): raise Stop(f'hide_columns: no column "{h}"')
    tb = {k: {'name': tables[k]['name'], 'sha': tables[k]['sha'], 'total': len(tables[k]['rows']), 'head': [h for h in tables[k]['head'] if h not in hide], 'rows': {ln: [r[h] for h in tables[k]['head'] if h not in hide] for ln, r in tables[k]['rows'] if ln in ls}} for k, ls in keep.items()}
    src = ''.join(f'<li><b>{e(t["name"])}</b><span>{t["total"]:,} rows</span><code title="{t["sha"]}">{t["sha"][:16]}</code></li>' for t in tb.values())
    allow = ''.join(f'<li><b>{e(k)}</b><span>{e(v)}</span></li>' for k, v in spec.get('allow', {}).items())
    page = (Path(__file__).parent / 'report.html').read_text(encoding='utf-8'); js = json.dumps({'facts': fx, 'tables': tb, 'hidden': sorted(hide)}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    put = {'TITLE': e(TOKEN.sub(lambda m: facts[m.group(1)]['shown'], spec.get('title', 'Report'))), 'H1': line(spec.get('title', 'Report')), 'BY': e(spec.get('by', '')), 'FOR': e(spec.get('for', '')), 'PERIOD': e(spec.get('period', '')), 'SUMMARY': rich(spec.get('summary', '')), 'BODY': ''.join(body), 'COUNT': str(len(used)), 'SOURCES': src, 'ALLOW': f'<h3>Figures typed by hand</h3><ul class="src">{allow}</ul>' if allow else '', 'COLOR': theme, 'INK': ink, 'DATA': js}
    return re.sub(r'%%([A-Z0-9]+)%%', lambda m: put[m.group(1)], page)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('look'); a.add_argument('files', nargs='+'); a = sub.add_parser('facts'); a.add_argument('spec'); a = sub.add_parser('build'); a.add_argument('spec'); a.add_argument('--out', default='report.html'); o = ap.parse_args()
    try:
        if o.cmd == 'look':
            for f in o.files: print('\n'.join(look(read(f))))
            return 0
        p = Path(o.spec)
        if not p.exists(): raise Stop(f'File not found: {p}')
        try: spec = json.loads(p.read_text(encoding='utf-8'))
        except json.JSONDecodeError as x: raise Stop(f'{p.name} is not valid JSON: line {x.lineno}, {x.msg}')
        tables, facts = work(spec, p.parent)
        if o.cmd == 'facts':
            for f in facts.values(): print(f"{f['id']:<28}{f['shown']:>14}   " + (f"{f['how']}, {len(f['lines'])} rows, {f['where']}" + (f"  << {f['blank']} BLANK CELLS SKIPPED" if f.get('blank') else '') if 'lines' in f else f['how'].format(*f['parts'])))
            return 0
        probs, used = check(spec, facts)
        if probs: print(f'STOPPED: {len(probs)} problem(s). No report was written.\n' + '\n'.join('  - ' + x for x in probs), file=sys.stderr); return 1
        if not used: raise Stop('The report uses no facts')
        out = Path(o.out); out.parent.mkdir(parents=True, exist_ok=True); page = build(spec, tables, facts, used); out.write_text(page, encoding='utf-8')
        print(f'OK    {out}  {len(page.encode()) / 1024:.0f} KB, {len(used)} numbers, each with a receipt'); idle = [f for f in facts if f not in used and not any(f in g.get('parts', []) for g in facts.values())]
        if idle: print('NOTE  Worked out but never shown:', ', '.join(idle))
        blanks = [f"{f['id']} ({f['blank']})" for f in facts.values() if f.get('blank')]
        if blanks: print('NOTE  Blank cells were skipped in:', ', '.join(blanks))
        print('NOTE  The rows behind each number are inside the file. Anyone who opens it can read them.'); return 0
    except Stop as x: print('ERROR ', x, file=sys.stderr); return 1
if __name__ == '__main__': sys.exit(main())
