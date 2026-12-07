<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# EFR32MG21 (IKEA STYRBAR)

This target covers Silicon Labs RAIL 2.19.1 for the Arm M33 in the
MGM210L022JNF module. The two archives selected by the Thread build are
pinned to Simplicity SDK 2025.6.1. The external STYRBAR OpenThread HTTP
firmware is the example workload. Its board setup, app sources, network
credentials and build products stay in the hardware project.

## Run the offline checks

From the repository root, install the pinned Python packages in
`requirements.txt` and put the Arm GNU tools on `PATH`. To verify an
existing SDK checkout, set `SIMPLICITY_SDK_PATH`. The optional fetch
command needs Git LFS and downloads the two pinned archives.

```sh
sdk/fetch-and-verify-simplicity.sh
mkdir -p local/efr32mg21
python3 -B -m oracle.armv8m inventory > local/efr32mg21/inventory.json
python3 -B -m oracle.armv8m stage-pa local/efr32mg21/staged
python3 -B -m oracle.armv8m stage-channel-config local/efr32mg21/staged-config
python3 -B -m oracle.armv8m pilot
python3 -B -m oracle.armv8m pilot --symbol sl_rail_get_channel
python3 -B -m oracle.armv8m pilot --symbol sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369
python3 -B -m oracle.armv8m pilot --symbol sli_rail_abc7196ead04976a18289a1791500047
python3 -B -m oracle.armv8m channel-config > local/efr32mg21/channel-config.json
python3 -B -m unittest discover -s tools -p test_efr32mg21.py
```

Use `sdk/fetch-and-verify-simplicity.sh --fetch NEW_DIR` to create a
pinned checkout. The staged archive includes unchanged vendor members
for which we still need replacements. Keep generated archives, object
inventories, link recipes and firmware images in ignored local storage.

## Replay the example firmware link

Build the STYRBAR HTTP app in its existing hardware project. Keep its
original binary as a reference and capture a verbose Makefile dry run
that forces the archive dependency out of date. Run the following from
this repository, with the paths set for your build.

```sh
archive="$SIMPLICITY_SDK_PATH/platform/radio/rail_lib/autogen/librail_release/librail_config_mgm210l022jnf_gcc.a"
make -C "$FIRMWARE_DIR" -n -W "$archive" -f ot-cli-mtd.Makefile release \
  ARM_GCC_DIR="$ARM_GCC_DIR" SDK_PATH="$SIMPLICITY_SDK_PATH" VERBOSE=true \
  > local/efr32mg21/link-recipe.txt

python3 -B -m oracle.armv8m relink-pa local/efr32mg21/relink \
  --firmware-dir "$FIRMWARE_DIR" --link-recipe local/efr32mg21/link-recipe.txt \
  --reference "$FIRMWARE_DIR/build/release/ot-cli-mtd.bin"
```

The audit checks that the four PA sections belong to the staged replacement
and that both relinks match the supplied binary byte for byte. Use the
generated Makefile and toolchain from the same build. The relink runs offline.

To verify the coherent 2.4 GHz config and shared metadata, use the same configuration archive
dry run and reference image with `relink-channel-config` and a separate output
directory. Staging compiles the descriptor, entries, attributes and stack info
against the SDK headers and puts them in their original `rail_config.o` section
slots. It preserves the section symbols used by retained channel arrays, verifies
ownership in the partial link and restores the two metadata symbols' local bindings.
It then compares the full member's allocated section order, payloads, relocations
and exports and audits the member in the firmware map. Both firmware relinks
must match the reference.

For the channel accessor, capture the dry run with `-W` set to the pinned
driver archive (`librail_module_efr32xg21_gcc_release.a`). Run `relink-channel`
with the same options and a separate output directory. It stages `get-channel.o`,
removes the original accessor from `rail_rf.o`, and confirms that the two exported
names point to the same body and that the link map attributes it to the staged
replacement. The control binary must match the reference.

Use the same driver-archive dry run with `relink-tx-power` and a separate
output directory to audit the raw transmit-power callee. Its replacement
comes from `get-tx-power.o` and the existing `RAIL_GetTxPower` entry point
tail-calls it.

Use `relink-symbol-rate` with the same driver-archive dry run to check the
symbol-rate callee. The audit resolves the C object's assert relocation
against the final firmware and compares the resulting body bytes with the
linked image.

## Batch grading and relinking

Add driver body definitions to `oracle/armv8m/accessors.py`. A definition
names its ELF symbol and member, source, register arguments, fixture sweep,
and branch sites. The fixture can declare readable and writable MMIO
registers, relocated globals, and direct or indirect call stubs. The stubs
record register and stack arguments, can fill a caller-owned stack buffer,
and can return a sequence of values for repeated calls. Fixtures can supply
stack arguments at entry, observe two-register returns and prescribe a
sequence of reads from one MMIO address. The grade command reports elapsed
oracle time per body.
Keep any `--survivors-dir` output in ignored local storage.

Use the driver-archive link recipe to stage and audit a batch in one control
link and one replacement link. `--with-channel-config` and `--with-pa`
include their data replacements in the same replacement image. The individual
staging and relink commands remain available for replaying existing receipts.
The driver audit preserves the bytes and relocations of retained sections.
It redirects calls within an archive member to the staged definitions and
preserves the section-relative address and size of retained symbols that the
C replacements now reference.

```sh
power=sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369
rate=sli_rail_abc7196ead04976a18289a1791500047
python3 -B -m oracle.armv8m grade-accessors --jobs 4 sl_rail_get_channel "$power" "$rate"
python3 -B -m oracle.armv8m relink-accessors local/efr32mg21/batch \
  sl_rail_get_channel "$power" "$rate" --with-channel-config --with-pa \
  --firmware-dir "$FIRMWARE_DIR" --link-recipe local/efr32mg21/driver-link-recipe.txt \
  --reference "$FIRMWARE_DIR/build/release/ot-cli-mtd.bin"
```

## Evidence and scope

State on 2026-12-06: the ledger has 195 of the driver archive's 1,234 bodies.
186 are `strong` and 9 `fixture-held` (891 survivors awaiting review); 194 are
`whole` and 1 is `candidate`. `strong` on this target means the fixture drives
every declared branch site both ways, rejects an empty body, and every
surviving single-bit mutant has an upheld review verdict; the verdicts hold
for the linked Secure-only STYRBAR Thread image, the review reports are not
published, every grade is single-engine, and every source was written by the
oracle author ([survivor rules](../../docs/efr32mg21-survivor-rules.md),
`ledger/README.md`).

The bullets below describe the pilot bodies and the first batches as they were
graded, 44 of the 195 bodies; where a status has changed since, the bullet
says so. The ten later batches (timer driver, FIFO, IEEE 802.15.4 startup,
radio state, clock, control, configuration, initialisation, HAL control and
HAL startup: 151 bodies) are recorded in the ledger and in
[`evidence/efr32mg21/`](../../evidence/efr32mg21/) only. The three
firmware-level figures in this section (391 retained function starts, 312,712
firmware bytes, 7,084 sequencer bytes) come from the external STYRBAR firmware
build and cannot be reproduced from this repository.

- The driver archive has 79 members and 1,234 ELF function starts, with
  aliases at the same section offset counted once. The three-member
  module configuration archive has zero functions. These are archive
  counts. The example firmware retained 391 driver function starts.
- The PA replacement matches four allocated sections totaling 236 bytes,
  the public ABI symbol and all three pointer relocations. The original
  cat-server link matched all 312,712 firmware bytes after replacement.
- The Arm M33 pilot compares `sl_rail_get_first_channel` with the
  pinned driver across explicit, active and missing configurations. It
  compares the return value, saved registers, memory and ordered accesses,
  including access widths. The 82 executions cover both outcomes at all
  three retail branches. The empty-body control was rejected. The
  single-bit sweep caught 188 of 192 mutations, leaving the grade
  `fixture-held` at the time. The four survivors were upheld in the
  2026-12-06 survivor review, so it is `strong` now. It is still a
  `candidate`: the source was written by the oracle author and has
  no hardware reach receipt.
- The `sl_rail_get_channel` fixture matches 60 cases and both outcomes at
  both branches. It rejects an empty body and catches 203 of 208 single-bit
  mutations, leaving the grade `fixture-held` at the time (`strong` now: the
  five survivors were upheld in review). The [live A/B](../../evidence/efr32mg21/channel-ab.md)
  traced the reconstructed body from the transmit-power caller and verified
  Thread attachment and the HTTP response on both images.
- The raw transmit-power callee matches 536 cases, including both outcomes
  of its conditional Thumb instruction block. It skips the power-level read
  when the PA is unconfigured. The empty-body control failed and 124 of 128
  single-bit changes were detected. Its fixture was `fixture-held` then and
  is `strong` now (four survivors upheld in review).
  The [live A/B](../../evidence/efr32mg21/tx-power-ab.md) traced both images
  from OpenThread radio setup and checked Thread attachment and HTTP responses.
- The symbol-rate callee matches 400 cases and both directions of its three
  conditional branches. The fixture records the assert stub's arguments and
  its position in the ordered memory accesses. The empty body and 349 of 352
  single-bit changes were detected. Its fixture was `fixture-held` then and
  is `strong` now (three survivors upheld in review).
  The [live scan A/B](../../evidence/efr32mg21/symbol-rate-ab.md) reached the
  callee during a channel-25 energy scan.
- The ten-body radio HAL batch covers transmit-power configuration, radio
  state and setup, and event dispatch. The [batch A/B](../../evidence/efr32mg21/radio-hal-batch-ab.md)
  traced all ten replacements from channel-25 scans in one firmware image.
  Nine also ran during Thread HTTP requests. Their grades were `fixture-held`
  then; all ten are `strong` now, after review.
- The eleven-body PA and radio-control batch replaces callers and helpers
  from the radio HAL trace. It covers PA supply and power dispatch, channel
  selection and configuration, and radio-mode changes. All eleven ran during
  channel-25 scans in a cumulative image. The transmit-power configuration
  wrapper caught every single-bit mutation. The other ten fixtures had
  survivors awaiting review; nine are `strong` now and one
  (`select-channel-entry.c`) is still `fixture-held` with 86 survivors open.
  [PA and radio control A/B](../../evidence/efr32mg21/pa-radio-control-ab.md)
- The nineteen-body protocol timer batch covers timer queue dispatch, counter
  rollover, clock conversion and wakeup control. All nineteen ran during
  channel-25 Thread HTTP requests, and twelve ran during energy scans.
  A separate timer compare-programming body awaited an oracle that can observe
  conditional store traffic reliably; it has since been graded
  (`program-radio-compare.c`: `whole`, `fixture-held`, 111 survivors open).
  Of the nineteen, 18 are `strong` now and one is `fixture-held`.
  [Protocol timer A/B](../../evidence/efr32mg21/timer-ab.md)
- The coherent 2.4 GHz channel descriptor graph covers nine allocated sections
  and 11 of the 62 allocated relocations in `rail_config.o`. The report uses
  DWARF types to name fields and records section metadata, payload hashes,
  exports and relocation targets. The C replacements cover the descriptor's
  24 bytes and two relocations, the entry array's 72 bytes and six relocations,
  and 10 bytes of shared channel attributes and stack information. The modem
  tables they reference come from the pinned member.
- The oracle runs with explicit code and RAM mappings, exact MMIO access
  checks, and returning call stubs on a bounded private stack. Peripheral
  state transitions, independent engine comparison and ROM attribution are
  future work. EFR32xG21 radio sequencer payloads remain separate data inputs.
  The example link retains 7,084 bytes from its sequencer object.
