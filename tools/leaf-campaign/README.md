<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# RV32 differential oracle for rate and channel helpers

The packet generator reads a named section from the SHA-256-pinned ESP32-C3
`libnet80211.a`. It sends the worker the register-level C prototype, applicable
external declarations, disassembly and relocations. The packet contains no
fixtures, reference C or expected results.

```sh
python3 -B tools/leaf-campaign/packet.py --list
python3 -B tools/leaf-campaign/packet.py chm_mhz2num > local/chm-packet.txt
uv run --script tools/leaf-campaign/verify.py chm_mhz2num \
    targets/esp32c3/baseline/main/rate_helpers/chm_mhz2num.c --receipt local/chm-verification.json
```

The verifier links the original member and the independently compiled candidate
into two small RV32IMC images. Each starts at the external symbol with identical
argument registers, caller-saved register noise, stack contents and private
data. Each case compares the return value and a 16 KiB arena including inputs,
output, globals and padding. Both executions must return through the supplied
return address, preserve SP, GP, TP and s0–s11, and stay within the instruction
bound. For the current-band callback, the oracle also compares the sequence of
arena snapshots at callback entry.

The ten functions exercise 3,123 deterministic cases. They include supported
and extended rate lists, nullable inputs, ordinary private LR rate records,
channel flags, NVS policy and the signed and unsigned divisions
used in channel conversion. Every conditional branch in the ten retail bodies
takes both edges. For each body the verifier alters one known retail instruction
in a third image and requires the fixtures to observe the change. The receipt
records both edge offsets, the first observed mutant mismatch, the compiler
outputs' hashes and the oracle source hashes.

The isolated images use a byte-copy implementation of `memcpy` and a caller-
controlled current-band stub. The campaign's linked firmware and hardware
receipts supply separate evidence about replacement ownership and actual
caller execution. The cases measure behavior on the listed inputs and memory
layouts.
