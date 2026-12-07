<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Reconstructing the ESP32-C3 radio archives

Give every retail function a stable identity, give every source implementation a test against retail, and pick work by following a real ESP-IDF operation across function boundaries. Keep the retail ABI throughout. This lets Espressif's callers exercise each replacement as it lands and gives us a way to remove whole archive members later.

Shogun's function pipeline mines ready work, audits it independently, and reruns the combined suite before committing. Its component pilot adds a second question. Can the reconstructed functions perform a useful operation together? On the C3, the firmware linker gives us an additional test. We can omit the original implementation and see what still builds and runs. [Shogun pipeline handoff](../../shogun2-prime/tools/notes/reconstruction/PIPELINE_COMPONENT_HANDOFF.md)

## Define the target once

Start with the flash-linked proprietary radio archives shipped for ESP32-C3 in the pinned ESP-IDF v6.1.1 checkout. Inventory the archive variants and the configurations that select them, including those outside the Wi-Fi scan diagnostic. Bluetooth controller, coexistence, optional Wi-Fi features, and RF test libraries need explicit entries or scope decisions. Factory mask ROM and source-built IDF are dependencies we can call. Record those boundaries so a version or configuration change is visible.

The preserved diagnostic names nine precompiled radio archives as link inputs. Five contributed executable sections, totaling 238,842 bytes. The 1,250 global code names shared by those archives and the ELF are a useful cross-check. Local functions, aliases, compiler clones, and discarded sections make that count unsuitable as the project denominator. [Diagnostic inventory](firmware.md)

The ESP-IDF v6.1.1 checkout ships 17 distinct prebuilt C3 radio archives. The dashboard includes all 8,353 ELF function starts across these binaries. The nine diagnostic input archives account for 3,229 of those starts. [Pinned archive paths and hashes](../sdk/c3-radio-archives.sha256)

| C3 archive family | Archives | Function bodies | Configuration or workload |
| --- | ---: | ---: | --- |
| Wi-Fi | 7 | 2,901 | Wi-Fi driver, ESP-NOW, mesh, SmartConfig and WAPI |
| PHY and Bluetooth baseband | 2 | 328 | Radio initialization and operation |
| RF and Bluetooth test modes | 2 | 435 | PHY certification test support |
| Coexistence | 1 | 96 | Software or external radio coexistence |
| Bluetooth controller | 2 | 3,064 | Default controller and flash-only build |
| BLE Mesh | 2 | 1,328 | Mesh v1.1 with ordinary or compressed logging |
| OpenThread border router | 1 | 201 | Thread border-router host with an external radio |

Each defined ELF `STT_FUNC` in an executable section contributes one body per archive hash, object member, section and starting offset. Aliases at one start share a row. Distinct binaries, including the two controller builds and the two BLE Mesh logging builds, each need their own verification. Byte-identical archive copies share one inventory. The progress bar credits each body once when the reviewed ledger marks its complete ABI contract as implemented. Guarded paths and model attempts appear separately. Mask ROM, data and source-built IDF components are outside this function count.

Generate a catalog from the original archives, relocations, and linked maps. Key a body by archive digest, member, section, and offset, with symbol names and per-image addresses attached. Group aliases at one body, keep distinct clone bodies visible, and flag unresolved or anonymous regions. Alongside the catalog, keep a small reviewed ledger of source owner, ABI, supported inputs, callees, shared data, and evidence. One C implementation can serve several entries when each mapping has evidence. A traced entry or reserved assignment earns no implementation credit.

For the pilot, a generated TSV inventory, a versioned manifest of replacements, and one verifier command per workload suffice. Use that manifest to build a retail reference image, a mixed C/retail comparison image, and an image that omits the selected originals entirely. As members become removable, track their tables, registered callbacks, and references from IRAM as well as their named text symbols.

## One trip through the pipeline

1. **Select a function on a named workload.** Start at an IDF call such as `esp_wifi_scan_get_ap_record`. Follow its retail calls and data dependencies. Queue the next entry whose inputs and effects we can observe. An unresolved callback or unknown object lifetime becomes a specific capture task. Independent leaves can proceed in parallel.
2. **Make a work packet.** Give the implementer the pinned member and entry, caller and callee disassembly with relocations, register arguments, object layouts with known offsets, an owned source path, and the intended test. Include lock and allocation ownership, interrupt context and required IRAM placement where applicable. Mark unknowns explicitly.
3. **Write one canonical C body.** Reuse it in fixture replay and behind the retail ABI. Extend the existing build-local archive edits to select replacements from the ledger. A diagnostic build can retain an original under a retail alias. A guarded implementation must decide whether it can handle a call before making any state change that the fallback would repeat. [Current build mechanism](../targets/esp32c3/baseline/CMakeLists.txt)
4. **Verify at the cheapest level that observes the behavior.** Run portable logic against captured retail inputs and outputs on the host. For RV32 layout and calling conventions, check the target build, the final call sites, and an invocation through the real caller. A pure conversion can run twice against the same input with separate output buffers. A dequeue, timer change, or radio operation needs independent starting states. Compare sequences from equivalent queues or paired firmware runs on one controlled AP. Count missed observations, fallbacks, and mismatches separately. [Paired hardware runner](../tools/capture-passive-pair.py)
5. **Integrate and retain the evidence.** A verifier independent of the implementation reruns the checks on the merged candidate. Include a negative control that would catch a plausible error, such as advancing the queue head twice. Keep a compact receipt with source and reference hashes, build configuration, fixture IDs, observed cases, result, and board identity when used. A failed run keeps its evidence and a reason to revisit it. Commit a passing change with its reproducible check.

## What counts as progress

| Claim | Evidence |
| --- | --- |
| A function is implemented | Named ABI and valid-input contract, reviewed branch and side-effect coverage, independent retail comparisons, and proof that the linked caller reaches C. Record guarded coverage separately. |
| A workload runs through C | Exercise its public entry point and compare the observable result and state transitions. Report C calls, fallbacks, oracle-only calls, and remaining retail services for that workload. |
| An original can be removed | Build with its code and private data unavailable, including diagnostic aliases. Audit the final ELF and map, then run the workload on the resulting image. Repeat at member and archive granularity. |

**ROM-bound bodies.** ESP-IDF's ROM linker scripts bind some names with hard `NAME = address;` assignments, which beat any object's definition. In today's ledger (2026-12-06), 172 Wi-Fi/PP/PHY/coexist bodies (`esp32c3.rom.ld`, `eco3.ld`) and 810 BT controller bodies (`bt_funcs.ld`, `eco3_bt_funcs.ld`, IRAM controller only), 982 in all, resolve to mask ROM in a normal link, in retail and in our images alike. A further 56 BT entries (28 IRAM-controller, 28 flash-controller) are bound to 0 by `ble_cca.ld`/`ble_test.ld`, so nothing runs for them. (When this paragraph was first written the counts were 148, 604 and 50.) Their strength stays what the RV32 oracle earned, because the C is graded against the retail archive's own copy. Their `coverage` did not stay: since 2026-12-05 such a body is `whole` only with a reach receipt from an opt-in `C3_ROM_OVERRIDE` run (487 of the 982 are), and the other 495 ROM-bound and all 56 stub-bound entries are `candidate` (`rom-bound`, `stub-bound`). The ledger says what ran: `"runs_from": "rom"` or `"stub"`, derived by `rom_override.py ledger` from `bodies.json`, `bodies-bt.json` and `stubs.json`, and checked by `graded_built_audit.py` against every build's `rom`/`stub` classes. `"board_reached": PATH` appears only where an opt-in `C3_ROM_OVERRIDE` board run showed the C running from a real caller (`fixtures/rom-override-01` and `fixtures/rom-override-03`, not published; the published override runs are `evidence/c3-reach-10/`). For such a body, the proof that a linked caller reaches C (the first row above) exists only where `board_reached` is set, and only for the override image. A paired board pass of the normal image says nothing about its C.

Report all three. A program that links with Wi-Fi disabled already boots today. Retiring the Wi-Fi archives requires the Wi-Fi workloads to pass with those archives absent. Full completion means the agreed C3 archive and feature matrix builds and runs this way, including initialization, teardown, failure handling, and hardware-dependent behavior. For PHY and calibration, ordinary connectivity exercises only part of the contract. Record which RF properties have measurements and which still need equipment.

## Worker and board scheduling

Start with worktree-based workers and a single board runner. Workers can recover contracts, write C, prepare fixtures, cross-build, and inspect maps concurrently. Give each canonical body one owner. Another worker can own the oracle. Serialize integration and recheck shared layouts and combined behavior when candidates meet.

Build before acquiring hardware. Lease the board by stable USB identity from flash through reset, serial capture, restoration, and a passing timer heartbeat. Lease the AP interface for the entire retail/source pair whenever the runner configures it. Releasing the board immediately after flashing would let another job reset it during capture. A second board pays off first for an overnight soak alongside short checks, or for a two-device workload. Two boards requesting different configurations on the same AP still contend for that interface. [Current lock and restoration behavior](beacon-oracle.md#parallel-work)

## First pilot and the longer path

*This section is the plan as written before the getter pilot (2026-11) and is kept as a record. It
does not describe the present state: the ledger has 8,321 entries and marks none as guarded, and
since 2026-12-05 both getter bodies (`wifi_get_ap_record_process`, `wifi_copy_ap_record`) are
`candidate` (`reach-unclear`) with no host grade. `getter-pilot.md` and `model-workers.md` are not
in this repository.*

The completed getter pilot (`getter-pilot.md`) includes the board fixtures, link checks, and a firmware mutation that the oracle rejected. Its blind model trial (`model-workers.md`) describes how to compare API workers against the same evidence.

Start with **consuming a completed scan result**. The diagnostic already invokes the public single-record getter, and the C `wifi_copy_ap_record` has matched all 92 output bytes for six live nodes. The comparison wrapper still invokes retail for each valid node. The next body on that path is `wifi_get_ap_record_process`, which owns the dequeue around the conversion. [Current board evidence](beacon-oracle.md#public-ap-record-conversion)

Seed the ledger with the existing six identities, distinguishing the three whole-function implementations from three guarded paths. Record that C reaches the population helper's replacement through the insertion path. Establish retail fixtures for empty, singleton, and multi-entry queues, repeated single reads, and clearing a partially consumed list. Then reconstruct the single getter, run the same sequences via the public API, and remove the original getter and converter bodies from one test image. Acceptance requires matching statuses, record bytes on equivalent input, queue head/tail/count transitions, and ownership of each freed node. Exercise the bulk getter in a build that actually links it before claiming that caller. This pilot tests the catalog, selection, differential oracle, and removal check in one small change series.

Next extend the verified boundary through scan result production and management-frame parsing. Then add named workloads for station association, data transfer, disconnect/reconnect, and power-save transitions. Use those workloads to expose dependencies in `libnet80211`, `libpp`, and `libphy`. Schedule optional protocols and Bluetooth from their own feature builds and oracles. Each milestone should identify the next original member we can drop and the public behavior that will prove it.


## Reusable RV32 fixtures

The next campaign can start from the shared scan, channel, country and NVS
fixtures. Preflight runs pinned retail code, measures conditional branches,
and requires the fixture to catch a deliberate code mutation. The ready
queue uses the linked diagnostic to surface each candidate's direct callers
and address references. [Preflight, packet generation, and grading](../tools/rv32-capacity/)
