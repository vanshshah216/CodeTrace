#!/usr/bin/env bash
# Usage: eval/run.sh <"round1 round2 ..."> <folder for checkouts> <folder holding node_modules/typescript> <python> [python 3.14 with jedi]
# Runs at most 6 jobs at a time.
set -u
rounds=${1// /|}; repos=$2; modules=$3; py=$4; jedi=${5:-$4}; here=$(dirname "$0")
list=$(tr -d '\r' < "$here/projects.txt" | grep -E "^($rounds) ")
slot() { while (( $(jobs -rp | wc -l) >= 6 )); do wait -n; done; }
while read -r _ repo _; do
  name=${repo/\//_}; slot
  ( "$py" "$here/fetch.py" "$repo" "$repos" &&
    "$py" -m codetrace "$repos/$name/repo" --flows 3 --json "$repos/$name.json" > "$repos/$name.txt" 2>&1 ) &
done <<< "$list"; wait
check() {
  name=$1; kind=$2; ours="$repos/$name.json"; truth="$repos/$name.$kind.truth"
  case $kind in
    python) "$jedi" "$here/oracle_python.py" "$repos/$name/repo" "$ours" "$truth" ;;
    ts) node "$here/oracle_typescript.mjs" "$repos/$name/repo" "$ours" "$truth" "$modules" ;;
    java) java "$here/OracleJava.java" "$repos/$name/repo" "$truth" ;;
  esac
  "$py" "$here/compare.py" "$ours" "$truth" --show > "$repos/$name.$kind.report" 2>&1
}
while read -r _ repo kinds; do
  for kind in ${kinds//,/ }; do slot; check "${repo/\//_}" "$kind" & done
done <<< "$list"; wait
while read -r round repo kinds; do
  for kind in ${kinds//,/ }; do echo "[$round $kind] $(cat "$repos/${repo/\//_}.$kind.report")"; done
done <<< "$list"
