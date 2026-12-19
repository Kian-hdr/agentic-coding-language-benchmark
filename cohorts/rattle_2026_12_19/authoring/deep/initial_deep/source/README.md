# Rattle bulk worker

Build once with `./build.sh`, then run:

```sh
./worker.sh INPUT_JSONL OUTPUT_JSONL
```

Both scripts resolve the preinstalled compiler and artifact independently of the
caller's working directory. The worker launches one native Rattle process and
performs all input/output, JSON parsing, aggregation, and serialization there.
No runtime dependencies or child processes are used.

Implemented operations: invoice, access_log, and telemetry. Arithmetic uses i64;
telemetry uses a rolling sum. Groups and duration lists are sorted for ordered
output and exact nearest-rank p95. Requests use fresh state. The iterative JSON
parser validates the entire line, including ignored properties, before dispatch.

Input is buffered and processed one line at a time. There is no configured line,
record, or nesting limit; capacity is limited by available memory. Storage is
proportional to the current line and its parsed values/aggregates. JSON strings
must contain valid UTF-8 and Unicode scalar values; unpaired surrogate escapes
are rejected. File/open/read/write errors terminate with a diagnostic and a
nonzero exit status. Use distinct input and output files.

Validation: `python3 test_worker.py` and `python3 test_json.py` run test-only
reference comparisons and protocol/JSON checks. Python is not used by either
build.sh or worker.sh. Tests cover 519 response checks, a 111,717-byte line,
3,000 nested arrays, large integers, decimal/exponent integer representations,
malformed JSON/UTF-8 recovery, request independence, blank lines, CRLF/LF,
a final unterminated line, and execution from a different working directory.

The release artifact is an optimized native arm64 Mach-O compiled with Rattle
`-O3`. This toolchain invocation skips formal proofs; tests are not proof
certification.
