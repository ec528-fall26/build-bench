# Artifact: Build-Bench full agent 0.6.0-rc.9 (final demo)

> Setup, E1 and E2 verified on a fresh EC2 instance on 7–8 December 2026.
> All 30 countable repairs reproduced successfully across three passes.

The artifact is the agent our team submitted to the Build-Bench Challenge:
`buildbench-starter-kit-0.1.0-rc.5/agents/full-agent/`, version **0.6.0-rc.9**
(commit `70aff4d`, identical to `67e508a`). It repairs Debian package builds
that fail on another CPU architecture, without running the target build.

## Claims

| # | Claim | Reproducible here? | Evidence |
| --- | --- | --- | --- |
| C1 | On the 11 local validator cases, rc.9 repaired **10 of 10** in each of **three** passes (30/30). html-xml-utils also passed every time but is not counted, because its unmodified source already builds. | Yes: E2 | `docs/evidence/final-demo/rc9-three-passes.{txt,json}` (5 Dec); `docs/evidence/final-demo/rc9-fresh-reproduction.{txt,json}` (fresh instance, 7–8 Dec) |
| C2 | The agent's unit tests pass. | Yes: E1 | test output |
| R1 | Official final evaluation: **122 of 200** cases (61%), 254/482 weighted points, **7th** overall. | No: organizer-run, hidden cases | `docs/evidence/buildbench-my-final-report.json` (evaluation `FE-20261114T141758Z-f20a9076`) |
| R2 | Development Validation (111 public cases): rc.5 **53**, rc.9 **60**. | No: organizer service | runs `DV-20261109T183008Z-c9781158`, `DV-20261113T210251Z-5fbd0b47` |

Baseline for comparison: in Demo 3, the earlier 0.3.2 agent repaired 4, 3 and 3 of
the same 11 cases. That agent is kept on this branch as
`buildbench-starter-kit-0.1.0-rc.5/agents/full-agent-v032/` (`--agent full-agent-v032`).
Its results and run guide are in the [Demo 3 archive](design-document.md#demo-3-archive) section of `docs/design-document.md`.

## Setup

**Machine:** AWS EC2 `m7g.xlarge` (ARM64, 4 vCPU, 16 GiB), 80 GiB gp3, Ubuntu
Server 24.04 LTS (64-bit Arm), `us-east-1`. x86_64-target cases are built under QEMU.

**Verified environment:** Ubuntu 24.04.5 LTS (ARM64), Python 3.12.3,
Docker 29.1.3, zstandard 0.25.0, and the pinned QEMU configuration below.
The fresh-instance experiments used repository commit
`ed6bc5a1bc61eb530b60541d8fc34761e32181d2`.
Subsequent artifact documentation changes do not alter the submitted agent.

**Model access:** an Amazon Bedrock short-term API key in `us-east-1` that can call
`openai.gpt-oss-120b-1:0`. The key is read from `BB_MODEL_API_KEY` and is never
written to disk.

```bash
# Tools
sudo apt-get update
sudo apt-get install -y git git-lfs python3 python3-pip docker.io dpkg-dev zstd curl
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
```

Activate the updated Docker group membership by logging out and
reconnecting to the EC2 instance, or by running:

```bash
newgrp docker
```

Run the remaining setup commands in the updated shell.
Verify Docker access before continuing:

```bash
docker ps
```

Expected: a container table without permission errors.
An empty container list is normal. Do not continue if Docker
reports permission denied for `/var/run/docker.sock`.

Install the pinned Python dependency:

```bash
python3 -m pip install --user --break-system-packages zstandard==0.25.0

# Code (the materials archive is stored with Git LFS)
git clone --branch final-demo https://github.com/ec528-fall26/build-bench.git ~/build-bench-final-demo
cd ~/build-bench-final-demo && git lfs install --local && git lfs pull
```

**Frozen validator bundles** (about 2.7 GB).

Download the official validator bundles directly from the
[Build-Bench website](https://matrix.cstcloud.cn/build-bench/data-downloads.html).
All commands below run on the EC2 instance, not your local computer.

```bash
mkdir -p "$HOME/Downloads"
cd "$HOME/Downloads"
base=https://matrix.cstcloud.cn/build-bench/releases/local-validation
curl -fL --retry 5 -C - -O "$base/rcran-v1/buildbench-local-rcran-v1.tar.gz" &&
curl -fL --retry 5 -C - -O "$base/development-v1/buildbench-local-development-v1.tar.gz" &&
sha256sum --strict -c <<'HASHES'
894e6a5d57acce17b8743d562a4e027c28dd81e549b08b94c3d29d360cac4538  buildbench-local-rcran-v1.tar.gz
542145b03b79cdf6deb4fdf960acaa1e21a9d24fbf52a19b1cf3be6707981d94  buildbench-local-development-v1.tar.gz
HASHES
```

Expected: both archives report `OK`, without warnings.
Stop if either checksum fails or the checksum input is malformed.
Rerun the curl commands to resume interrupted downloads.

Extract both validator bundles:

```bash
tar -xzf "$HOME/Downloads/buildbench-local-rcran-v1.tar.gz" -C "$HOME" &&
tar -xzf "$HOME/Downloads/buildbench-local-development-v1.tar.gz" -C "$HOME"
```

Verify the rcran bundle and load its validator image:

```bash
cd "$HOME/buildbench-local-rcran-v1" &&
sha256sum --quiet -c SHA256SUMS &&
docker load -i runtime-image.tar.gz && bash run.sh --check
```

Verify the development bundle and load its validator image:

```bash
cd "$HOME/buildbench-local-development-v1" &&
sha256sum --quiet -c SHA256SUMS &&
docker load -i runtime-image.tar && bash run.sh --list
```

Expected: internal checksum checks pass, Docker images load,
the rcran check passes, and ten development case IDs are listed.
Do not continue after a failure.

Return to the final-demo repository and generate the case views:

```bash
cd "$HOME/build-bench-final-demo"
python3 -m harness.case_views "$HOME/buildbench-local-development-v1" "$HOME/bb-cases"
```

Verify the frozen development case manifests:

```bash
python3 - <<'PYMANIFEST'
import hashlib, json
from pathlib import Path
cases = json.load(open('docs/evidence/demo2/development-cases.json'))['cases']
assert len(cases) == 10
for case in cases:
    p = Path.home() / 'buildbench-local-development-v1/cases' / case['case_id'] / 'manifest.json'
    assert hashlib.sha256(p.read_bytes()).hexdigest() == case['manifest_sha256'], case['case_id']
print('10/10 frozen development manifests match')
PYMANIFEST
```

The generated views reference the original validator bundles
without modifying their case sources or dependencies.

**Organizers' failure logs**, which are the input the submitted agent received:

```bash
mkdir -p ~/organizer-logs /tmp/bb-logs
tar --zstd -xf materials/downloaded-materials.tar.zst -C /tmp/bb-logs --wildcards '*/logs/target-failure.log'
for d in /tmp/bb-logs/buildbench-development-cases-v0.1/cases/*/*/; do
  cp "$d/logs/target-failure.log" ~/organizer-logs/"$(basename "$d")".log
done
ls ~/organizer-logs | wc -l          # expect 200
```

Configure the evidence directory used by the organizer-log unit test.
The test expects the logs under `$BB_EVIDENCE_DIR/_organizer-logs`.
Create a symbolic link to the extracted logs:

```bash
mkdir -p "$HOME/bb-evidence"
ln -sfn "$HOME/organizer-logs" "$HOME/bb-evidence/_organizer-logs"
export BB_EVIDENCE_DIR="$HOME/bb-evidence"
ls "$BB_EVIDENCE_DIR/_organizer-logs/" | wc -l
```

Expected: 200 logs. Export `BB_EVIDENCE_DIR` again after reconnecting
to the EC2 instance, before running E1. The symbolic link persists
across SSH sessions.

**x86 emulation.** Use the pinned QEMU 10.2.3. Ubuntu's QEMU 8.2 crashes during these builds.
Repeat this after every reboot.

```bash
sudo systemctl mask systemd-binfmt
docker run --privileged --rm --platform linux/arm64 \
  tonistiigi/binfmt@sha256:400a4873b838d1b89194d982c45e5fb3cda4593fbfd7e08a02e76b03b21166f0 --install amd64
sed -n '1,3p' /proc/sys/fs/binfmt_misc/qemu-x86_64   # expect: enabled, /usr/bin/qemu-x86_64, flags: POCF
```

## Experiments

### E1: unit tests (seconds, Linux with Python 3.11+)

```bash
cd "$HOME/build-bench-final-demo"
export BB_EVIDENCE_DIR="$HOME/bb-evidence"
python3 -m unittest discover -s tests/full-agent -p 'test_*.py'   # submitted agent
python3 -m unittest discover -s tests/full-agent-v032             # Demo 3 baseline agent
python3 -m unittest discover -s harness/tests                     # local harness
```

Verified on a fresh EC2 m7g.xlarge instance on 7 December 2026,
running Ubuntu 24.04.5 LTS (ARM64) and Python 3.12.3:

| Test suite | Tests discovered | Passed | Skipped | Failures/errors |
| --- | ---: | ---: | ---: | ---: |
| Submitted agent (rc.9) | 1006 | 1002 | 4 | 0 |
| Demo 3 baseline | 492 | 492 | 0 | 0 |
| Local harness | 80 | 80 | 0 | 0 |
| Total | 1578 | 1574 | 4 | 0 |

Expected output: `Ran 1006 tests ... OK (skipped=4)`, then
`Ran 492 tests ... OK`, then `Ran 80 tests ... OK`.

The original Linux run on 5 December reported 1006 tests with nine
skips. The fresh-instance run initially reported five skips.
Configuring `BB_EVIDENCE_DIR` enabled the organizer-log test,
which passed, leaving four skipped tests. The remaining four
recorded-run tests require an external evidence directory referenced
by a developer-specific absolute path in `test_edit_gates.py`.
No agent or test code was modified to obtain these results.

On macOS, 4 tests in the first suite were previously observed to fail
because they expect GCC's error wording and macOS compiles with clang.

### E2: three passes over the 11 local cases (about 2 h 10 min per pass)

```bash
cd ~/build-bench-final-demo
read -s BB_MODEL_API_KEY && export BB_MODEL_API_KEY
nohup bash -c 'for p in 1 2 3; do scripts/final_demo_runs.sh $p; done' > ~/final-demo.log 2>&1 &
python3 scripts/final_demo_summary.py          # any time; records under ~/final-demo-runs/
```

**Monitoring progress.** The experiment runs in the background
and continues after disconnecting from SSH, provided the EC2 instance
remains running. Reconnect at any time to check progress:

```bash
cd "$HOME/build-bench-final-demo"

# Summarize completed cases and repair outcomes
python3 scripts/final_demo_summary.py

# Show the latest output and most recently started case
tail -n 30 "$HOME/final-demo.log"

# Stream the experiment log in real time
tail -f "$HOME/final-demo.log"
```

Press Ctrl+C to exit the live log viewer without stopping the
background experiment. The summary reports completed cases only;
a partial pass is not a final result.

The experiment is complete when the log reports `done pass-3`.
Check the final summary to confirm that all cases were recorded.
Do not stop or terminate the EC2 instance while experiments are running.

`final_demo_runs.sh` runs the submitted configuration: no builds inside the repair
loop, the organizers' failure log as input, and one validator build of the repaired
source per case. Expected summary, as in `docs/evidence/final-demo/rc9-three-passes.txt`:

```
pass-N: 10/10 repaired (excluding html-xml-utils*): 6 by a recipe the controller applied
before any model turn, 4 by the model, ...
```

| Cases | Made by | Expected in every pass |
| --- | --- | --- |
| libunwind, ectrans, libmceliece, libbpp-core, libbpp-qt, python-intbitset | controller-applied recipe, 0 model turns | repaired; same edit every time |
| pybigwig, libevtx | the model, which invokes a recipe | repaired; same edit every time |
| rcran, rust-subversion | the model's own edit | repaired; the edits differ slightly between passes |

Tolerance: rcran and rust-subversion depend on the model, so a rerun may differ on
those two cases. The other eight are deterministic.

### Fresh-instance reproduction (7–8 December 2026)

E2 was repeated on a newly provisioned EC2 m7g.xlarge instance,
following the setup instructions above. All three passes completed
successfully in approximately 6 hours 44 minutes.

All 33 validator runs passed, including the three html-xml-utils
runs excluded from the repair count. The submitted agent reproduced
30/30 countable repairs, with six controller-applied repairs and
four model-assisted repairs in every pass.

| Metric | Original rc.9 | Fresh reproduction |
| --- | ---: | ---: |
| Countable repairs | 30/30 | 30/30 |
| Controller repairs per pass | 6 | 6 |
| Model-assisted repairs per pass | 4 | 4 |
| Mean of per-pass median case runtimes (s) | 415.00 | 424.85 |
| Mean edit attempts per case | 1.033 | 1.000 |
| Mean model turns per pass | 29.00 | 24.33 |

Runtime includes the external validation build. All performance
metrics exclude html-xml-utils. Runtime is calculated as the mean
of the three per-pass medians; edit attempts are averaged across
countable cases, and model turns are summed per pass and then averaged.

The reproduced runtime metric differed by approximately 2.37%
from the original result. Model turns and edit attempts varied,
but the repair outcomes and controller/model repair counts matched
in every pass.

The execution log confirms zero builds inside the repair loop
across all 33 runs. Only the external validator performs the build.

**Reproduction evidence:**

- `docs/evidence/final-demo/rc9-fresh-reproduction.json`:
  structured per-case results for all three passes.
- `docs/evidence/final-demo/rc9-fresh-reproduction.txt`:
  human-readable repair summary.
- `docs/evidence/final-demo/final-demo.log`:
  complete experimental execution log.
- `docs/evidence/final-demo/environment.txt`:
  tested software versions, repository commit and environment.

The original December 5 experimental records are retained separately
in `rc9-three-passes.json` and `rc9-three-passes.txt`.

The fresh-instance evidence verifies repair outcomes, repair
mechanisms, runtime, edit attempts and model turns. Byte-for-byte
patch identity was not independently checked in this reproduction.

## Limitations

- **C1 uses known cases.** The recipes were written from these 11 cases, so C1
  shows the agent reliably fixes failures it was built for. It does not measure
  performance on new packages; R1 and R2 cover that.
- **R1 cannot be rerun.** The final evaluation used hidden cases, including
  riscv64 targets, and the organizers' model (`gpt-6.1-sol`), not the
  gpt-oss-120b we developed with. 17 of its 200 cases ended in `agent_error`
  because the organizers' model-session audit was incomplete, not because of a
  wrong repair.
- **R2 is from the organizers' service.** It is in-sample for rc.9, whose recipes
  were written from rc.5's failures on these 111 cases.
- **The comparison with Demo 3 is not exact.** Demo 3 built a fresh failure log
  for each case; E2 uses the organizers' logs. The baseline numbers are Demo 3's
  recorded runs; to rerun them, follow §5 of `docs/design-document.md`.
- **E1 recorded-run evidence.** Four tests are skipped on a fresh instance
  because they depend on an external evidence export referenced through a
  developer-specific absolute path. All other discovered tests pass when
  the organizer-log evidence directory is configured as described above.
- **Fresh-instance verification.** Setup, frozen validator checks,
  all ten development manifest checks, extraction of all 200 organizer
  logs, QEMU registration, and E1 were verified on a fresh Ubuntu 24.04
  ARM64 instance.
- **E2 fresh-instance verification.** All three passes reproduced
  the original 10/10 countable repair result, with zero builds inside
  the repair loop. Runtime and model interaction counts may vary
  between runs. These results establish repeatability on the known
  local cases, not generalization to unseen packages.
