#!/usr/bin/env python3
"""Attack sheets of the weapons that are not swung like the arming sword (weapons.json "mo": tw | th | st, motions in weapons.js WPN.mot).

  tw  two-hand chop   (greatswords, great axes, mauls)   no shield
  th  spear thrust    (spears)                          no shield
  st  dagger stab     (daggers)                         with or without a shield
  xb  crossbow        (archers' crossbows)              held level, stock to the cheek, nothing drawn; attack and skill sheets (2, 3)

Only sheet 2 (attack) differs (xb: 2 and 3; th: 2, 3, 5, 6 - same skill/death/pick motions, wider camera for the long spear); frame count and hit frame stay the character's own (chars.json ka.atk), so the game logic is untouched.
Files, next to the ordinary ones (the game picks them by the main-hand item's "mo" in rpg/chars/weapons.json):
  body        <ns><sheet><mo>.webp      e.g. 2tw.webp, n2st.webp      (ns = 'n' on characters with a no-shield set, when no shield is worn)
  main item   w_<item>_<ns>2.webp       the item's ordinary attack layer, rendered in its own motion (replaces the sword-swing one)
  shield      w_<shield>_2st.webp       shields under the dagger stab

  python3 tools/autorig/mosheets.py                 # every knight, every item with "mo", all bodies and shields
  python3 tools/autorig/mosheets.py --items gs_new  # after add_weapon.py + wsheets.py for a new two-hander/spear/dagger (wsheets writes the sword-swing layer first)
"""
import argparse, json, os, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import wsheets as W
from wsheets import HERE, RAW, CS

SETS = {'tw': {'shield': False}, 'th': {'shield': False}, 'st': {'shield': True}, 'xb': {'shield': False}}
CHARS = {'knight_m': {'fr': 16, 'hit': 9, 'ns': False}, 'knight_f': {'fr': 12, 'hit': 4, 'ns': True}, 'archer_m': {'fr': 12, 'hit': 6, 'ns': False}, 'archer_f': {'fr': 12, 'hit': 6, 'ns': False}, 'druidt_m': {'fr': 12, 'hit': 6, 'ns': False}, 'druidt_f': {'fr': 12, 'hit': 6, 'ns': False}}   # = chars.json ka.atk
# sheet -> (row, frames) of the two renderers; which sheets a set replaces: wsheets.MO_ROWS (th: the long spear needs the wider camera on every row it leaves the cell in)
KN_ROW = {2: ('p_mo', 16), 3: ('p_spin', 12), 5: ('p_death', 8), 6: ('p_pick', 8)}; H2_ROW = {2: ('atk', 12), 3: ('skill', 12), 5: ('death', 8), 6: ('pick', 8)}


def jobs_for(cid, items, bodies):
    """[(tag, wl, mo, ns, out file pattern (% sheet))]"""
    reg = W.items_reg(); c = CHARS[cid]; out = []; d = W.char_dir(cid)
    for mo, s in SETS.items():
        if mo not in W.MO_RK.get(cid, {}): continue
        mine = [i for i in items if reg[i].get('mo') == mo and i in W.items_for(cid)]
        if not mine and not bodies: continue
        for ns in ([True] if c['ns'] and not s['shield'] else [False, True] if c['ns'] else [False]):
            n = 'n' if ns else ''
            if bodies: out.append((f'{cid}~{mo}{n}', 'none', mo, ns, f'{d}/{n}%d{mo}.webp'))
            for i in mine: out.append((f'{cid}~{mo}{n}@{i}', i, mo, ns, f'{d}/w_{i}_{n}%d.webp'))
        if s['shield'] and bodies:
            for i in W.items_for(cid):
                if reg[i]['type'] == 'shield': out.append((f'{cid}~{mo}@{i}', i, mo, False, f'{d}/w_{i}_%d{mo}.webp'))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('ids', nargs='*', default=list(CHARS)); ap.add_argument('--items', help='comma list of main-hand items (then no bodies/shields are redone)')
    ap.add_argument('--sets', help='comma list of motion sets (default: all)'); ap.add_argument('--rows', help='comma list of sheets (default: all the set replaces)')
    ap.add_argument('--jobs', type=int, default=int(os.environ.get('JOBS', 4))); a = ap.parse_args()
    from PIL import Image
    from pix2 import pixelate
    from stylematch import match
    reg = W.items_reg(); os.makedirs(RAW, exist_ok=True); C = 256
    for cid in a.ids:
        c = CHARS[cid]; kn = cid == 'knight_m'; items = a.items.split(',') if a.items else [i for i in reg if reg[i].get('mo')]; work = []; mh = c['hit'] / (c['fr'] - 1)
        J = [j for j in jobs_for(cid, items, not a.items) if not a.sets or j[2] in a.sets.split(',')]
        rows = lambda mo: [r for r in W.MO_ROWS.get(mo, [2]) if not a.rows or str(r) in a.rows.split(',')]
        for tag, wl, mo, ns, _ in J:
            for r in rows(mo):
                row, fr = (KN_ROW if kn else H2_ROW)[r]
                for d in range(8):
                    if kn:
                        sh = (reg.get(wl) or {}).get('kn_shield'); sh = '&sh=' + urllib.parse.quote(json.dumps(sh)) if sh else ''
                        q = f"{W.KNQ}&dir={d}&fr={fr}&rows={row}&rk={W.mo_rk(cid, mo, r)}&mo={mo}&mh={mh:.4f}&wl={wl}{sh}"; cmd = ['node', os.path.join(HERE, 'knight/kn.js'), q, f'{RAW}/{tag}_r{r}_{d}.png']
                    else:
                        q = f"?ch={cid}&dir={d}&fr={fr}&rows={row}&rk={W.mo_rk(cid, mo, r)}&mo={mo}&mh={mh:.4f}&wl={wl}{'&ns=1' if ns else ''}"; cmd = ['node', os.path.join(HERE, 'render.js'), q, f'{RAW}/{tag}_r{r}_{d}.png']
                    work.append((cmd, None))
        t = time.time()
        with ThreadPoolExecutor(a.jobs) as ex: ok = all(ex.map(lambda w: W.run(*w), work))
        print(f'{cid}: rendered {len(work)} strips in {time.time() - t:.0f}s', flush=True)
        if not ok: print(cid, 'render failed'); continue
        style = None if kn else W.body_style(cid); tot = 0; n = 0
        for tag, wl, mo, ns, dst in J:
            for r in rows(mo):
                fr = (KN_ROW if kn else H2_ROW)[r][1]; sh = Image.new('RGBA', (fr * C, 8 * C), (0, 0, 0, 0))
                for d in range(8): sh.paste(Image.open(f'{RAW}/{tag}_r{r}_{d}.png').crop((0, 0, fr * C, C)), (0, d * C))
                im = pixelate(sh, cell=192, colors=160, edge=0.1, sharp=30)
                if style: cur, ref, pct = style; im = match(im, cur, ref, pct=pct)
                im.save(dst % r, quality=90, alpha_quality=90, method=6); tot += os.path.getsize(dst % r); n += 1
        print(f'{cid}: {n} motion sheets, {tot / 1024:.0f} KB', flush=True)
    W.manifest(); print('DONE')


if __name__ == '__main__':
    main()
