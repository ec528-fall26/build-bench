#!/bin/bash
# One pass of the submitted agent (full-agent 0.6.0-rc.9) over the eleven local
# validator cases, in the competition's no-build configuration.
#
#   usage: scripts/final_demo_runs.sh <pass> [<out-root>]     (ARM64 Linux host)
#
# Each case runs in its own process with the organizers' failure log as input
# (what the hosted agent received) and the case's frozen dependencies, then the
# repaired source is built once by the organizers' local validator. Records go
# to <out-root>/pass-<pass>/<case>/record.json (default out-root ~/final-demo-runs).
# A case that already has a record is skipped, so an interrupted pass resumes.
# The model key comes from BB_MODEL_API_KEY in the environment and is never written.
set -u
pass=${1:?usage: final_demo_runs.sh <pass> [<out-root>]}
root=${2:-$HOME/final-demo-runs}
repo=$(cd "$(dirname "$0")/.." && pwd)
out="$root/pass-$pass"
cases=(
  rcran
  launchpad-plucky-amd64-arm64-libunwind-f18b55e03a91
  launchpad-plucky-amd64-arm64-rust-subversion-b3a4b8c35bb2
  launchpad-resolute-amd64-arm64-html-xml-utils-fe68b3f14b84
  launchpad-noble-amd64-arm64-ectrans-50e45e72102d
  launchpad-resolute-arm64-amd64-pybigwig-56ac842288ce
  launchpad-noble-amd64-arm64-libmceliece-5020df9683fc
  launchpad-jammy-arm64-amd64-libbpp-core-13069fd09280
  launchpad-noble-arm64-amd64-libbpp-qt-32eb71858f9f
  launchpad-noble-arm64-amd64-python-intbitset-0ede6db7f446
  launchpad-plucky-arm64-amd64-libevtx-1ee53325da7e
)

[ "$(uname -m)" = aarch64 ] || { echo "Run on the ARM64 Linux host." >&2; exit 2; }
[ -n "${BB_MODEL_API_KEY:-}" ] || { echo "BB_MODEL_API_KEY is not set." >&2; exit 2; }
grep -q '^flags: .*F' /proc/sys/fs/binfmt_misc/qemu-x86_64 2>/dev/null \
  || { echo "qemu-x86_64 is not registered with the F flag; register it first." >&2; exit 2; }
# The submitted configuration: no build requests inside the loop, and no
# compiler-backed syntax check (the hosted container has no compiler).
export BB_AGENT_USE_BUILD_FEEDBACK=0 BB_SYNTAX_GUARD_COMPILER=0
unset BB_AGENT_MODEL_ID BB_MODEL_BASE_URL

mkdir -p "$out"
cd "$repo" || exit 2
{
  echo "commit $(git rev-parse HEAD)"
  grep -m1 '  version' buildbench-starter-kit-0.1.0-rc.5/agents/full-agent/agent.yaml
  echo "started $(date -u +%FT%TZ) on $(hostname)"
} >> "$out/profile.txt"

for id in "${cases[@]}"; do
  if [ "$id" = rcran ]; then
    bundle=$HOME/buildbench-local-rcran-v1
    log=$HOME/organizer-logs/launchpad-mantic-amd64-arm64-r-cran-digest-7a42effc961f.log
    short=rcran
  else
    bundle=$HOME/bb-cases/$id; log=$HOME/organizer-logs/$id.log
    short=$(echo "$id" | cut -d- -f5- | sed 's/-[0-9a-f]*$//')
  fi
  if [ -f "$out/$short/record.json" ]; then
    echo "=== $(date -u +%H:%M:%S) pass-$pass $short: already recorded, skipped"
    continue
  fi
  [ -d "$out/$short" ] && mv "$out/$short" "$out/$short.interrupted-$(date -u +%s)"
  echo "=== $(date -u +%H:%M:%S) pass-$pass $short"
  python3 -m harness.run_case --bundle "$bundle" --agent full-agent --live \
    --run-id "$short" --runs-dir "$out" --log "$log"
done
echo "=== $(date -u +%H:%M:%S) done pass-$pass"
