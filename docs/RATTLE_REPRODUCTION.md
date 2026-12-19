# Rattle reproduction on Apple Silicon

The dated December 2026 cohort uses the unofficial native macOS port of Anthropic's Rattle compiler. The earlier nine-language study remains independently reproducible through [the original adapters](REPRODUCTION.md).

Requirements are Apple Silicon macOS, a qualified native port checkout, Python 3.12 or newer, Git and the usual shell tools. The compiler was pinned to [xymoxy/rattle v0.1.0-arm64-macos](https://github.com/xymoxy/rattle/releases/tag/v0.1.0-arm64-macos), commit `6256fe28c2f308285c2bfe4492859ff621335b7e`. The [official upstream initial revision](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) is separate from the community Mac port.

Install the pinned executable and its shared library in the port's `build/` directory using the publisher's [release instructions](https://github.com/xymoxy/rattle/releases/tag/v0.1.0-arm64-macos). The exact archive and binary SHA-256 values are recorded in the cohort's environment manifest. Check these values and the native toolchain before use. The benchmark repository does not redistribute the experimental compiler or its third-party code.

```sh
export RATTLE_PORT_ROOT=/absolute/path/to/pinned/rattle-port
python3 scripts/rattle_cohort.py verify
python3 scripts/reproduce_rattle.py build --phase pilot --trial 1 --stage initial
python3 scripts/reproduce_rattle.py validate --phase pilot --trial 1 --stage extension
python3 scripts/reproduce_rattle.py validate --phase deep --stage maintenance
python3 scripts/reproduce_rattle.py perf --phase deep --stage maintenance
python3 scripts/reproduce_rattle.py perf --phase deep --stage maintenance --long
```

These are new native replays. They compile archived candidate source to Mach-O, use the unchanged frozen fixtures and oracle and write outputs under `.work/rattle`. A fresh replay is not counted as a new model-authoring sample. The general-purpose tasks use the Rattle compiler in unproved release mode with the Mac backend. Proof checking in the separate authorization experiment establishes MIR and function-contract results; the ARM64 Darwin backend lacks an end-to-end formal machine model.

The seven authoring prompts, language packet, recorded time limits and source snapshots are available under [the cohort](../cohorts/rattle_2026_12_19/). No model call occurs during ordinary verification or replay. Model re-authoring requires an explicit separate experiment with the same task specs and independent workspaces. Record timeouts, failures, partial usage receipts and actual model/toolchain conditions. Historical source and data remain intact.

To replay the separate authorization proof, copy either `assurance/baseline` or `assurance/maintenance` from the cohort to a scratch workspace. Link its `port` directory to the pinned Rattle checkout. For the standalone model check, link `upstream` to the official pinned source checkout built with AnTT's pinned Rust nightly, and create `model/src/Lib.antt` as a relative symlink to `../../specs/Lib.antt`. The snapshot stores source files and the expected path structure. It omits installed toolchains and symlinks.

```sh
python3 scripts/prove-macos.py
python3 scripts/prove-macos.py --mutation # expected exit 1, contract counterexample
./scripts/check-model.sh
```

The theorem/verification receipts in the cohort document what actually ran. Rechecking the proofs with the specified port gives a new observation. The port release is experimental, so keep it isolated from unrelated files and network access during replay.

See the [Rattle results](RATTLE_RESULTS.md) for the new evidence, performance comparisons and known limitations.
