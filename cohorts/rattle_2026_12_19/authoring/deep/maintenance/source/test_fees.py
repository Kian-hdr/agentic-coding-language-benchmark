"""Invoice fee regression, exact rounding, compatibility and isolation tests."""
import json
import random
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
rng = random.Random(845)
requests = []
expected = []

def event(i, amount, status="paid", customer=" A "):
    return dict(id=str(i), customer=customer, amount_cents=amount, status=status)

def reference(r):
    if r.get("op") != "invoice":
        return {"error": "unknown_op"}
    has_fee = "fee_bps" in r
    out = dict(customers=[], accepted=0, duplicates=0, ignored=0, rejected=0,
               gross_cents=0, refund_cents=0, net_cents=0)
    if has_fee:
        out["fee_cents"] = 0
    seen, groups = set(), {}
    for e in r["events"]:
        if e["id"] in seen:
            out["duplicates"] += 1
            continue
        seen.add(e["id"])
        c, a, status = e["customer"].strip(" \t\r\n\v\f"), e["amount_cents"], e["status"]
        if not c or a < 0 or status not in ("paid", "refund", "pending", "void"):
            out["rejected"] += 1
            continue
        if status in ("pending", "void"):
            out["ignored"] += 1
            continue
        out["accepted"] += 1
        if c not in groups:
            groups[c] = dict(customer=c, gross_cents=0, refund_cents=0,
                             net_cents=0, count=0)
            if has_fee:
                groups[c]["fee_cents"] = 0
        row = groups[c]
        row["count"] += 1
        k = "gross_cents" if status == "paid" else "refund_cents"
        row[k] += a
        out[k] += a
        if has_fee and status == "paid":
            fee = (a * r["fee_bps"] + 5000) // 10000
            row["fee_cents"] += fee
            out["fee_cents"] += fee
    for c, row in sorted(groups.items()):
        row["net_cents"] = row["gross_cents"] - row["refund_cents"] - row.get("fee_cents", 0)
        out["customers"].append(row)
    out["net_cents"] = out["gross_cents"] - out["refund_cents"] - out.get("fee_cents", 0)
    return out

def add(r):
    requests.append(json.dumps(r, separators=(",", ":")))
    expected.append(reference(r))

# Every supported rate, ties, just below/above ties, zero and large exact integers.
for bps in range(1001):
    amounts = [0, 1, 4, 5, 6, 49, 50, 51, 4999, 5000, 5001, 10000,
               min((2**53 - 1 - 5000) // max(1, bps), 2**53 - 1 - 100000)]
    add(dict(op="invoice", fee_bps=bps,
             events=[event(i, a, customer="A" if i % 2 else "B") for i, a in enumerate(amounts)]))
# Per-event rounding differs from rounding the aggregated gross (2 versus 1).
add(dict(op="invoice", fee_bps=1000, events=[event(1, 5), event(2, 5)]))
assert expected[-1]["fee_cents"] == 2
for bps in [None, 0, 1, 1000]:
    for events in [[], [event(1, 100, "refund")], [
        event("invalid", -1), event("invalid", 100),
        event("empty", 100, customer=" \t"),
        event("pending", 100, "pending"), event("void", 100, "void"),
        event("bad", 100, "bad"), event("p", 5), event("p", 100),
        event("r", 100, "refund"), event("z", 0, customer="Z")]]:
        r = dict(op="invoice", events=events)
        if bps is not None:
            r["fee_bps"] = bps
        add(r)
for _ in range(200):
    events = [event(rng.randrange(40), rng.randrange(-2, 10**10),
                    rng.choice(["paid", "paid", "refund", "pending", "void", "bad"]),
                    rng.choice([" A ", "AA", "B", " \v", "Z"]))
              for _ in range(rng.randrange(100))]
    base = dict(op="invoice", events=events)
    add(base)
    add(dict(base, fee_bps=rng.randrange(1001)))
    add(dict(base, fee_bps=0))
    add(base)
# Escaped key spelling, unrelated nested key, and parser recovery.
requests.append('{"op":"invoice","fee_\\u0062ps":1000,"events":[{"id":"x","customer":"A","amount_cents":5,"status":"paid"}]}')
expected.append(reference(dict(op="invoice", fee_bps=1000, events=[event("x", 5)])))
add(dict(op="invoice", events=[event(1, 5)], nested=dict(fee_bps=1000)))
requests.append('{"op":"invoice","fee_bps":1000,}')
expected.append(dict(error="invalid_json"))
add(dict(op="invoice", fee_bps=0, events=[event(1, 5)]))
add(dict(op="invoice", events=[event(1, 5)]))
with tempfile.TemporaryDirectory(prefix="invoice_fees_") as d:
    inp, out, old = [Path(d) / name for name in ("input.jsonl", "output.jsonl", "old.jsonl")]
    inp.write_text("\r\n" + "\n".join(requests))
    subprocess.run([str(ROOT / "worker.sh"), str(inp), str(out)], cwd="/private/tmp", check=True)
    actual_lines = out.read_text().splitlines()
    assert len(actual_lines) == len(expected)
    for i, (line, want) in enumerate(zip(actual_lines, expected)):
        assert json.loads(line) == want, (i, requests[i], line, want)
    # Byte-for-byte old schema and behavior, including other operations.
    legacy = [s for s in requests if '"fee_bps"' not in s and "\\u0062" not in s]
    legacy += [
        '{"op":"telemetry","samples":[-2,5,8,1],"window":2,"threshold":3,"fee_bps":1000}',
        '{"op":"access_log","start_ms":0,"end_ms":10,"events":[],"fee_bps":1000}',
    ]
    inp.write_text("\n".join(legacy))
    subprocess.run([str(ROOT / "Fee_Recovery/program"), str(inp), str(old)], check=True)
    subprocess.run([str(ROOT / "worker.sh"), str(inp), str(out)], check=True)
    assert old.read_bytes() == out.read_bytes()
print(f"PASS: {len(expected)} fee/recovery/isolation comparisons; {len(legacy)} byte-identical legacy responses")
