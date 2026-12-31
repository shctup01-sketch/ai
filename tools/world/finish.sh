# What is done to a built world, in this order (after beach.py and fires.py): bash finish.sh <rpg/world> <folder of the painted floors>
# then: node tools/mapcheck/mapcheck.js <rpg/world> --out <out>; if field_spots.csv still names a narrow gap (좁은 틈): python ungap.py <rpg/world> <out>/field_spots.csv
# last, once: python sand.py <rpg/world> tools/world/shells   (colour, damp and shells of the coast), then mapcolor.py; python seam.py <rpg/world> says whether neighbouring blocks agree
set -e; D=$(dirname "$0"); python -B "$D/mend.py" "$1"; python -B "$D/fields.py" "$1"; python -B "$D/sense.py" "$1"; python -B "$D/fray.py" "$1" clump; python -B "$D/gather.py" "$1"; python -B "$D/fray.py" "$1"; python -B "$D/grade.py" "$1" "$2"
