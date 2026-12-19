#!/bin/sh
set -eu
cd "$(dirname "$0")"
./program --test
./run.sh example_request.json > example_actual.json
cmp example_expected.json example_actual.json
printf '%s\n' 'Request-file interface passed'
