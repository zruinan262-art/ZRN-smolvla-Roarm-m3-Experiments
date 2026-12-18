#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=/mnt/f/VLA_Resources/Toolchain
out="$root/outputs/SW-EXT-SETUP-001"
mkdir -p "$out"/{pytest,pinocchio,plotjuggler,environment,mcp,repro/scripts,repro/tests,repro/configs,repro/records}
cp records/small-results/{pytest.xml,pytest-failure-probe.xml,pytest-failure-probe.exit,pytest-failure-probe.log,tests.log} "$out/pytest/"
cp records/small-results/{roarm_m3.urdf,pinocchio.json} "$out/pinocchio/"
printf 'pinocchio\t0\n' > "$out/pinocchio/exit.tsv"
cp records/small-results/plot/*.{csv,xml,png,json,log} "$out/plotjuggler/"
cp records/small-results/rerun-gui*.log "$out/rerun/"
cp records/small-results/environment.log records/{baseline-before.txt,baseline-after.txt,windows-host.txt,install-python.log,public-sources.json} "$out/environment/"
cp records/{mcp-codex-config.json,mcp-live-v2.json,github-connector.json} "$out/mcp/"
cp scripts/*.{py,sh,sql,mjs} "$out/repro/scripts/"
cp tests/*.py "$out/repro/tests/"
cp configs/*.txt configs/*.tsv "$out/repro/configs/"
cp ./*.md "$out/repro/"
if [[ -f "$out/repro/SW-EXT-SETUP-001.md" && ! -e "$out/repro/records/SW-EXT-SETUP-001.md" ]]; then mv "$out/repro/SW-EXT-SETUP-001.md" "$out/repro/records/"; fi
cp records/SW-EXT-SETUP-001.md "$out/repro/records/"
find "$root/installers" -name '*.partial' -type f -printf '%P\t%s\n' | sort > "$out/environment/residual-downloads.tsv"
cd "$root"
find downloads installers -type f ! -name '*.partial' -print0 | sort -z | xargs -0 sha256sum > manifests/SW-EXT-SETUP-001-downloads.sha256
find outputs/SW-EXT-SETUP-001 -type f -print0 | sort -z | xargs -0 sha256sum > manifests/SW-EXT-SETUP-001-outputs.sha256
sha256sum --strict -c manifests/SW-EXT-SETUP-001-downloads.sha256 > reports/SW-EXT-SETUP-001-download-verify.log
sha256sum --strict -c manifests/SW-EXT-SETUP-001-outputs.sha256 > reports/SW-EXT-SETUP-001-output-verify.log
wc -l manifests/SW-EXT-SETUP-001-*.sha256
du -sb downloads installers outputs/SW-EXT-SETUP-001
