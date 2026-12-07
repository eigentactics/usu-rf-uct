<!--
SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: Apache-2.0
-->
# ESP32-C3 Rust radio pilot

This `no_std` crate contains ABI-compatible Rust ports of 615 functions from the reconstructed
ESP32-C3 Wi-Fi stack. Each function is compiled into its own RV32IMC relocatable object because an
oracle fixture may define the other functions as callbacks. The public Rust ledger keeps a port at
`candidate` until the Rust body is linked into firmware and reached by a real caller on a board.

The pinned toolchain and target install through rustup:

```sh
rustup toolchain install 1.100.1 --profile minimal
rustup target add --toolchain 1.100.1 riscv32imc-unknown-none-elf
```

Build one hash-bound object and manifest:

```sh
targets/esp32c3/rust/build-object.py rsn_cipher
```

Grade that exact object under the pinned Python environment:

```sh
targets/esp32c3/rust/grade.py rsn_cipher
```

The raw receipt binds every `src/*.rs` module, `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml`,
exact `rustc -vV` output, the manifest, and the object graded. The reduced receipt publishes an
aggregate `source_inputs_sha256` for that complete Rust source closure where the grade recorded one
(about a third of the receipts on 2026-12-06; older grades predate it). Generated objects and raw receipts stay
under ignored `local/`; reduced privacy-safe receipts are in `ledger/receipts/esp32c3-rust/`.
Each port is compiled under its own `port_name` cfg, so the reduced receipt keeps the per-function
object hash as its stable identity. Adding an unrelated cfg-gated port does not churn older
receipts; their source hash continues to name the exact whole-crate snapshot used for that grade,
which for most entries is an earlier `lib.rs` than the one in this tree. The hash that is checked
against this tree is the object hash (`ledger/README.md`).
Tier 2 assembles the selectable `libnet80211_rust.a` from a separate rebuild of every published
port and requires each object hash to match its receipt. The exact bytes checked here are therefore
also the bytes shipped in firmware; retained grade provenance cannot hide a changed port body and
whole-crate inlining cannot silently change the graded implementation.

Set `C3_NET80211=rust` for the complete archive boundary. It prints and records the current Rust
and explicit reconstructed-C bridge body counts, compiles the bridge from an explicit generated list, and never
falls back to retail libnet80211. The final-map audit distinguishes receipt-bound Rust objects,
declared bridge bodies and the five named ESP-IDF strong platform overrides, and rejects panic
machinery in the shipped Rust archive.

For cumulative firmware builds, pass the port names as `C3_RUST_HELPERS` beside the existing
`C3_RATE_HELPERS` selection. A Rust port may be a registry body or a helper pulled in beside one;
CMake selects the Rust object by source basename and fails configuration if the surrounding
`C3_RATE_HELPERS` selection does not activate it. When `C3_RATE_PROBE=ON`, those firmware-only
objects call the existing entry probe and report their real callers; oracle objects never enable
that instrumentation. The leaf audit includes Rust-only dependency helpers in the same ownership,
retail-section-removal and caller checks as registry bodies.

Selecting `ftm_burst_dur_to_usec` requires an FTM-enabled firmware configuration; the cumulative
workload check supplies that with `C3_FTM=ON` and rejects the selection otherwise.

The latest cumulative archive-out integration rebuilds and receipt-hash-checks all 614 Rust ports,
including an FTM-enabled build for `ftm_burst_dur_to_usec`. The default final image retains 484 Rust
bodies (725 of 1,222 libnet80211 bodies linked: 484 Rust, 236 C bridge, 5 platform overrides). The ownership audit proves each retained Rust object owns the final symbol, no retail
libnet80211 section survives, and no Rust panic machinery is present. Passing paired board runs
have reached 371 ports from attributable callers; their
Rust-specific receipts are under `tools/reach-receipts/esp32c3-rust/`. The other 243 ports remain
candidates until a board workload actually reaches each one.

Reach images link the complete Rust selection with each port's entry probe compiled in:
`tools/check-c3-net80211-reach.sh` builds a retail reference and a `C3_NET80211=rust`,
`C3_NET80211_TRACE=ON` image with the same workload. Every traced object's untraced twin must
first reproduce its receipt hash. The probes record into the diagnostic's `C3_COVERAGE`
first-caller table, keyed by function address, so the reach image links exactly the bodies the
untraced build of the same workload configuration links (525 in `evidence/c3-rust-21`). The default
configuration links fewer, so a port reached there is not necessarily in the default image. `tools/audit_c3_net80211_reach.py` attributes each first return address to
a call site in the ELF, and `promote_reach.py` turns a published audit into Rust reach receipts
(`evidence/c3-rust-21`).

Evidence strength follows the C ledger's rule: `strong` means every retail conditional branch was
reached both ways by the fixture cases. Rust `branch_coverage` is counted from the raw branch edges
(`publish.py`) and never from the verifier's exemption table, so no Rust grade rests on a "never
executed" or "not reached by search" exemption. The verifier accepts a body only if a case tells it
from an empty one, and every reduced receipt records that empty-body mutant as caught. On
2026-12-06 (strength-audit-01) all 614 ports were rebuilt to their ledger hashes and re-graded on
the current oracle: every grade reproduced its outcome, branch coverage and strength (569 `strong`,
45 `partial`, none `unreproduced`).
