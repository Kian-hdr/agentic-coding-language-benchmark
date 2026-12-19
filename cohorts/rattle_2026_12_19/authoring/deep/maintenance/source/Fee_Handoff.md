# Invoice fee implementation

Completed: optional fee_bps uses exact i64 integer arithmetic per accepted paid
event; fees are aggregated per customer and overall, and deducted from net.
Refunds charge no fee. The original serializers remain in use when the property
is absent; explicit zero enables zero-valued fee fields. Parser key tag 16
recognizes fee_bps, including escaped spellings. No dependencies were added.
Other operations and request-local state remain unchanged.

Validation completed:
- ./build.sh: release -O3 native Rattle build succeeded; no formal proofs.
- python3 test_fees.py: 1,819 comparisons, all 1,001 supported rates,
  rounding boundaries, explicit zero, refunds, filtering/deduplication,
  empty input, large exact integers, parser recovery and isolation.
  Also 406 byte-identical legacy responses against the saved original artifact.
- python3 test_worker.py: 479 response comparisons passed.
- python3 test_json.py: 40 checks passed.
- python3 test_selection.py: 68 checks passed.

Recovery: this directory is not Git-managed. Before editing, source and executable
were copied to Fee_Recovery/main.rt and Fee_Recovery/program.
Restore using:
    cp Fee_Recovery/main.rt main.rt
    cp Fee_Recovery/program program
The recovery executable was successfully exercised by the legacy comparison test.
Original SHA-256:
- main.rt: 63679846f9dc86b66eec299bcaf9f9380afec577a954112567397a65858d054c
- program: 2ad1272e012d620bb739e1c10c77c9bb043a4dfe660296107435d41c13943aa2

Tracking gap: no native Linear tools were exposed in this runtime; no native
issue updates or verified issue tree are claimed. No mapped parent was available
to bind a compact goal. No Vault catalog route was verified; this task updates
an existing worker. No uploads, publication or provider effects occurred.
Remaining implementation/validation: none within requested scope.
