cd "$(dirname "$0")"; mkdir -p c2out/raw
job() { c=$1; d=$2; node h2run.js "?ch=$c&dir=$d&fr=12&rows=idle,atk,skill" c2out/raw/${c}_a_$d.png > /dev/null && node h2run.js "?ch=$c&dir=$d&fr=16&rows=walk" c2out/raw/${c}_w_$d.png > c2out/raw/${c}_drift_$d.txt && node h2run.js "?ch=$c&dir=$d&fr=8&rows=hit,death" c2out/raw/${c}_h_$d.png > /dev/null || echo "fail $c $d"; echo "done $c $d"; }
export -f job
for c in ${CHARS:-archer_m archer_f mage_m mage_f}; do for d in 0 1 2 3 4 5 6 7; do echo "$c $d"; done; done | xargs -P 6 -n 2 bash -c 'job "$0" "$1"'
echo ALLDONE
