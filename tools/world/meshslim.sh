#!/bin/sh
# Meshy GLBs -> forge copies: weld, simplify to ~8% of the triangles, textures at most 2048 (tools/world/meshy/s/<id>.glb, git-ignored)
# GT=path/to/gltf-transform sh tools/world/meshslim.sh [ids...]
cd "$(dirname "$0")/meshy" && mkdir -p s && for f in ${@:-*.glb}; do i=$(basename "$f" .glb); [ -f "$i.glb" ] || continue; [ -f "s/$i.glb" ] && continue
  "$GT" weld "$i.glb" s/_a.glb >/dev/null && "$GT" simplify s/_a.glb s/_b.glb --ratio 0.08 --error 0.0008 >/dev/null && "$GT" resize s/_b.glb "s/$i.glb" --width 2048 --height 2048 >/dev/null && echo "$i $(du -k s/$i.glb | cut -f1)KB"; done; rm -f s/_a.glb s/_b.glb
