# What is done to a built world, in this order (after beach.py and fires.py): bash finish.sh <rpg/world> <folder of the painted floors>
set -e; D=$(dirname "$0"); python -B "$D/mend.py" "$1"; python -B "$D/fields.py" "$1"; python -B "$D/sense.py" "$1"; python -B "$D/fray.py" "$1" clump; python -B "$D/gather.py" "$1"; python -B "$D/fray.py" "$1"; python -B "$D/grade.py" "$1" "$2"
