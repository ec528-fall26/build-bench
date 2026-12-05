# Artifact: Build-Bench full agent 0.6.0-rc.9 (final demo)

> Starter draft. Items marked **TODO** still need to be checked on a fresh machine.

The artifact is the agent our team submitted to the Build-Bench Challenge:
`buildbench-starter-kit-0.1.0-rc.5/agents/full-agent/`, version **0.6.0-rc.9**
(commit `70aff4d`, identical to `67e508a`). It repairs Debian package builds
that fail on another CPU architecture, without running the target build.

## Claims

| # | Claim | Reproducible here? | Evidence |
| --- | --- | --- | --- |
| C1 | On the 11 local validator cases, rc.9 repaired **10 of 10** in each of **three** passes (30/30). html-xml-utils also passed every time but is not counted, because its unmodified source already builds. | Yes: E2 | `docs/evidence/final-demo/rc9-three-passes.{txt,json}` |
| C2 | The agent's unit tests pass. | Yes: E1 | test output |
| R1 | Official final evaluation: **122 of 200** cases (61%), 254/482 weighted points, **7th** overall. | No: organizer-run, hidden cases | `docs/evidence/buildbench-my-final-report.json` (evaluation `FE-20261114T141758Z-f20a9076`) |
| R2 | Development Validation (111 public cases): rc.5 **53**, rc.9 **60**. | No: organizer service | runs `DV-20261109T183008Z-c9781158`, `DV-20261113T210251Z-5fbd0b47` |

Baseline for comparison: in Demo 3, the earlier 0.3.2 agent repaired 4, 3 and 3 of
the same 11 cases. That agent is kept on this branch as
`buildbench-starter-kit-0.1.0-rc.5/agents/full-agent-v032/` (`--agent full-agent-v032`).
Its results and run guide are in `docs/design-document.md` (the Demo 3 design document).

## Setup

**Machine:** AWS EC2 `m7g.xlarge` (ARM64, 4 vCPU, 16 GiB), 80 GiB gp3, Ubuntu
Server 24.04 LTS (64-bit Arm), `us-east-1`. x86_64-target cases are built under QEMU.

**Model access:** an Amazon Bedrock short-term API key in `us-east-1` that can call
`openai.gpt-oss-120b-1:0`. The key is read from `BB_MODEL_API_KEY` and is never
written to disk.

```bash
# Tools
sudo apt-get update
sudo apt-get install -y git git-lfs python3 python3-pip docker.io dpkg-dev zstd curl
sudo systemctl enable --now docker && sudo usermod -aG docker "$USER"   # log out and back in
python3 -m pip install --user --break-system-packages zstandard==0.25.0

# Code (the materials archive is stored with Git LFS)
git clone --branch final-demo https://github.com/ec528-fall26/build-bench.git ~/build-bench-demo2
cd ~/build-bench-demo2 && git lfs install --local && git lfs pull
```

**Frozen validator bundles** (about 2.7 GB). Download, check and unpack them as in
§5.3 of `docs/design-document.md`, then build the case views:

```bash
python3 -m harness.case_views "$HOME/buildbench-local-development-v1" "$HOME/bb-cases"
```

**Organizers' failure logs**, which are the input the submitted agent received:

```bash
mkdir -p ~/organizer-logs /tmp/bb-logs
tar --zstd -xf materials/downloaded-materials.tar.zst -C /tmp/bb-logs --wildcards '*/logs/target-failure.log'
for d in /tmp/bb-logs/buildbench-development-cases-v0.1/cases/*/*/; do
  cp "$d/logs/target-failure.log" ~/organizer-logs/"$(basename "$d")".log
done
ls ~/organizer-logs | wc -l          # expect 200
```

**x86 emulation.** Use the pinned QEMU 10.2.3. Ubuntu's QEMU 8.2 crashes during these builds.
Repeat this after every reboot.

```bash
sudo systemctl mask systemd-binfmt
docker run --privileged --rm --platform linux/arm64 \
  tonistiigi/binfmt@sha256:400a4873b838d1b89194d982c45e5fb3cda4593fbfd7e08a02e76b03b21166f0 --install amd64
sed -n '1,3p' /proc/sys/fs/binfmt_misc/qemu-x86_64   # expect: enabled, /usr/bin/qemu-x86_64, flags: POCF
```

## Experiments

### E1: unit tests (seconds, any machine with Python 3.11+)

```bash
python3 -m unittest discover -s tests/full-agent -p 'test_*.py'   # submitted agent
python3 -m unittest discover -s tests/full-agent-v032             # Demo 3 baseline agent
python3 -m unittest discover -s harness/tests                     # local harness
```

Expected on the Linux host: `Ran 1006 tests ... OK (skipped=9)` (checked 5 December
on the EC2 host above), then `Ran 492 tests ... OK`, then `Ran 80 tests ... OK`. On
macOS, 4 tests in the first suite fail because they expect GCC's error wording and
macOS compiles with clang.

### E2: three passes over the 11 local cases (about 2 h 10 min per pass)

```bash
cd ~/build-bench-demo2
read -s BB_MODEL_API_KEY && export BB_MODEL_API_KEY
nohup bash -c 'for p in 1 2 3; do scripts/final_demo_runs.sh $p; done' > ~/final-demo.log 2>&1 &
python3 scripts/final_demo_summary.py          # any time; records under ~/final-demo-runs/
```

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
- **TODO:** follow this document word for word on a fresh instance.
