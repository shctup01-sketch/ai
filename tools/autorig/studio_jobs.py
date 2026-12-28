#!/usr/bin/env python3
"""The sheets of every finished character: which clip moments become which frames. Runs studio_bake.js for one character or part of it.
   python3 tools/autorig/studio_jobs.py mage_m <out> [sheets, e.g. 025] [weapon filter, comma separated]"""
import sys, json, subprocess, os
HERE = os.path.dirname(os.path.abspath(__file__))
SW = 'sword-basic sw-wind sw-oath sw-miner sw-frost sw-dk sw-sand sw-obsid sw-witch shield-wood-round sd-big sd-bone sd-orc sd-steel sd-lizard sd-fsilver sd-garg'.split()
BA = 'wood-bow moonwood-bow shadow-thorn-bow dragon-fang-bow frost-fang-bow sky-dragon-bow void-crystal-bow jade-crescent-bow bw-bone'.split()
ST = 'st-app st-oak st-crystal st-silver st-spirit st-frost st-flame st-obsid st-dark st-skull st-orc'.split()
MAGE = [.12, .24, .34, .42, .49, .55, .60, .66, .73, .81, .90, .98]
BOW = [.1, .2, .26, .335, .46, .66, .70, .74, .79, .85, .92, .98]; LH = 'mixamorig_LeftHandMiddle1'
def bow(aim): return dict(clip='atk', u=BOW, shot=6, hand=LH, string=[.2, .33, .69], aim=aim)
# id: set, model, query, weapons, idle frames, atk, skill, extra for all
C = {
 'mage_m': ('mages', 'mage-m', 'ex=.8&dk=.85', ST, 16, dict(clip='atk', u=MAGE, shot=5), dict(clip='skill', u=MAGE), {}),
 'mage_f': ('mages', 'mage-f', 'ex=.8&dk=.85', ST, 16, dict(clip='atk', u=MAGE, shot=5), dict(clip='skill', u=MAGE), {}),
 'knight_m': ('knights', 'knight-m', 'ex=.88&len=1.2', SW, 12, dict(clip='atk', u=[.08, .14, .19, .24, .275, .30, .325, .35, .375, .40, .425, .47, .6, .72, .82, .94]), dict(clip='skill', u=[.2, .3, .365, .44, .51, .58, .63, .68, .74, .81, .9, .98]), dict(order=['sw-wind', 'sd-big'])),
 'knight_f': ('knights', 'knight-f', 'ex=.88&len=1.15', SW, 12, dict(clip='atk', u=[.12, .24, .31, .355, .40, .43, .48, .6, .72, .8, .88, .96]), dict(clip='skill', u=[.12, .2, .275, .325, .365, .46, .58, .64, .69, .76, .86, .97]), dict(order=['sw-wind', 'sd-big'])),
 'archer_m': ('archers', 'archer-m', 'ex=.8&dk=.8', BA, 16, bow(-60), None, {}),
 'archer_f': ('archers', 'archer-f', 'ex=.8&dk=.85&al=.94', BA, 16, bow(-65), None, {}),
 # the druids carry the mages' staves and move with the mages' motions, laid on their own bones while they are drawn: tools/autorig/staffdruid (no browser)
 'druid_m': ('druids', 'druid-m', 'ex=.8&dk=.85', ST, 16, dict(clip='atk', u=MAGE, shot=5), dict(clip='skill', u=MAGE), {}),
 'druid_f': ('druids', 'druid-f', 'ex=.8&dk=.85', ST, 16, dict(clip='atk', u=MAGE, shot=5), dict(clip='skill', u=MAGE), {}),
}


def idle(cid, n): return dict(clip='idle', n=n)


def jobs(cid):
    st, model, q, w, ni, atk, skill, ex = C[cid]
    J = {0: idle(cid, ni), 1: dict(clip='walk', n=16, drift=1), 2: atk, 3: skill, 4: dict(clip='hit', u=[.05, .15, .25, .35, .48, .62, .78, .95]), 5: dict(clip='death', n=8, arc=1), 6: dict(clip='pick', n=8)}
    return {k: {**ex, **v, 'sheet': k} for k, v in J.items() if v}


if __name__ == '__main__':
    cid, out = sys.argv[1:3]; J = jobs(cid); pick = sys.argv[3] if len(sys.argv) > 3 else ''.join(map(str, J)); st, model, q, w, *_ = C[cid]
    if len(sys.argv) > 4: w = sys.argv[4].split(',')
    sys.exit(subprocess.run(['node', os.path.join(HERE, 'studio_bake.js'), f'set={st}&id={model}&c={os.environ.get("CELL","256")}&ss={os.environ.get("SS","2")}&{q}&w={",".join(w)}', out, json.dumps([J[int(k)] for k in pick if int(k) in J])]).returncode)
