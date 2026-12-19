# Rattle bulk worker

Build once with `./build.sh`, then run:

```sh
./worker.sh INPUT_JSONL OUTPUT_JSONL
```

Both scripts resolve the preinstalled compiler and artifact independently of the
caller's working directory. The worker launches one native Rattle process and
performs all input/output, JSON parsing, aggregation, and serialization there.
No runtime dependencies or child processes are used.

Implemented operations: invoice, access_log, and telemetry.
Invoice requests may include integer `fee_bps` (0..1000). Each accepted paid
event adds `(amount_cents * fee_bps + 5000) / 10000` using integer floor
division to customer and overall `fee_cents`; refunds add no fee.
Net amounts subtract refunds and fees. An absent `fee_bps` preserves the
original schema exactly; explicit zero includes zero-valued fee fields. Arithmetic uses i64;
telemetry uses a rolling sum. Group names are sorted for ordered output. Durations use in-place
order-statistic selection for exact nearest-rank p95; maximum duration is tracked
during aggregation, avoiding a full duration sort. Requests use fresh state. The iterative JSON
parser validates the entire line, including ignored properties, before dispatch.
Unescaped strings borrow the current input line; known object keys use compact
integer tags. Numeric tokens are converted to exact integers once during parsing.
Invoice IDs and group names borrow parsed strings rather than allocating copies.

Input is buffered and processed one line at a time. There is no configured line,
record, or nesting limit; capacity is limited by available memory. Storage is
proportional to the current line and its parsed values/aggregates. JSON strings
must contain valid UTF-8 and Unicode scalar values; unpaired surrogate escapes
are rejected. File/open/read/write errors terminate with a diagnostic and a
nonzero exit status. Use distinct input and output files.

Validation: `python3 test_fees.py`, `python3 test_worker.py`, `python3 test_json.py`, and
`python3 test_selection.py` run test-only
reference comparisons and protocol/JSON checks. Python is not used by either
build.sh or worker.sh. Tests cover 587 response checks, a 111,717-byte line,
3,000 nested arrays, large integers, decimal/exponent integer representations,
malformed JSON/UTF-8 recovery, request independence, blank lines, CRLF/LF,
a final unterminated line, execution from a different working directory, and
p95 on ascending, descending, random, and repeated duration values.

The release artifact is an optimized native arm64 Mach-O compiled with Rattle
`-O3`. This toolchain invocation skips formal proofs; tests are not proof
certification.

Optimization validation (local synthetic workloads, not evaluator results):
a mixed 128-request workload with 768,000 telemetry samples, 25,600 invoice
events, and 25,600 access events produced byte-identical output against the
original artifact. One measured run reduced CPU from approximately 1.81 seconds
to 0.70 seconds. A second run measured peak RSS decreasing from 4,767,744 to 4,161,536 bytes
(about 13%), with CPU decreasing from 1.87 to 0.75 seconds. These measurements
are workload-specific. No NumPy, external
native computation library, additional dependency, or other-language business
computation is used. Python scripts are test harnesses only.

Local recovery copies are `main_before.rt` and `program_before`; restoring both
with `cp main_before.rt main.rt` and `cp program_before program` restores the
pre-optimization source and artifact. `worker.sh` is unchanged.

Fee regression coverage: all 1,001 supported rates, per-event rounding,
large exact integers, refunds, rejected/ignored/duplicate events, empty input,
escaped keys, recovery and request isolation. The fee harness also compares
legacy output bytes against the pre-fee artifact in `Fee_Recovery/program`.
See `Fee_Handoff.md` for recovery and validation details.
