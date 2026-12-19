#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
checker=${ANTT_BIN:-"$root/upstream/antt/target/release/antt"}
if [[ ! -x "$checker" ]]; then
    echo 'Build the pinned AnTT checker first or set ANTT_BIN.' >&2
    exit 1
fi
if [[ ! "$root/specs/Lib.antt" -ef "$root/model/src/Lib.antt" ]]; then
    echo 'The standalone model must refer to the exact Rattle specification.' >&2
    exit 1
fi
(cd "$root/model" && "$checker" check --no-cache src)
