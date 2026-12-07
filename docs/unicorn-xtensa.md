<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# The Unicorn Xtensa fork (not yet published)

The Xtensa oracle grades every ESP32-S3 candidate on two engines: `xtemu`, a Python interpreter
in this repository (`oracle/xtensa/oracle-proto/`), and a local fork of
[Unicorn](https://github.com/unicorn-engine/unicorn) with an Xtensa target. The fork is not
published yet. Until it is, outsiders can reproduce the xtemu half of every S3 grade, but not the
second-engine (`dual_engine: agree`) half. The grading receipts (`ledger/receipts/esp32s3/`,
`engines.identities`) record which engine build each grade used: xtemu hash, adapter (`ucxt`) hash,
`libunicorn.so.2` hash and build commit. The ledger itself records only the engine names and
`dual_engine`.

This page describes, in broad strokes, what the fork is and what was done to it.

## Base

| Source | Ref | Used for |
|---|---|---|
| Unicorn | `dev` at `8317c393` | the engine and its API |
| QEMU | `v5.0.1` (`386b2a57`) | `target/xtensa`, the same QEMU base Unicorn uses |
| Espressif's QEMU fork | `esp-develop` at `093b0c34` | the `core-esp32s3` core description overlay (Tensilica/Cadence configuration files) |

Unicorn and QEMU are GPL-2.0. The Tensilica/Cadence core-description files keep their own
MIT-style permission notices, and the QEMU Xtensa target files keep their original BSD-style
notice. Because the fork is GPL-2.0 it is a separate repository; this repository only imports the
`unicorn` Python module at run time.

## What was done to it

1. **A port, then a spike.** QEMU 5.0.1's Xtensa target, configured with Espressif's ESP32-S3
   core, was wired into Unicorn: registers, the public `xtensa.h` arch header, Python binding
   constants and symbol-suffix headers. The mechanical edits were made by scripts over pristine
   upstream files, so they can be redone.
2. **The chip as measured, where QEMU differs.** Behaviour was measured on an ESP32-S3 board
   (rev v0.2), and the engine follows the chip:
   - unaligned 16- and 32-bit accesses to internal DRAM read and write the bytes at the address,
     and fault elsewhere (QEMU silently clears the low address bits);
   - instruction-bus RAM used as data follows the measured load/store rules;
   - `movsp` with a spilled caller raises the Alloca exception into a guest vector, so ESP-IDF's
     own alloca handler runs;
   - the floating-point unit (NaN selection and quieting, sticky FSR flags, FCR/FSR read-back,
     tininess after rounding, conversions) follows about 205,000 measured vectors. Divide and
     square root, which the S3 builds from Newton-iteration helper instructions with no published
     bit-level definition, are accepted only as the exact libgcc instruction sequences and then
     give the correctly rounded result.
3. **Harness guarantees.** Code hooks run once per executed instruction, and their writes to
   window state take effect immediately (the harness forces register-window spills between
   instructions). Exceptions can be routed into guest vectors or stopped at, as the harness
   chooses. Unaligned accesses are counted and logged. Multi-threaded use is made safe (init lock,
   shared TCG handles, thread-local ISA state).
4. **Model registers for negative controls.** Each alternative behaviour (QEMU's, the other
   candidate answer to a silicon question, or an earlier, weaker version of this engine) can be
   switched on by a configuration bit. The harness uses them to show that its checks would catch
   that behaviour. Grading always runs with them off.
5. **Stale translated code.** The harness writes guest memory between runs, so the adapter must
   never execute a translated block made from earlier bytes. A negative control (`UXT_STALE_CODE`)
   shows that every body fails preflight if it does.

## Independence, stated plainly

For integer, memory and register-window behaviour, xtemu and the fork are independent
implementations: hand-written Python on one side, QEMU's translators and the real window and
alloca handler code on the other. For floating point they are not. The fork's FPU was rewritten to
the same measured model as xtemu, so floating-point agreement checks the implementation, not the
semantics. The semantics rest on the silicon measurements.

## Status

The fork, its build script and its unit tests exist and are pinned by commit. The harness adapter
and the xtemu/silicon cross-checks are in this repository under `oracle/xtensa/oracle-proto/unicorn/`.
Publishing the fork is a separate decision. When it is published, this page will carry its URL and
the exact pinned commit.
