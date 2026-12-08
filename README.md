# EC528 Project — Build-Bench Challenge: Autonomous LLM Agents for Cross-Architecture Package Repair

**Team:** Joonseo Moon, Austin Li, Owen Zhang, Juliette Jacques, Anthony Capraru

**Mentor:** Minghua Ma (Microsoft)

**Project:** An LLM agent that repairs Debian source packages whose builds fail
when moving between CPU architectures.

## Final demo

The submitted agent, **full-agent 0.6.0-rc.9**, repaired **122 of 200 hidden cases (61%)**, earned **254 of 482 weighted points**, and placed **7th overall**. It reads the organizer’s failure log, applies a known repair when the log identifies the cause, and uses the model to investigate other failures. An external validator builds the resulting package. [Submitted agent](buildbench-starter-kit-0.1.0-rc.5/agents/full-agent/) · [Official final report](docs/evidence/buildbench-my-final-report.json)

| Final-demo check | Recorded result |
| --- | --- |
| Original local evaluation, Dec 5 | 10/10 repairs in each of three passes. Six repairs per pass came from controller recipes and four involved the model. |
| Fresh EC2 reproduction, Dec 7–8 | 10/10 repairs in each of three more passes. All 33 validator builds passed. The three runs of `html-xml-utils` are excluded from the repair count because its unchanged source also builds. |
| Fresh Linux test suites, Dec 7 | 1,574 passed, four skipped, zero failures or errors across the submitted agent, Demo 3 baseline and harness. |

The [final design document](docs/design-document.md) explains the design changes, compares individual case results with Demo 3, and identifies what each evaluation measured.

## Reproduce the final results

```bash
git clone --branch final-demo --single-branch https://github.com/ec528-fall26/build-bench.git
cd build-bench
```

For **unit tests (E1)**, configure the organizer-log evidence directory on Linux and run the three suites in separate Python processes. For **local repairs (E2)**, use an ARM64 Linux host with the frozen validators, organizer logs, pinned QEMU registration and model credentials. The artifact guide gives the verified setup and exact commands. [Setup](docs/artifact.md#setup) · [Experiments](docs/artifact.md#experiments)

To inspect completed runs directly, use the [original three-pass summary](docs/evidence/final-demo/rc9-three-passes.txt) and the [fresh-host summary](docs/evidence/final-demo/rc9-fresh-reproduction.txt). The earlier 0.3.2 agent and its settings are documented in the [Demo 3 archive](docs/design-document.md#demo-3-archive).

## Submission checklist

Deliverables are collected from a **branch named for the demo**, at **12:00 noon**
on the day of that demo. See the
[submission instructions](https://ec528.github.io/ec528/fall26/setup/).

| Deliverable | Branch | Must contain |
| --- | --- | --- |
| Demo 1 | `demo-1` | slides, code, `docs/design-proposal.md` |
| Demo 2 | `demo-2` | slides, code, `docs/design-document.md`, demo video |
| Demo 3 | `demo-3` | slides, code, updated `docs/design-document.md` |
| Final | `final-demo` | slides, code, artifact documentation, recorded video presentation |
