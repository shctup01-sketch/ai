#!/usr/bin/env python3
"""The sheets of every finished character: which clip moments become which frames. Runs studio_bake.js for one character or part of it.
   python3 tools/autorig/studio_jobs.py mage_m <out> [sheets, e.g. 025] [weapon filter, comma separated]     (th = the druids' spear set: druidt_m:th)"""
import sys, json, subprocess, os
HERE = os.path.dirname(os.path.abspath(__file__))
SW = 'sword-basic sw-wind sw-oath sw-miner sw-frost sw-dk sw-sand sw-obsid sw-witch shield-wood-round sd-big sd-bone sd-orc sd-steel sd-lizard sd-fsilver sd-garg'.split()
BA = 'wood-bow moonwood-bow shadow-thorn-bow dragon-fang-bow frost-fang-bow sky-dragon-bow void-crystal-bow jade-crescent-bow bw-bone'.split()
BD = 'bw-app bw-hunter bw-orc bw-harpy bw-frost bw-silver bw-obsid bw-siren bw-bone'.split()
ST = 'st-app st-oak st-crystal st-silver st-spirit st-frost st-flame st-obsid st-dark st-skull st-orc'.split()
TW = 'gs-steel gs-giant gs-oath gs-obsid ax-wood ax-orc mc-fire mc-troll'.split(); SP = 'sp-garg sp-lizard'.split()
MAGE = [.12, .24, .34, .42, .49, .55, .60, .66, .73, .81, .90, .98]
BOW = [.1, .2, .26, .335, .46, .66, .70, .74, .79, .85, .92, .98]; LH = 'mixamorig_LeftHandMiddle1'
SPIN = dict(clip='skill', u=[.06, .14, .2, .26, .32, .38, .425, .5, .6, .72, .79, .93])
# the druids' two-handers: the wide one-handed cut the owner chose (motion file of draen-assets 9980717, put into the later model with swapclip.mjs: MODELS = a folder with that model)
SWEEP = dict(clip='atk', u=[.06, .15, .23, .3, .345, .38, .41, .445, .52, .66, .78, .92])
def bow(aim): return dict(clip='atk', u=BOW, shot=6, hand=LH, string=[.2, .33, .69], aim=aim)
# id: set, model, query, weapons, idle frames, atk, skill, extra for all
C = {
 'mage_m': ('mages', 'mage-m', 'ex=.8&dk=.85', ST, 16, dict(clip='atk', u=MAGE, shot=5), dict(clip='skill', u=MAGE), {}),
 'mage_f': ('mages', 'mage-f', 'ex=.8&dk=.85', ST, 16, dict(clip='atk', u=MAGE, shot=5), dict(clip='skill', u=MAGE), {}),
 'knight_m': ('knights', 'knight-m', 'ex=.88&len=1.2', SW, 12, dict(clip='atk', u=[.08, .14, .19, .24, .275, .30, .325, .35, .375, .40, .425, .47, .6, .72, .82, .94]), dict(clip='skill', u=[.2, .3, .365, .44, .51, .58, .63, .68, .74, .81, .9, .98]), dict(order=['sw-wind', 'sd-big'])),
 'knight_f': ('knights', 'knight-f', 'ex=.88&len=1.15', SW, 12, dict(clip='atk', u=[.12, .24, .31, .355, .40, .43, .48, .6, .72, .8, .88, .96]), dict(clip='skill', u=[.12, .2, .275, .325, .365, .46, .58, .64, .69, .76, .86, .97]), dict(order=['sw-wind', 'sd-big'])),
 'archer_m': ('archers', 'archer-m', 'ex=.8&dk=.8', BA, 16, bow(-60), None, {}),
 'archer_f': ('archers', 'archer-f', 'ex=.8&dk=.85&al=.94', BA, 16, bow(-65), None, {}),
 'druid_m': ('druids', 'druid-m-bow', 'ex=.8&dk=.85', BD, 16, bow(-60), dict(clip='skill', u=[.08, .16, .21, .25, .4, .68, .73, .77, .82, .87, .93, .98], string=[.175, .24, .72], aim=-63), {}),
 'druid_f': ('druids', 'druid-f-bow', 'ex=.8&dk=.85&al=.9', BD, 16, bow(-61), dict(clip='skill', u=[.08, .16, .21, .25, .4, .68, .73, .77, .82, .87, .93, .98], string=[.175, .24, .72], aim=-67), {}),
 'druidt_m': ('druids', 'druid-m', 'ex=.8&dk=.85', TW, 16, SWEEP, SPIN, {}),
 'druidt_f': ('druids', 'druid-f', 'ex=.8&dk=.85', TW, 16, SWEEP, SPIN, {}),
}
for k in 'mf': a = list(C['druidt_' + k]); a[1] += '-spear'; a[3] = SP; a[5] = dict(clip='atk', u=[.1, .2, .32, .42, .48, .53, .58, .66, .75, .83, .91, .98]); a[7] = dict(min=1.05); C[f'druidt_{k}:th'] = tuple(a)


def idle(cid, n):   # the male druid's 11 s idle looks all around: its first quarter, there and back, breathes calmly
    import math
    return dict(clip='idle', u=[round(.135 * (1 - math.cos(2 * math.pi * f / n)), 4) for f in range(n)]) if cid[:8] == 'druidt_m' else dict(clip='idle', n=n)


def jobs(cid):
    st, model, q, w, ni, atk, skill, ex = C[cid]
    J = {0: idle(cid, ni), 1: dict(clip='walk', n=16, drift=1), 2: atk, 3: skill, 4: dict(clip='hit', u=[.05, .15, .25, .35, .48, .62, .78, .95]), 5: dict(clip='death', n=8, arc=1), 6: dict(clip='pick', n=8)}
    return {k: {**ex, **v, 'sheet': k} for k, v in J.items() if v}


if __name__ == '__main__':
    cid, out = sys.argv[1:3]; J = jobs(cid); pick = sys.argv[3] if len(sys.argv) > 3 else ''.join(map(str, J)); st, model, q, w, *_ = C[cid]
    if len(sys.argv) > 4: w = sys.argv[4].split(',')
    sys.exit(subprocess.run(['node', os.path.join(HERE, 'studio_bake.js'), f'set={st}&id={model}&c={os.environ.get("CELL","256")}&ss={os.environ.get("SS","2")}&{q}&w={",".join(w)}', out, json.dumps([J[int(k)] for k in pick if int(k) in J])]).returncode)
