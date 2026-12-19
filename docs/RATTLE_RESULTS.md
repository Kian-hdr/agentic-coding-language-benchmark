# Rattle evaluation — December 19, 2026

The new Rattle lane extends the October 2026 nine-language study with seven authoring turns on the existing task protocol. The dates distinguish the historical and new observations. No language-wide causal comparison or independent replication is claimed.

Rattle: community `v0.1.0-arm64-macos` native ARM64 macOS port; Codex `codex-cli 0.165.0`; requested model `gpt-6.1-sol` (medium); Apple M5, 24 GiB RAM, macOS 27.2.1. The community ARM64 backend does not have complete end-to-end machine-model verification. Historical model and environment records remain in [Methods](METHODS.md).

## Authoring and correctness comparison

| Language | Cohort | Pilot checks | Final deep responses | Final files | Authoring min¹ | Uncached input kTok² | Cached input kTok² | Output kTok² | Usage receipts | Timeouts |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| python | Oct 26–27 | 316/316 | 221/221 | 4/4 | 9.54 | 197.7 | 1,390.1 | 24.9 | 7/7 | 0 |
| typescript | Oct 26–27 | 316/316 | 221/221 | 4/4 | 11.83 | 207.4 | 1,387.6 | 31.1 | 7/7 | 0 |
| go | Oct 26–27 | 316/316 | 221/221 | 4/4 | 13.52 | 211.4 | 2,136.8 | 37.0 | 7/7 | 0 |
| rust | Oct 26–27 | 316/316 | 221/221 | 4/4 | 14.43 | 156.1 | 1,356.4 | 23.7 | 6/7 | 1 |
| swift | Oct 26–27 | 316/316 | 221/221 | 4/4 | 14.23 | 194.2 | 2,544.8 | 36.3 | 7/7 | 0 |
| kotlin | Oct 26–27 | 316/316 | 221/221 | 4/4 | 15.07 | 200.0 | 1,284.5 | 23.6 | 6/7 | 1 |
| moonbit | Oct 26–27 | 316/316 | 221/221 | 4/4 | 20.30 | 216.3 | 2,477.1 | 30.0 | 6/7 | 1 |
| baml | Oct 26–27 | 316/316 | 221/221 | 4/4 | 16.47 | 314.3 | 3,322.6 | 40.1 | 7/7 | 0 |
| zero | Oct 26–27 | 316/316 | 219/221 | 2/4 | 32.73 | 291.6 | 6,903.3 | 55.0 | 6/7 | 1 |
| rattle | Dec 19 | 314/316 | 221/221 | 4/4 | 18.85 | 329.0 | 5,007.8 | 42.2 | 7/7 | 0 |

¹ Sums of individual authoring-turn elapsed seconds. Overlapping turns, model-service latency and host contention affect these observations. Setup and evaluation are separate. ² Decimal kTok = 1,000 tokens. Uncached input is total reported input minus cached input. Token totals are observed usage receipts; partial totals are labeled by the receipt count.

### Rattle authoring receipts

| Lane | Stage | Time cap (s) | Elapsed (s) | Turn completed | Uncached input kTok | Output kTok | Failed commands |
|---|---|---:|---:|---|---:|---:|---:|
| pilot1 | initial_pilot | 480 | 219.01 | yes | 51.3 | 7.7 | 3 |
| pilot1 | extension | 240 | 73.24 | yes | 38.5 | 1.9 | 1 |
| pilot2 | initial_pilot | 480 | 204.71 | yes | 51.2 | 8.1 | 2 |
| pilot2 | extension | 240 | 57.14 | yes | 38.1 | 1.6 | 0 |
| deep | initial_deep | 720 | 239.13 | yes | 60.2 | 10.2 | 1 |
| deep | optimized | 360 | 211.60 | yes | 60.1 | 7.9 | 2 |
| deep | maintenance | 240 | 126.11 | yes | 29.7 | 4.7 | 0 |

### Rattle standard worker stages

| Stage | Build seconds | Executable bytes | Validation files | Performance records | Large invoice CPU s | Large log CPU s | Large telemetry CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|
| initial_deep | 17.86 | 707280 | 2/2 | 33/33 | 2.489 (n=5) | 3.735 (n=5) | 4.263 (n=5) |
| optimized | 13.74 | 707280 | 2/2 | 33/33 | 1.656 (n=5) | 2.185 (n=5) | 1.410 (n=5) |
| maintenance | 16.88 | 723696 | 4/4 | 33/33 | 1.694 (n=5) | 2.117 (n=5) | 1.455 (n=5) |

Additional probes: 64/64 new pilot holdout checks; 16/16 original larger/prepared workload cases; 4/4 lexical sorting checks; 12/12 new deep holdout responses. The publicly released v1 fixtures were available before this cohort, and these new holdouts were generated before candidate-result review and evaluated outside authoring workspaces.

## Final long-workload measurements

Eligible medians use the original correctness prerequisite and supported process resource accounting. The Rattle row comes from the new cohort. All nine older language records are unchanged. CPU/RSS include process startup and shutdown; these are fixed-workload program measurements.

| Language | Workload | Correct runs | Resource samples | Median CPU (s) | Median peak RSS (MiB) |
|---|---|---:|---:|---:|---:|
| python | invoice | 2/2 | 2 | 1.064 | 15.0 |
| python | access_log | 2/2 | 2 | 1.366 | 15.1 |
| python | telemetry | 2/2 | 2 | 2.383 | 14.6 |
| typescript | invoice | 2/2 | 2 | 0.544 | 83.0 |
| typescript | access_log | 2/2 | 2 | 0.507 | 83.4 |
| typescript | telemetry | 2/2 | 2 | 0.327 | 65.3 |
| go | invoice | 2/2 | 2 | 1.051 | 11.8 |
| go | access_log | 2/2 | 2 | 1.045 | 11.6 |
| go | telemetry | 2/2 | 2 | 0.622 | 5.8 |
| rust | invoice | 2/2 | 2 | 0.689 | 2.6 |
| rust | access_log | 2/2 | 2 | 0.561 | 2.4 |
| rust | telemetry | 2/2 | 2 | 0.387 | 2.2 |
| swift | invoice | 2/2 | 2 | 1.711 | 9.6 |
| swift | access_log | 2/2 | 2 | 1.633 | 9.6 |
| swift | telemetry | 2/2 | 2 | 0.548 | 9.1 |
| kotlin | invoice | 2/2 | 2 | 2.027 | 300.0 |
| kotlin | access_log | 2/2 | 2 | 1.727 | 304.8 |
| kotlin | telemetry | 2/2 | 1 | 1.022 | 184.3 |
| moonbit | invoice | 2/2 | 2 | 1.202 | 4.2 |
| moonbit | access_log | 2/2 | 2 | 1.781 | 4.4 |
| moonbit | telemetry | 2/2 | 2 | 0.648 | 3.6 |
| baml | invoice | 2/2 | 1 | 5.313 | 88.5 |
| baml | access_log | 2/2 | 2 | 6.363 | 97.9 |
| baml | telemetry | 2/2 | 2 | 2.088 | 86.4 |
| zero | invoice | 0/2 | 0 | — | — |
| zero | access_log | 0/2 | 0 | — | — |
| zero | telemetry | 0/2 | 0 | — | — |
| rattle | invoice | 2/2 | 2 | 13.256 | 3.4 |
| rattle | access_log | 2/2 | 2 | 16.370 | 3.3 |
| rattle | telemetry | 2/2 | 2 | 10.050 | 3.0 |

```mermaid
xychart-beta horizontal
    title "Final invoice CPU: historical and Rattle cohorts"
    x-axis ["python", "typescript", "go", "rust", "swift", "kotlin", "moonbit", "baml", "rattle"]
    y-axis "CPU seconds" 0 --> 14
    bar [1.064, 0.544, 1.051, 0.689, 1.711, 2.027, 1.202, 5.313, 13.256]
```

## Interpretation

Rattle's observed pilot correctness was 314/316 and final deep validation matched 221/221 responses. Failed pilot observations: 2. For trial 1, the invalid expression `1//2` received a division-by-zero result in both stages; the expected result was a syntax error.

The new Rattle worker used invoice 19.2×, access log 29.2×, telemetry 26.0× the median CPU seconds of the corresponding historical Rust worker. These observations include different authored algorithms, JSON implementations, compiler versions and dates. Rattle's parser was written inside the timed lane; the historical Rust lane used its staged JSON library.

The general-purpose code was built in the research preview’s unproved release mode. The assurance results below evaluate the separately specified authorization policy and proof maintenance.

## Rattle-specific assurance supplement

The prior authorization prototype checks tool scope, required approvals, allowed operations and integer budget reservation. We repeated the full formal proof and executable scenario harness, ran the deliberate approval-bypass change, checked the standalone model without cache, and tested the common policy implementation using a separate Rust-native compatibility suite. The change requires approval for reading as well as sending or spending. The Rattle contract and standalone AnTT spec were updated as a fixed requirement and the new generated proof obligation was discharged.

| Check | Baseline | Maintenance |
|---|---:|---:|
| Cold program proof/check and native run (s) | 2.042 | 2.305 |
| Warm program proof/check and native run (s, median of 2) | 1.819 | 1.550 |
| Deliberate approval bypass rejected | yes | yes |
| Standalone AnTT model | pass | pass |
| Rust-native compatibility tests | pass | pass |

The separate cold logic setup took 9.039 s; warm logic setup took 0.150 s. The program cold measurement uses a fresh program-specific proof cache with the previously prepared toolchain logic. These are native Mac MIR/function-contract checks and observed ARM64 execution. They do not certify the ARM64 backend against a machine model.

## Evidence and reproduction

- [Dated Rattle cohort](../cohorts/rattle_2026_12_19/) contains the exact task prompts, source snapshots, sanitized authoring receipts, correctness/runtime records, and assurance evidence.
- `python3 scripts/rattle_cohort.py verify` checks the new cohort offline. Original evidence verification remains `python3 scripts/verify.py --full`.
- [Mac Rattle replay instructions](RATTLE_REPRODUCTION.md) provide native compiler setup and candidate replay without model calls.
- The research preview, incomplete libraries, model/date differences and lack of independent replication limit the generality of these observations.
