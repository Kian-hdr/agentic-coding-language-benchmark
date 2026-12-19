#!/usr/bin/env python3
"""Run the pinned community port's MIR theorem and verdict for the policy.

Use the port's public logic-library setup, keeping our own specs and proofs
separate and preserving the normal failure behavior of the proof checker.
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT / "port"
RATTLE = PORT / "build/rattle"
DRIVER = PORT / "rattle/bootstrap/macos"
sys.path.insert(0, str(DRIVER))
from prove_macos import ensure_checked_logic


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trial", action="store_true")
    parser.add_argument("--mutation", action="store_true")
    args = parser.parse_args()
    out = ROOT / "build" / ("mutation" if args.mutation else "proof")
    out.mkdir(parents=True, exist_ok=True)
    policy = (ROOT / "src/policy.rt").read_text()
    if args.mutation:
        original = "return 2;"
        if policy.count(original) != 1:
            raise RuntimeError("Mutation no longer matches the policy body")
        policy = policy.replace(original, "return 3;")
    source = out / "authorization.rt"
    source.write_text(policy + "\n" + (ROOT / "tests/proved_main.rt").read_text())

    hashes, checked, libraries = ensure_checked_logic(RATTLE, PORT / "build/logic-cache", 4)
    logic = ["--checked-logic", str(checked), "--logic-hashes", str(hashes), "--threads", "4"]
    for name, path in libraries:
        logic += ["--logic", f"{name}={path}"]

    theorem = out / "authorization.theorem"
    command = [str(RATTLE), "theorem", "--crate-name", "authorization", "--output", str(theorem), *logic,
               "--spec", f"Lib.antt={ROOT / 'specs/Lib.antt'}"]
    proof = ROOT / "macos/proofs.antt"
    if proof.exists():
        command += ["--antt", f"Lib.antt={proof}"]
    if args.trial:
        command += ["--trial"]
    command += ["--untracked", str(source)]
    subprocess.run(command, cwd=PORT / "rattle", check=True)
    if args.trial:
        return

    binary = out / "authorization"
    subprocess.run([str(RATTLE), "verdict", "--crate-name", "authorization", "--target", "arm64-macos",
                    "--output", str(binary), *logic, str(theorem)], cwd=PORT / "rattle", check=True)
    subprocess.run([str(binary)], check=True)
    print(f"MIR theorem accepted, verdict emitted, and native scenario harness exited 0: {binary}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
