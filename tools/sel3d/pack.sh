#!/bin/bash
# pack.sh <raw dir> <out dir> <gltf-transform bin>: the fetched models -> small .glb (meshopt, WebP 1024, simplified to about the given share of triangles)
RAW=$1; OUT=$2; GT=$3
pk() { local a=$1 r=$2 ts=${3:-1024}; [ -f "$OUT/$a.glb" ] && return; "$GT" optimize "$RAW/$a/$a.gltf" "$OUT/$a.glb" --texture-compress webp --texture-size $ts --compress meshopt --simplify-ratio $r --simplify-error 0.002 --flatten false --join false --instance false --palette false >/dev/null 2>&1; echo "$a $(stat -c %s "$OUT/$a.glb" 2>/dev/null)"; }
pk modular_fort_01 1 2048; pk large_castle_door 1; pk rock_moss_set_01 0.08 512; pk rock_moss_set_02 0.08 512; pk boulder_01 0.03 512; pk dead_tree_trunk 0.04 512; pk wooden_barrels_01 0.2 512; pk wooden_crate_02 1 512
pk kite_shield 0.6 512; pk gothic_statue 0.5; pk grass_medium_01 0.3 512; pk fern_02 1 512; pk treasure_chest 0.12 512; pk wooden_bucket_01 1 512
pk tree_stump_01 0.06 512; pk shrub_02 0.5; pk wooden_ladder 0.6 512; pk lion_head 0.15 512; pk wooden_lantern_01 1 512
pk weed_plant_02 0.6 512; pk nettle_plant 0.5 512; pk periwinkle_plant 0.3 512; pk root_cluster_01 0.05 512; pk dry_branches_medium_01 0.3 512
pk antique_estoc 0.25 512; pk ornate_war_hammer 0.2 512; pk wooden_axe_03 0.3 512; pk wine_barrel_01 0.5 512
