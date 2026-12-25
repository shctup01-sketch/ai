#!/usr/bin/env python3
"""Game sheets in layers: a bare-handed body + one layer per weapon item, all on the same 192px grid.
   python3 tools/autorig/wsheets.py knight_f archer_m ...            body + every item the character can hold
   python3 tools/autorig/wsheets.py knight_m --items sword --no-body  only (re)render one item's layer
   python3 tools/autorig/wsheets.py --manifest                       only rewrite rpg/chars/weapons.json

Body  : rpg/chars/<id>/0..5.webp (+ port.webp), rendered with ?wl=none, packed by tools/charsprite/c2pack.py (pixel pass + restyle).
Layer : rpg/chars/<id>/w_<item>_0..5.webp, rendered with ?wl=<item>: only that item, the body as a holdout (depth only), so the parts
        behind the body are already cut out and the game simply draws body, then the layers on top. Same pixel pass, restyled with
        the BODY's stats (same contrast/sharpening), lossless webp with alpha. The item's ground shadow is in its layer.
knight_m (rpg/kn) comes from tools/autorig/knight (the original knight scene), packed with the same pixel pass and no restyle
(it is the reference the others are restyled to).
Ids are characters of tools/autorig/models.json (auto-rigged) plus knight_m. Items: tools/autorig/weapons.json (add_weapon.py adds them)."""
import argparse, json, os, subprocess, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../..')); CS = os.path.join(REPO, 'tools/charsprite')
RAW = os.path.join(CS, 'c2out/raw'); CHARS = os.path.join(REPO, 'rpg/chars'); sys.path.insert(0, CS)
ENV = dict(os.environ, NODE_PATH=(os.environ.get('NODE_PATH', '') + ':/opt/node22/lib/node_modules').strip(':'))
TYPE_CLS = {'sword': 'knight', 'club': 'knight', 'axe': 'knight', 'spear': 'knight', 'shield': 'knight', 'bow': 'archer', 'staff': 'mage'}; SLOT = {'sword': 'main', 'club': 'main', 'axe': 'main', 'spear': 'main', 'bow': 'main', 'staff': 'main', 'shield': 'off'}
MOUNT = {'club': 'sword', 'axe': 'sword', 'spear': 'sword'}   # held/swung like this type
# sheet r <- (job, row, frames) for the hero2 renders (same as c2pack.py)
SRC = {0: ('a', 0, 12), 1: ('w', 0, 16), 2: ('a', 1, 12), 3: ('a', 2, 12), 4: ('h', 0, 8), 5: ('h', 1, 8)}
H2JOBS = {'a': 'fr=12&rows=idle,atk,skill', 'w': 'fr=16&rows=walk', 'h': 'fr=8&rows=hit,death'}
# the knight: one render per sheet (rows of tools/autorig/knight/render.html, exactly as rpg/kn was made)
KNQ = '?world=1&raw=1&hd=1&pal=1'; KNJOBS = {0: 'fr=12&rows=p_idle', 1: 'fr=16&rows=p_walk', 2: 'fr=16&rows=p_cut&rk=1.25', 3: 'fr=12&rows=p_spin', 4: 'fr=8&rows=p_hit', 5: 'fr=8&rows=p_death'}
KN_ITEMS_TYPES = ['sword', 'shield']
# --ns (no shield in the off hand): the body with the left arm let down (weapons.js W.arm, ?ns=1) -> n0..n6.webp, and the main-hand
# layers cut out against that body -> w_<item>_n0..n6.webp. The game uses them when nothing is in the off hand (chars.json "ns": 1).
NS = {'q': '', 't': '', 'p': ''}
# weapon attack motions (mosheets.py): camera scale (rk) of the attack sheet per character and motion set, wide enough for the lunge and
# the weapon's reach; the game draws that sheet this much larger (rpg/chars/weapons.json chars.<id>.mo)
MO_ROWS = {'th': [2, 3, 5, 6]}   # sheets a set replaces (default: only 2, the attack)
MO_RK = {'knight_m': {'tw': 1.25, 'th': {2: 1.25, 3: 1.3, 5: 1.55, 6: 1.35}, 'st': 1.25}, 'knight_f': {'tw': 1.2, 'th': {2: 1.05, 3: 1.3, 5: 1.78, 6: 1.12}, 'st': 1},
         'druidt_m': {'tw': 1.25, 'th': {2: 1.1, 3: 1.3, 5: 1.78, 6: 1.15}}, 'druidt_f': {'tw': 1.2, 'th': {2: 1.05, 3: 1.3, 5: 1.78, 6: 1.12}}}   # druids holding a two-hander (their bow look is druid_m / druid_f)   # a number, or per sheet
def mo_rk(cid, mo, r): k = MO_RK[cid][mo]; return k[r] if isinstance(k, dict) else k


def load(p): return json.load(open(p))
def items_reg(): r = load(os.path.join(HERE, 'weapons.json')); r.pop('_readme', None); return r
def models(): r = load(os.path.join(HERE, 'models.json')); r.pop('_readme', None); return r


def types_of(cid):
    if cid == 'knight_m': return KN_ITEMS_TYPES
    m = models()[cid]; t = list((m.get('mounts') or {}).keys())
    if m.get('weapon'): t.append(m['weapon'])
    return t


def items_for(cid):
    ts = types_of(cid); return [i for i, it in items_reg().items() if MOUNT.get(it['type'], it['type']) in ts]


def char_dir(cid):
    cj = load(os.path.join(CHARS, 'chars.json')); d = cj.get(cid, {}).get('dir', f'chars/{cid}/')
    return os.path.join(REPO, 'rpg', d)


def run(cmd, out=None):
    if os.environ.get('NORENDER'):   # re-pack only: reuse the raw render already in c2out/raw
        ok = os.path.exists(cmd[-1]); print('' if ok else 'MISSING ' + cmd[-1], end=''); return ok
    for k in range(2):   # SwiftShader very rarely dies; one retry
        r = subprocess.run(cmd, cwd=CS, env=ENV, capture_output=True, text=True)
        if r.returncode == 0:
            if out: open(out, 'w').write(r.stdout)
            return True
    print('FAIL', ' '.join(cmd[2:]), r.stdout[-300:], r.stderr[-300:]); return False


PICK = {'h2': ('p', 'fr=8&rows=pick'), 'kn': (6, 'fr=8&rows=p_pick')}   # sheet 6: the pick-up row (bend down to the ground), added after the six original sheets


def render(cid, passes, jobs, pick=False):
    """passes: 'none' (body) and/or item ids. raw files: c2out/raw/<cid>[@item]_<job>_<dir>.png"""
    os.makedirs(RAW, exist_ok=True); work = []
    for wl in passes:
        tag = cid + NS['t'] if wl == 'none' else f"{cid}{NS['t']}@{wl}"
        for d in range(8):
            if cid == 'knight_m':
                sh = (items_reg().get(wl) or {}).get('kn_shield'); sh = '&sh=' + urllib.parse.quote(json.dumps(sh)) if sh else ''   # per-item shield mount on the knight's forearm (crimson.js opt.shield)
                for r, q in ([PICK['kn']] if pick else KNJOBS.items()): work.append((['node', os.path.join(HERE, 'knight/kn.js'), f'{KNQ}&dir={d}&{q}&wl={wl}{sh}', f'{RAW}/{tag}_k{r}_{d}.png'], None))
            else:
                for j, q in ([PICK['h2']] if pick else H2JOBS.items()):
                    work.append((['node', os.path.join(HERE, 'render.js'), f"?ch={cid}&dir={d}&{q}&wl={wl}{NS['q']}" + ('&fist=1' if models().get(cid, {}).get('fist') else ''), f'{RAW}/{tag}_{j}_{d}.png'],   # models.json fist: hands close on the staff, the free hand rests curled (weapons.js W.fist)
                                 None if NS['t'] else f'{RAW}/{tag}_drift_{d}.txt' if j == 'w' and wl == 'none' else f'{RAW}/{tag}_shot_{d}.txt' if j == 'a' and wl == 'none' else None))   # shot: arrow release point (drawing archers)
    only = os.environ.get('ONLYJ')   # ONLYJ=w: re-render only that job's strips (a = idle/atk/skill, w = walk, h = hit/death); the others are reused from c2out/raw when they are there
    if only and not pick: work = [w for w in work if f'_{only}_' in os.path.basename(w[0][-1]) or not os.path.exists(w[0][-1])]
    t = time.time()
    with ThreadPoolExecutor(jobs) as ex: ok = all(ex.map(lambda w: run(*w), work))
    print(f'{cid}: rendered {len(work)} strips ({", ".join(passes)}) in {time.time() - t:.0f}s'); return ok


def sheets_raw(tag, knight):
    from PIL import Image
    C = 256; out = {}
    for r in range(6):
        if knight:
            rows = [Image.open(f'{RAW}/{tag}_k{r}_{d}.png') for d in range(8)]; n = rows[0].width // C
            sh = Image.new('RGBA', (n * C, 8 * C), (0, 0, 0, 0))
            for d, a in enumerate(rows): sh.paste(a.crop((0, 0, n * C, C)), (0, d * C))
        else:
            j, row, n = SRC[r]; sh = Image.new('RGBA', (n * C, 8 * C), (0, 0, 0, 0))
            for d in range(8): sh.paste(Image.open(f'{RAW}/{tag}_{j}_{d}.png').crop((0, row * C, n * C, row * C + C)), (0, d * C))
        out[r] = sh
    return out


def pack_body(cid):
    from pix2 import pixelate
    from PIL import Image
    if cid == 'knight_m':   # the reference: pixel pass only, exactly as rpg/kn was packed
        dst = char_dir(cid)
        for r, sh in sheets_raw(cid, True).items(): pixelate(sh, cell=192, colors=160, edge=0.1, sharp=30).save(f'{dst}/{r}.webp', quality=90, alpha_quality=90, method=6)
        return
    r = subprocess.run([sys.executable, 'c2pack.py', cid], cwd=CS, capture_output=True, text=True); print(r.stdout.strip()[-400:], r.stderr.strip()[-400:])


def body_style(cid):
    """the stats/sharpening restyle() used on this character's body (recomputed from the same pixel pass), so layers match it"""
    from pix2 import pixelate
    from stylematch import _stats, fit, knight_ref
    import numpy as np
    pix = {r: pixelate(sh, cell=192, colors=160, edge=0.1, sharp=30) for r, sh in sheets_raw(cid, False).items()}
    st = [_stats(pix[r]) for r in range(6)]; cur = {k: float(np.mean([s[k] for s in st])) for k in st[0]}; ref = knight_ref()
    return cur, ref, fit(pix[0], cur, ref)


def pack_layers(cid, items):
    from pix2 import pixelate
    from stylematch import match
    dst = char_dir(cid); kn = cid == 'knight_m'; style = None if kn else body_style(cid); sizes = {}
    for it in ([None] if NS['t'] else []) + items:   # --ns: the arm-down body is packed here too, styled like the layers (= like the body)
        tot = 0
        for r, sh in sheets_raw(cid + NS['t'] if it is None else f"{cid}{NS['t']}@{it}", kn).items():
            im = pixelate(sh, cell=192, colors=160, edge=0.1, sharp=30)
            if style: cur, ref, pct = style; im = match(im, cur, ref, pct=pct)
            p = f"{dst}/{NS['p']}{r}.webp" if it is None else f"{dst}/w_{it}_{NS['p']}{r}.webp"; im.save(p, quality=90, alpha_quality=90, method=6); tot += os.path.getsize(p)
        sizes[it] = tot; print(f'{cid}: layer {it} -> {os.path.relpath(dst, REPO)}/w_{it}_0..5.webp ({tot / 1024:.0f} KB)')
    return sizes


def pack_pick(cid, items, body=True):
    """sheet 6 (pick-up) of the body and of every layer, styled exactly like the other six (their stats, not its own)"""
    from pix2 import pixelate
    from stylematch import match
    from PIL import Image
    dst = char_dir(cid); kn = cid == 'knight_m'; style = None if kn else body_style(cid); C = 256; tot = 0
    for it in ([None] if body else []) + items:
        tag = cid + NS['t'] if it is None else f"{cid}{NS['t']}@{it}"; sh = Image.new('RGBA', (8 * C, 8 * C), (0, 0, 0, 0))
        for d in range(8): sh.paste(Image.open(f'{RAW}/{tag}_k6_{d}.png' if kn else f'{RAW}/{tag}_p_{d}.png').crop((0, 0, 8 * C, C)), (0, d * C))
        im = pixelate(sh, cell=192, colors=160, edge=0.1, sharp=30)
        if style: cur, ref, pct = style; im = match(im, cur, ref, pct=pct)
        p = f"{dst}/{NS['p']}6.webp" if it is None else f"{dst}/w_{it}_{NS['p']}6.webp"; im.save(p, quality=90, alpha_quality=90, method=6); tot += os.path.getsize(p)
    print(f'{cid}: pick sheets (body + {len(items)} layers) {tot / 1024:.0f} KB')


def manifest():
    """rpg/chars/weapons.json: items, which characters can hold them, and the layer file pattern (see tools/autorig/CHARS.md)"""
    reg = items_reg(); cj = load(os.path.join(CHARS, 'chars.json')); chars = {}
    for cid, c in cj.items():
        if cid.startswith('_'): continue
        d = os.path.join(REPO, 'rpg', c['dir']); have = sorted({f[2:].rsplit('_', 1)[0] for f in os.listdir(d) if f.startswith('w_') and f.endswith('_0.webp')}) if os.path.isdir(d) else []
        have = [i for i in reg if i in have]   # keep registry order
        if not have: continue
        byslot = {}
        for i in sorted(have, key=lambda i: not reg[i].get('default')): byslot.setdefault(SLOT[reg[i]['type']], i)   # the default item of each slot first
        chars[cid] = {'items': have, 'default': byslot}
        lo = os.path.join(HERE, 'layerorder.json'); lo = load(lo).get(cid) if os.path.exists(lo) else None
        if lo: chars[cid]['under'] = lo   # cells where the weapon is drawn under the shield (layerorder.py)
        mo = {m: k for m, k in MO_RK.get(cid, {}).items() if os.path.exists(f'{d}/2{m}.webp') or os.path.exists(f'{d}/n2{m}.webp')}
        if mo: chars[cid]['mo'] = mo
    out = {'_readme': '무기 레이어. 몸 시트(0~5.webp)는 맨손. 장착한 무기마다 같은 칸·프레임의 레이어 시트를 몸 위에 그린다: '
                      'file = dir + "w_" + item + "_" + sheet + ".webp" (sheet 0~5, 몸 시트와 같은 크기). 무기 뒤로 가려지는 몸 부분은 이미 잘려 있음. '
                      '그리는 순서: 몸 -> off(방패) -> main(검/활/지팡이). 레이어에 무기 그림자 포함. 새 무기: python3 tools/autorig/add_weapon.py (tools/autorig/README.md).',
           'file': '{dir}w_{item}_{sheet}.webp', 'order': ['off', 'main'], 'mo': MO_ROWS,
           'items': {i: dict({'name': it['name'], 'type': it['type'], 'slot': SLOT[it['type']], 'cls': it.get('cls', TYPE_CLS[it['type']])}, **({'note': it['note']} if it.get('note') else {}), **({'mo': it['mo']} if it.get('mo') else {}), **({'default': True} if it.get('default') else {})) for i, it in reg.items()},
           'chars': chars}
    open(os.path.join(CHARS, 'weapons.json'), 'w').write(json.dumps(out, ensure_ascii=False, indent=1)); print('wrote rpg/chars/weapons.json:', {k: v['items'] for k, v in chars.items()})


def sizes_report(cid):
    d = char_dir(cid); fs = [f for f in os.listdir(d) if f.endswith('.webp')]
    body = sum(os.path.getsize(f'{d}/{f}') for f in fs if not f.startswith('w_')); lay = sum(os.path.getsize(f'{d}/{f}') for f in fs if f.startswith('w_'))
    print(f'{cid}: body {body / 1024:.0f} KB + layers {lay / 1024:.0f} KB = {(body + lay) / 1024:.0f} KB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('ids', nargs='*'); ap.add_argument('--items', help='comma list (default: every item the character can hold)')
    ap.add_argument('--no-body', action='store_true'); ap.add_argument('--jobs', type=int, default=int(os.environ.get('JOBS', 4)))
    ap.add_argument('--manifest', action='store_true', help='only rewrite rpg/chars/weapons.json'); ap.add_argument('--pick', action='store_true', help='only the pick-up sheet (6.webp, w_<item>_6.webp)')
    ap.add_argument('--ns', action='store_true', help='the no-shield set: arm-down body n0..n6 + main-hand layers w_<item>_n0..n6 (use with --no-body; give --items the main-hand items)')
    a = ap.parse_args()
    if a.ns: NS.update(q='&ns=1', t='~ns', p='n'); a.no_body = True
    if not a.manifest:
        for cid in a.ids:
            items = [i for i in (a.items.split(',') if a.items else items_for(cid)) if i in items_for(cid)]
            passes = ([] if a.no_body and not a.ns else ['none']) + items
            if a.pick:
                if render(cid, passes, a.jobs, True): pack_pick(cid, items, not a.no_body or a.ns)
                continue
            if not render(cid, passes, a.jobs): print(cid, 'render failed'); continue
            if cid != 'knight_m' and not a.no_body and not os.environ.get('NORENDER'): subprocess.run(['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&port=1', f'c2out/port_{cid}.png'], cwd=CS, env=ENV, capture_output=True)
            if not a.no_body: pack_body(cid)
            pack_layers(cid, items)
            if not a.ns: sizes_report(cid)
    manifest()


if __name__ == '__main__':
    main()
