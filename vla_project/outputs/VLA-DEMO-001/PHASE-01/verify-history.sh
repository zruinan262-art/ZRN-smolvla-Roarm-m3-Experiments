#!/usr/bin/env bash
set -u
export LC_ALL=C
project="$HOME/roarm_ws/vla_project"
for dir in "$HOME/gazebo_learning/roarm_m3_sim" "$project/outputs/VLA-DEV-011" "$project/outputs/DAY-02" "$project/outputs/DAY-02/04-raw-cloud" "$project/outputs/DAY-03"; do
  printf '\n$ (cd %q && sha256sum -c SHA256SUMS)\n' "$dir"
  result=$(cd "$dir" && sha256sum -c SHA256SUMS 2>&1)
  rc=$?
  printf '%s\n' "$result" | awk '/: OK$/ {ok++; next} {print} END {print "OK=" ok+0}'
  printf 'Exit Code: %s\n' "$rc"
done
dir="$project/models/pi0_old_8f50aac"
printf '\n$ stat -c "%%s %%n" %q\n' "$dir/model.safetensors"
stat -c '%s %n' "$dir/model.safetensors"
printf 'Exit Code: %s\n' "$?"
printf '\n$ sha256sum -c (expected digest from weight-verification.json)\n'
python3 -B -c 'import json, pathlib, re, sys; d=pathlib.Path(sys.argv[1]); h=json.loads((d/"weight-verification.json").read_text())["sha256"]; assert re.fullmatch("[a-f0-9]{64}",h); print(h+"  "+str(d/"model.safetensors"))' "$dir" | tee >(sed 's/^/Expected: /' >&2) | sha256sum -c -
printf 'Exit Codes (metadata, tee, SHA256): %s\n' "${PIPESTATUS[*]}"
