#!/bin/bash
# pack_w.sh <gltf-transform bin>: every weapon and shield of the game (tools/autorig/weapons) -> rpg/sel3d/w (meshopt, WebP 512), for the hands of the 3D heroes.
# Only what a character really carries is downloaded.
cd "$(dirname "$0")/../.." || exit 1; GT=$1
one() { local a=$(basename "$1" .glb) n; [ -f "rpg/sel3d/w/$a.glb" ] && return; n=$(python3 -I -c "import json,struct,sys;b=open(sys.argv[1],'rb').read();j=json.loads(b[20:20+struct.unpack('<I',b[12:16])[0]]);print(min(1,3200/sum(j['accessors'][p['indices']]['count']/3 for m in j['meshes'] for p in m['primitives'])))" "$1")
  "$GT" optimize "$1" "rpg/sel3d/w/$a.glb" --texture-compress webp --texture-size 512 --compress meshopt --simplify-ratio "$n" --simplify-error 0.004 --flatten false --join false --instance false --palette false >/dev/null 2>&1; echo "$a $(stat -c %s "rpg/sel3d/w/$a.glb" 2>/dev/null)"; }
export -f one; export GT; ls tools/autorig/weapons/*.glb | xargs -P 4 -I{} bash -c 'one {}'
