<!--
SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: Apache-2.0
-->
# ESP32-C3 Rust radio pilot

This `no_std` crate contains ABI-compatible Rust ports of 349 functions from the reconstructed
ESP32-C3 Wi-Fi stack: the original ten-function pilot and 339 selected supplicant and net80211
bodies. Each function is compiled into its own RV32IMC relocatable object because an oracle fixture
may define the other functions as callbacks. The public Rust ledger keeps a port at `candidate`
until the Rust body is linked into firmware and reached by a real caller on a board.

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

The raw receipt binds `src/lib.rs`, `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml`, exact
`rustc -vV` output, the manifest, and the object graded. Generated objects and raw receipts stay
under ignored `local/`; reduced privacy-safe receipts are in `ledger/receipts/esp32c3-rust/`.
Each port is compiled under its own `port_name` cfg, so the reduced receipt keeps the per-function
object hash as its stable identity. Adding an unrelated cfg-gated port does not churn older
receipts; their source hash continues to name the exact whole-crate snapshot used for that grade.
Tier 2 assembles the selectable `libnet80211_rust.a` from a separate rebuild of every published
port and requires each object hash to match its receipt. The exact bytes checked here are therefore
also the bytes shipped in firmware; retained grade provenance cannot hide a changed port body and
whole-crate inlining cannot silently change the graded implementation.

Set `C3_NET80211=rust` for the complete archive boundary. It prints and records `349 of 1,222
bodies in Rust; 873 bridged from C`, compiles the bridge from an explicit generated list, and never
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

The latest cumulative archive-out integration audits 300 of the 349 Rust ports together, including
an FTM-enabled build for `ftm_burst_dur_to_usec`. The leaf audit proves each included Rust object
owns the final symbol, its original retail section is absent, and a linked non-probe path reaches
it. Forty-nine dependency or API helpers are deliberately omitted because this image has no such
linked path. Passing paired board runs have reached 223 ports from attributable callers; their
Rust-specific receipts are under `tools/reach-receipts/esp32c3-rust/`. The other 126 ports remain
candidates until a board workload actually reaches each one.
