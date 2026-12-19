# Rattle native Apple Silicon evaluation packet

Compiler: community xymoxy/rattle tag v0.1.0-arm64-macos, commit 6256fe28c2f308285c2bfe4492859ff621335b7e. Official language source initial release 3237c1496bb7566637d2bacf51c67d8c984d4e56. Use only the assigned Rattle implementation, never rustc. No network or added dependencies. The preinstalled wrapper `./rattle-build SOURCE OUTPUT [dev|release]` calls the native Rattle compiler, std library and Mach-O backend. Prefer dev for fast iteration, release (-O3) for final performance artifacts. Both builds skip formal proofs, so don't claim verification for these general workloads. Use `./rattle-build main.rt program dev` or `./rattle-build main.rt program release`. The runtime executable is a native arm64 Mach-O. No Cargo or Bazel needed. The helper is compilation infrastructure, no task logic.

A source with `#![dialect(Rust)]` uses familiar Rust syntax and runtime safety checks, still compiled by Rattle. The installed compiler supports .rt or .rs roots and sibling source modules. Standard library APIs resemble Rust but have gaps. Relevant docs, language skills and stdlib may be read at the installed PORT directory below. Avoid assuming all Rust standard library facilities exist. Use self-contained Rattle JSON parsing and serialization; no external JSON implementation or other-language parser is installed/allowed for this lane. For the file worker all JSON parsing, IO and application computation must be Rattle. Shell wrappers only launch the compiler or native binary and map paths/arguments. Build outside runtime timing; worker.sh should exec the prebuilt binary.

Tested native starting idiom:
```rattle
#![dialect(Rust)]
use std::io::{BufRead, BufReader, Write};
use std::collections::HashMap;
fn main() {
  let args: Vec<String> = std::env::args().collect();
  let input = std::fs::File::open(&args[1]).unwrap();
  let mut output = std::fs::File::create(&args[2]).unwrap();
  let mut values: HashMap<String,i64> = HashMap::new();
  for line in BufReader::new(input).lines() { let line = line.unwrap(); values.insert(line, 9007199254740991i64 / 2); }
  let mut names: Vec<String> = values.keys().cloned().collect(); names.sort();
  for name in names { writeln!(&mut output, "{}={}", name, values[&name]).unwrap(); }
}
```
The above is a toolchain transport demonstration only, not a task solution. Args, file I/O, buffered line iteration, strings, collections, lexical sorting and i64 arithmetic passed a release-build native preflight. For pilot use Rust-dialect `std::fs::read_to_string` or `File`+`Read`, and `println!` to return JSON. Check exact stdlib if an API fails. Native O3 is not proof certification.

Installed PORT={RATTLE_PORT_ROOT}; relevant allowed source/docs: PORT/rattle/docs/GUIDE.md, PORT/rattle/tests/dialect/README.md, PORT/rattle/library/{core,alloc,std}/src, PORT/skills/{rattle,antt}/SKILL.md, PORT/rattle/bootstrap/macos/README.md. Read exact toolchain paths, no neighboring project/workspaces. No access to prior runs, benchmark evaluators, datasets, or solutions.
