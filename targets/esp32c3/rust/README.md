<!--
SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: Apache-2.0
-->
# ESP32-C3 Rust radio pilot

This `no_std` crate contains ABI-compatible Rust ports of ten leaf functions from the reconstructed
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
`C3_RATE_HELPERS` selection. CMake builds the selected Rust objects into its build directory. When
`C3_RATE_PROBE=ON`, those firmware-only objects call the existing entry probe and report their
real callers; oracle objects never enable that instrumentation.

The cumulative integration currently selects `chm_get_band_from_chan`,
`ieee80211_get_cipher_mic_len` and `ieee80211_parse_action`. A passing paired board run reached the
first from `ieee80211_hostap_send_beacon_process`; its Rust-specific receipt is under
`tools/reach-receipts/esp32c3-rust/`. The other two remain candidates because that workload did not
reach them.
