#!/bin/bash
# bake.sh <out> [m|f ...] : all sheets of the staff druids, for tools/autorig/studio_pack.py druid_m <out>/full_m; and the large figures for the character screens, for studio_sel.py pack druid_m <out>/sel
# NODE_PATH: a folder with three@0.133 gl @napi-rs/canvas; MODELS: the private folder that holds characters/. Needs xvfb-run. About 4 GB of memory for each of the jobs at once
D=$(cd "$(dirname "$0")" && pwd); O=$1; shift; mkdir -p "$O"; W=st-app,st-oak,st-crystal,st-silver,st-spirit,st-frost,st-flame,st-obsid,st-dark,st-skull,st-orc; MA='"u":[0.12,0.24,0.34,0.42,0.49,0.55,0.60,0.66,0.73,0.81,0.90,0.98]'
J=('{"clip":"idle","n":16,"sheet":0}' '{"clip":"walk","n":16,"drift":1,"sheet":1}' "{\"clip\":\"atk\",$MA,\"shot\":5,\"sheet\":2}" "{\"clip\":\"skill\",$MA,\"sheet\":3}" '{"clip":"hit","u":[0.05,0.15,0.25,0.35,0.48,0.62,0.78,0.95],"sheet":4}' '{"clip":"death","n":8,"arc":1,"sheet":5}' '{"clip":"pick","n":8,"sheet":6}')
run() { PATCH=$D/patch.js xvfb-run -a -s "-screen 0 640x480x24" node --expose-gc "$D/$1" "set=druids&id=druid-$2&c=256&ss=2&ex=.8&dk=.85&w=$W" "$3" "[$4]"; }
for k in ${@:-m f}; do for j in "${J[@]}"; do run bake.js $k "$O/full_$k" "$j"; done
  for d in 1 0 2 3 4 5 6 7; do run selbake.js $k "$O/sel/druid_$k" "{\"sel\":1,\"pre\":\"i${d}_\",\"dirs\":[$d],\"px\":300,\"w\":3.0,\"h\":3.1,\"y0\":-0.35,\"clip\":\"idle\",\"n\":20}"; done
  run selbake.js $k "$O/sel/druid_$k" '{"sel":1,"pre":"a1_","dirs":[1],"px":300,"w":4.6,"h":3.7,"y0":-0.45,"clip":"skill","arc":1,"n":28}'; done
