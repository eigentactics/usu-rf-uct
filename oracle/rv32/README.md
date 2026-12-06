<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Preparing the next RV32 campaign

The shared fixture covers channel-manager state, regulatory country records,
private scan timing storage, scan-ID lock and log calls, and NVS settings. Preparing a related function
uses one target entry and an existing set of fixture inputs, with a specific
retail instruction mutation. Add new input states when the target needs them.
The retail suite must execute both edges of each conditional branch and
detect the mutation before the target enters the queue.

Run the preflight against a linked diagnostic from the repository root.

```sh
python3 -B oracle/rv32/queue.py \
  --elf local/cumulative-check/removed/c3_diagnostic.elf \
  --output local/rv32-capacity/preflight
```

The command skips functions with previous attempts or reviewed implementations.
It writes blind packets, their SHA-256 digests, and preflight receipts into
the output directory. `ready.json` records the linked ELF digest and elapsed
preflight time. Its hardware backlog pairs each previously accepted candidate
with the caller references available in that ELF.
Direct calls and address references from the chosen image appear separately
in the queue. These references describe reachability in that image. Board
caller observations still come from the firmware capture. The first queue
contains 23 targets and 2,460 retail cases. The complete preflight and
packet build took about eight seconds on the development host. This measures
the repeatable part after ABI recovery and fixture design.

Emit a blind packet, then grade a C submission using the same retail cases.

```sh
name=ieee80211_regdomain_min_chan
python3 -B oracle/rv32/packet.py "$name" > "local/$name.packet"
uv run --script oracle/rv32/verify.py "$name" "local/$name.c" \
  --receipt "local/$name.verdict.json"
```

The verifier compares the return register for non-void functions, mutable
memory, preserved registers and the memory visible at each call to the
retained country helper. For country lookups it links the original dependency
with the candidate and removes the selected retail body from that object.
For scan timing it maps each named private section to the same fixture address
in both images. When one of these functions is selected in an ESP-IDF integration build, the
archive builder exports its required names at the original storage anchors
after checking the pinned section and its size. The fixture addresses belong
to the emulator, and the firmware linker places the actual storage. The C3
smoke build linked the duration reset fixture and recorded retail `scan_done`
calling it during the cumulative workload. [Smoke source and board receipt](../fixtures/rv32-capacity/)

The scan-ID fixture records lock and unlock calls with mutable-memory
snapshots. A controlled unlock callback can change the stored ID so the
verifier checks both the saved result and the value observed by the log call.

The target catalog, fixture cases and negative controls stay local to the
coordinator. The packet contains the recovered declaration, retail disassembly,
relocations and available external declarations.


The hardware backlog fed the unchanged `esp_wifi_scan_get_ap_records`
candidate into the cumulative build. The source ELF linked the diagnostic
caller to C and C to the queue callback. Retail and source matched on the
limited-capacity bulk case, and the prior cumulative checks passed.
[Bulk-record integration receipt](../fixtures/rv32-capacity/bulk-scan-board.json)

## scan_parse_beacon and its insertion clones

Family `scan_beacon` (`scan_beacon_callbacks.py`, `scan_beacon_cases.py`,
`scan_beacon_parse_cases.py`) grades `scan_parse_beacon`,
`scan_add_ssid.isra.0` and `scan_add_ssid_do.constprop.0` with every callee
stubbed. Each recorded call carries its arguments, the bytes behind pointer
arguments and a hash of the arena at the call. Design, domain, exemptions and
mutation results: [../scan-beacon-fixture.md](../scan-beacon-fixture.md).
