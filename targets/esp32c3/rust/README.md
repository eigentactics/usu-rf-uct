<!--
SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: Apache-2.0
-->
# ESP32-C3 Rust radio pilot

This `no_std` crate contains ABI-compatible Rust ports of 60 functions from the reconstructed
ESP32-C3 Wi-Fi stack: the original ten-function pilot and 50 selected supplicant and net80211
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

After exporting ESP-IDF and installing the pinned Python requirements, grade that exact object:

```sh
python3 -B oracle/rv32/verify.py rsn_cipher \
  --candidate-object local/c3-rust/rsn_cipher.o \
  --candidate-manifest local/c3-rust/rsn_cipher.build.json \
  --receipt local/c3-rust/rsn_cipher.json
```

The raw receipt binds `src/lib.rs`, `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml`, exact
`rustc -vV` output, the manifest, and the object graded. Generated objects and raw receipts stay
under ignored `local/`; reduced privacy-safe receipts are in `ledger/receipts/esp32c3-rust/`.

For cumulative firmware builds, pass the port names as `C3_RUST_HELPERS` beside the existing
`C3_RATE_HELPERS` selection. A Rust port may be a registry body or a helper pulled in beside one;
CMake selects the Rust object by source basename and fails configuration if the surrounding
`C3_RATE_HELPERS` selection does not activate it. When `C3_RATE_PROBE=ON`, those firmware-only
objects call the existing entry probe and report their real callers; oracle objects never enable
that instrumentation. The leaf audit includes Rust-only dependency helpers in the same ownership,
retail-section-removal and caller checks as registry bodies.

Selecting `ftm_burst_dur_to_usec` requires an FTM-enabled firmware configuration; the cumulative
workload check supplies that with `C3_FTM=ON` and rejects the selection otherwise.

The latest cumulative archive-out integration audits 48 Rust ports together, including an
FTM-enabled build for `ftm_burst_dur_to_usec`. The leaf audit proves each included Rust object owns
the final symbol, its original retail section is absent, and a linked caller reaches it. Twelve new
dependency-only helpers are deliberately omitted from that image because their known callers need
candidate-03, WPS, or enterprise workloads unavailable on the bench. Passing paired board runs
have reached 26 ports from attributable callers; their Rust-specific receipts are under
`tools/reach-receipts/esp32c3-rust/`. The other 34 ports remain candidates until a board workload
actually reaches each one.
