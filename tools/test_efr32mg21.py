# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Pin and evidence checks that also replay the pilot when Simplicity SDK is available."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import _needs
from grade_receipts import load_bundle

_needs.guard_module(__name__)

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "ledger/efr32mg21.json"
RECEIPTS = ROOT / "ledger/receipts/efr32mg21"


class Ledger(unittest.TestCase):
    def check_pins_and_source_hashes(self, ledger, root=ROOT):
        bundle = load_bundle()
        pins = ROOT / "sdk/efr32mg21-archives.sha256"
        archives = {Path(path).name: digest for line in pins.read_text().splitlines()
                    if line and not line.startswith("#") for digest, path in [line.split()]}
        for name, row in (*ledger["entries"].items(), *ledger["data_entries"].items()):
            self.assertEqual(row["archive_sha256"], archives[row["archive"]], f"{name}: archive_sha256")
            source = root / row["source"]
            self.assertEqual(row["source_sha256"], hashlib.sha256(source.read_bytes()).hexdigest(),
                             f"{name}: source_sha256")
            # The existing data entries bind the source and pin the SDK separately.
            closure = (bundle.closure_sha256(source) if name in ledger["entries"] else
                       hashlib.sha256(f"{source.name} {row['source_sha256']}\n".encode()).hexdigest())
            self.assertEqual(row["source_closure_sha256"], closure,
                             f"{name}: source_closure_sha256")

    def test_pins_and_source_hashes(self):
        self.check_pins_and_source_hashes(json.loads(LEDGER.read_text()))

    def test_changed_data_source_fails_ledger_hash_check(self):
        name = "ieee802154_2p4_coherent_channels"
        row = json.loads(LEDGER.read_text())["data_entries"][name]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / row["source"]
            source.parent.mkdir(parents=True)
            source.write_bytes((ROOT / row["source"]).read_bytes() + b"\n/* changed */\n")
            with self.assertRaisesRegex(AssertionError, f"{name}: source_sha256"):
                self.check_pins_and_source_hashes({"entries": {}, "data_entries": {name: row}}, root)

    def test_mutation_survivors_hold_the_fixtures(self):
        rows = json.loads(LEDGER.read_text())["entries"]
        oracle_files = sorted((ROOT / "oracle/armv8m").glob("*.py"))
        manifest = "".join(f"{p.relative_to(ROOT).as_posix()} {hashlib.sha256(p.read_bytes()).hexdigest()}\n"
                           for p in oracle_files)
        for name, row in rows.items():
            with self.subTest(symbol=name):
                receipt = json.loads((RECEIPTS / f"{name}.json").read_text())
                for key in ("evidence_strength", "branch_coverage", "coverage"):
                    self.assertEqual(receipt[key], row[key])
                self.assertEqual(receipt["oracle"]["oracle_files_sha256"], hashlib.sha256(manifest.encode()).hexdigest())
                sweep = receipt["mutation_sweep"]
                self.assertEqual(sweep["tried"], sweep["caught"] + sweep["survivors"])
                unclassified = receipt["fixture"]["unclassified_survivors"]
                unreviewed = sweep["unreviewed_survivors"]
                self.assertLessEqual(unclassified, unreviewed)
                self.assertLessEqual(unreviewed, sweep["survivors"])
                if unclassified or unreviewed:
                    self.assertTrue(receipt["fixture"]["held"])
                    self.assertEqual(receipt["evidence_strength"], "fixture-held")


class SimplicityParity(unittest.TestCase):
    def command(self, *args):
        return subprocess.check_output([sys.executable, "-B", "-m", "oracle.armv8m", *args],
                                       cwd=ROOT, text=True)

    def test_pa_object_and_pinned_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertIn("236 matching data bytes, 3 matching relocations", self.command("stage-pa", temp))
        inventories = json.loads(self.command("inventory"))
        counts = [(len(archive["members"]), sum(len(m["bodies"]) for m in archive["members"]))
                  for archive in inventories]
        self.assertEqual(counts, [(79, 1234), (3, 0)])

    def test_pa_wrong_calibration_is_rejected(self):
        from oracle.armv8m.objects import (CONFIG, TARGET, ELFFile, archives, compile_c,
                                          data_signature, read_member)

        pinned = archives(os.environ["SIMPLICITY_SDK_PATH"])
        expected = data_signature(read_member(pinned[CONFIG], "rail_pa_curves.o"))
        source = TARGET / "src/mgm210l-pa-curves.c"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / source.name
            path.write_text(source.read_text().replace("{180, 2187, -278405}", "{180, 2186, -278405}"))
            candidate = path.with_suffix(".o")
            compile_c(path, candidate)
            with candidate.open("rb") as stream:
                actual = data_signature(ELFFile(stream))
        self.assertNotEqual(actual, expected)

    def test_accessor_fixtures_replay_their_receipts(self):
        from oracle.armv8m.accessors import ACCESSORS

        paths = sorted(RECEIPTS.glob("*.json"))
        batch = json.loads(self.command("grade-accessors", "--jobs", "4", *(path.stem for path in paths)))
        self.assertEqual(set(batch), {path.stem for path in paths})
        for path in paths:
            with self.subTest(symbol=path.stem):
                receipt = json.loads(path.read_text())
                report = batch[path.stem]["report"]
                self.assertEqual(report["cases"], receipt["fixture"]["cases"])
                self.assertEqual(report["cases"], sum(1 for _ in ACCESSORS[path.stem].fixtures()))
                self.assertEqual(report["branch_coverage"], receipt["branch_coverage"])
                self.assertTrue(report["empty_body_rejected"])
                for key in ("tried", "caught", "survivors", "survivor_positions_sha256"):
                    self.assertEqual(report["mutations"][key], receipt["mutation_sweep"][key])

    def test_staged_accessor_replaces_retail_symbols(self):
        from oracle.armv8m.accessors import ACCESSORS
        from oracle.armv8m.get_channel import accessor
        from oracle.armv8m.objects import DRIVER, read_member

        for spec in (spec for spec in ACCESSORS.values() if spec.command):
            with self.subTest(symbol=spec.symbol), tempfile.TemporaryDirectory() as temp:
                self.command(f"stage-{spec.command}", temp)
                archive = Path(temp) / DRIVER
                table = read_member(archive, spec.member).get_section_by_name(".symtab")
                for name in spec.exports:
                    self.assertIsNone(table.get_symbol_by_name(name))
                address, body = accessor(read_member(archive, spec.replacement), spec.symbol)
                self.assertEqual(address, 0)
                self.assertTrue(body)

    def test_staged_batch_replaces_multiple_sections_in_one_member(self):
        from oracle.armv8m.accessors import (ACCESSORS, APPLY_RAC_FLAG, GET_CHANNEL, MODULE_ASSERT,
                                            PA_SUPPLY, SAVED_RADIO_MASK, TX_POWER)
        from oracle.armv8m.objects import DRIVER, data_signature, read_member

        restore_mask = "sli_rail_3209015e469febd3aebf12c10b838c78"
        symbols = (TX_POWER, GET_CHANNEL, APPLY_RAC_FLAG, restore_mask, PA_SUPPLY)
        with tempfile.TemporaryDirectory() as temp:
            self.command("stage-accessors", temp, *symbols)
            archive = Path(temp) / DRIVER
            for symbol in symbols:
                with self.subTest(symbol=symbol):
                    spec = ACCESSORS[symbol]
                    original = read_member(archive, spec.member)
                    self.assertIsNone(original.get_section_by_name(spec.section))
                    replacement = read_member(archive, spec.replacement)
                    self.assertIsNotNone(replacement.get_section_by_name(spec.section))
            trimmed = read_member(archive, ACCESSORS[APPLY_RAC_FLAG].member)
            table = trimmed.get_section_by_name(".symtab")
            for name in (APPLY_RAC_FLAG, restore_mask):
                imported, = table.get_symbol_by_name(name)
                self.assertEqual(imported["st_shndx"], "SHN_UNDEF")
            saved_mask, = table.get_symbol_by_name(SAVED_RADIO_MASK)
            self.assertEqual(saved_mask["st_info"]["bind"], "STB_GLOBAL")
            self.assertEqual(trimmed.get_section(saved_mask["st_shndx"]).name, f".data.{SAVED_RADIO_MASK}")
            _, relocations, _ = data_signature(trimmed)
            self.assertIn((0x12, 10, APPLY_RAC_FLAG, None),
                          relocations[".text.sli_rail_dadf1c52f26190429dcacf7151424c68"])
            module = read_member(archive, ACCESSORS[PA_SUPPLY].member)
            helper, = module.get_section_by_name(".symtab").get_symbol_by_name(MODULE_ASSERT)
            self.assertEqual(helper["st_info"]["bind"], "STB_GLOBAL")
            self.assertEqual(module.get_section(helper["st_shndx"]).name, f".text.{MODULE_ASSERT}")

    def test_staged_radio_defaults_and_callback_keep_retained_bindings(self):
        from oracle.armv8m.ieee802154_accessors import INIT_FILTER
        from oracle.armv8m.objects import DRIVER, archives, data_signature, read_member

        callback = "sli_rail_a8ad4c6e1a6fd4bd419176ffe7e198ac"
        retail = archives(os.environ["SIMPLICITY_SDK_PATH"])[DRIVER]
        with tempfile.TemporaryDirectory() as temp:
            self.command("stage-accessors", temp, INIT_FILTER, callback)
            staged = Path(temp) / DRIVER
            ieee = "rail_ieee802154.o"
            original_data = read_member(retail, ieee).get_section_by_name(".rodata").data()
            retained = read_member(staged, ieee)
            anchor, = retained.get_section_by_name(".symtab").get_symbol_by_name("rail_ieee802154_default_addresses")
            anchored_section = retained.get_section(anchor["st_shndx"])
            self.assertEqual(anchored_section.name, ".rodata")
            self.assertEqual(anchor["st_value"], 0)
            self.assertEqual(anchored_section.data(), original_data)
            power = read_member(staged, "rail_power_manager.o")
            imported, = power.get_section_by_name(".symtab").get_symbol_by_name(callback)
            self.assertEqual(imported["st_shndx"], "SHN_UNDEF")
            _, relocations, _ = data_signature(power)
            self.assertIn((0x6c, 2, callback, None), relocations[".text.sl_rail_deinit_power_manager"])

    def test_staged_channel_callback_preserves_the_retained_thumb_entry(self):
        from oracle.armv8m.accessors import ACCESSORS
        from oracle.armv8m.objects import DRIVER, data_signature, read_member
        from oracle.armv8m.radio_configuration_accessors import DEFAULT_CALLBACK

        wrapper = "sli_rail_ae1c971823300cdc95a697ee27859a7c"
        spec = ACCESSORS[wrapper]
        with tempfile.TemporaryDirectory() as temp:
            self.command("stage-accessors", temp, wrapper)
            staged = Path(temp) / DRIVER
            retained = read_member(staged, spec.member)
            symbol, = retained.get_section_by_name(".symtab").get_symbol_by_name(DEFAULT_CALLBACK)
            self.assertEqual((symbol["st_info"]["type"], symbol["st_info"]["bind"]), ("STT_FUNC", "STB_GLOBAL"))
            self.assertEqual(symbol["st_value"], 1)
            self.assertEqual(retained.get_section(symbol["st_shndx"]).name, ".text." + DEFAULT_CALLBACK)
            _, relocations, _ = data_signature(read_member(staged, spec.replacement))
            self.assertEqual(sum(row[1:] == (2, DEFAULT_CALLBACK, None) for row in relocations[spec.section]), 1)

    def test_symbol_rate_fixture_distinguishes_assert_arguments(self):
        from oracle.armv8m.accessors import ACCESSORS, ASSERT_HELPER, SYMBOL_RATE, get_symbol_rate_case
        from oracle.armv8m.engine import CODE, STUB_OFFSET, execute
        from oracle.armv8m.objects import DRIVER, archives, read_member
        from oracle.armv8m.pilot import bind, code_for

        pinned = archives(os.environ["SIMPLICITY_SDK_PATH"])
        spec = ACCESSORS[SYMBOL_RATE]
        body, relocations = code_for(read_member(pinned[DRIVER], spec.member), SYMBOL_RATE)
        (offset, _, _), = relocations
        retail = bind(body, relocations, CODE, {ASSERT_HELPER: CODE + STUB_OFFSET})
        fixture = get_symbol_rate_case(None, 0, 0, 0xba)
        original, _ = execute(retail, *fixture, calls=spec.calls)
        self.assertEqual(original.calls, ((1, ASSERT_HELPER, (0, 76, 3168)),))

        # Change the MOVS immediate for the file ID and leave the return value alone.
        bad = bytearray(retail)
        bad[offset - 4] ^= 1
        altered, _ = execute(bytes(bad), *fixture, calls=spec.calls)
        self.assertEqual((altered.result, altered.accesses), (original.result, original.accesses))
        self.assertEqual(altered.calls, ((1, ASSERT_HELPER, (0, 77, 3168)),))

    def test_timer_counter_returns_the_second_read_and_extends_the_rollover(self):
        from oracle.armv8m.accessors import ACCESSORS, FILLS
        from oracle.armv8m.engine import CODE, STUB_OFFSET, execute
        from oracle.armv8m.objects import DRIVER, archives, read_member
        from oracle.armv8m.pilot import bind, code_for
        from oracle.armv8m.timer_accessors import COUNTER, counter_case

        pinned = archives(os.environ["SIMPLICITY_SDK_PATH"])
        spec = ACCESSORS[COUNTER]
        body, relocations = code_for(read_member(pinned[DRIVER], spec.member), COUNTER)
        targets = {data.symbol: data.address for data in spec.globals}
        targets.update({call.symbol: CODE + STUB_OFFSET + index * 2 for index, call in enumerate(spec.calls)})
        retail = bind(body, relocations, CODE, targets)
        for fill in FILLS:
            with self.subTest(fill=fill):
                observed, _ = execute(retail, *counter_case(2, 4, fill), calls=spec.calls, result_words=2)
                self.assertEqual(observed.result, 0x300000014)
                counter_reads = [value for write, address, width, value in observed.accesses
                                 if not write and address == 0xb801c020 and width == 4]
                self.assertEqual(counter_reads, [0xfffffff0, 0x14])

    def test_timer_conditional_store_preserves_following_compare(self):
        from oracle.armv8m.engine import execute
        from oracle.armv8m.spec import PAGE, RAM

        # Store R0 through R2 if R1 is 1, then return 116 if R3 is at least 0x40000000.
        body = bytes.fromhex("10b5012908bfc2f80000b3f1804f01d300f001f810bd74207047")
        for store in (0, 1):
            for value, expected in ((0x3fffffff, 99), (0x40000000, 116)):
                with self.subTest(store=store, value=value):
                    observed, _ = execute(body, bytes(PAGE), (99, store, RAM, value), 0x25,
                                          private_frame=True, resume_after_it_store=True)
                    self.assertEqual(observed.result, expected)
                    self.assertEqual(observed.accesses, ((True, RAM, 4, 99),) if store else ())

    def test_thumb_gate_rejects_nested_it_including_the_final_slot(self):
        from oracle.armv8m.engine import thumb_it_end

        self.assertEqual(thumb_it_end(bytes.fromhex("08bf0120"), 0, 1), 4)
        for code, slots in (("08bf18bf0120", 1), ("0cbf012018bf0120", 2)):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, "UNPREDICTABLE nested Thumb IT"):
                    thumb_it_end(bytes.fromhex(code), 0, slots)

    def test_thumb_gate_rejects_reserved_multiple_transfer_registers(self):
        from oracle.armv8m.engine import validate_thumb32

        for first, second in ((0xe884, 0x000f), (0xe92d, 0x4010), (0xe8bd, 0x8010)):
            validate_thumb32(first, second)
        for first, second in ((0xe884, 0x200f), (0xe884, 0x800f), (0xe92d, 0x6010), (0xe8bd, 0xa010)):
            with self.subTest(first=hex(first), second=hex(second)):
                with self.assertRaisesRegex(ValueError, "UNPREDICTABLE Thumb multiple-transfer"):
                    validate_thumb32(first, second)

    def test_thumb_gate_rejects_advanced_simd_on_m33(self):
        from struct import pack
        from oracle.armv8m.engine import execute
        from oracle.armv8m.spec import PAGE, RAM

        # STRB.W r8,[r3] with its first-halfword bit 8 toggled is decoded by
        # the generic disassembler as VST1.8 {d8[0]},[r3],r0. This core does
        # not implement the Advanced SIMD extension.
        execute(pack("<HHH", 0xf883, 0x8000, 0x4770), bytes(PAGE), (0, 0, 0, RAM), 0x25)
        with self.assertRaisesRegex(ValueError, "UNDEFINED Advanced SIMD VST1"):
            execute(pack("<HHH", 0xf983, 0x8000, 0x4770), bytes(PAGE), (0, 0, 0, RAM), 0x25)

    def test_thumb_gate_rejects_the_reviewed_unpredictable_encodings(self):
        from struct import pack
        from oracle.armv8m.engine import execute
        from oracle.armv8m.spec import PAGE

        pairs = (
            ((0xf04f, 0x32ff), (0xf04d, 0x32ff)),  # MOV versus ORR with SP as the source
            ((0xfab3, 0xf383), (0xfab2, 0xf383)),  # CLZ with conflicting source fields
            ((0xf1b8, 0x0f00), (0xf1b8, 0x1f00)),  # CMP with zero in a replicated encoding
            ((0xf365, 0x0341), (0xf36d, 0x0341)),  # BFI with SP as the source
            ((0xf365, 0x0341), (0xf365, 0x0f41)),  # BFI with PC as the destination
            ((0xf36f, 0x0341), (0xf36f, 0x0d41)),  # BFC with SP as the destination
            ((0xf36f, 0x0341), (0xf36f, 0x0340)),  # BFC with an inverted bit interval
            ((0xf04f, 0x0300), (0xf00f, 0x0300)),  # MOV versus AND with PC as the source
            ((0xf000, 0x0300), (0xf00d, 0x0300)),  # AND with SP as the source
            ((0xf000, 0x0300), (0xf000, 0x0d00)),  # AND with SP as the destination
            ((0xf010, 0x0f00), (0xf000, 0x0f00)),  # TST versus AND with PC as the destination
            ((0xf010, 0x0f00), (0xf01f, 0x0f00)),  # TST with PC as the source
        )
        for valid, invalid in pairs:
            with self.subTest(instruction=invalid):
                execute(pack("<HHH", *valid, 0x4770), bytes(PAGE), (), 0x25)
                with self.assertRaisesRegex(ValueError, "UNPREDICTABLE Thumb"):
                    execute(pack("<HHH", *invalid, 0x4770), bytes(PAGE), (), 0x25)

    def test_thumb_gate_rejects_cbz_inside_an_it_block(self):
        from struct import pack
        from oracle.armv8m.engine import thumb_it_end

        # ITEE LE followed by MOVLE, SUBGT and a mutated CBZGT. CBZ and
        # CBNZ are not permitted in any slot of an IT block.
        with self.assertRaisesRegex(ValueError, "CBZ or CBNZ inside an IT block"):
            thumb_it_end(pack("<HHHH", 0xbfd2, 0x2100, 0x1aa3, 0xb39b), 0, 3)


    def test_coherent_descriptor_relocation_closure(self):
        report = json.loads(self.command("channel-config"))
        nodes = report["nodes"]
        self.assertEqual((report["member_sections"], report["member_relocations"]), (43, 62))
        self.assertEqual((len(nodes), sum(len(node["relocations"]) for node in nodes.values())), (9, 11))
        root = nodes[report["root"]]
        self.assertEqual((root["type"], root["size"], root["alignment"]), ("RAIL_ChannelConfig_t", 24, 4))
        base, configs = root["relocations"]
        self.assertEqual((base["field"], configs["field"]), ("phyConfigBase", "configs"))
        config_list = nodes[configs["target"]]
        self.assertEqual((config_list["type"], config_list["elements"]), ("RAIL_ChannelConfigEntry_t[]", 2))
        for node in nodes.values():
            for edge in node["relocations"]:
                self.assertIn(edge["target"], nodes)

    def test_staged_coherent_channel_config_matches_member(self):
        from oracle.armv8m.coherent_descriptor import LOCAL_DEPENDENCIES, MEMBER
        from oracle.armv8m.objects import CONFIG, archives, data_signature, read_member

        retail = archives(os.environ["SIMPLICITY_SDK_PATH"])[CONFIG]
        with tempfile.TemporaryDirectory() as temp:
            report = self.command("stage-channel-config", temp)
            self.assertIn("24 matching descriptor bytes, 2 matching relocations", report)
            self.assertIn("72 matching entry bytes, 6 matching relocations", report)
            self.assertIn("10 matching shared metadata bytes", report)
            expected = data_signature(read_member(retail, MEMBER))
            staged = read_member(Path(temp) / CONFIG, MEMBER)
            actual = data_signature(staged)
            self.assertEqual(list(actual[0]), list(expected[0]))
            self.assertEqual(actual, expected)
            table = staged.get_section_by_name(".symtab")
            for name in LOCAL_DEPENDENCIES:
                symbol, = table.get_symbol_by_name(name)
                self.assertEqual(symbol["st_info"]["bind"], "STB_LOCAL", name)

    def test_coherent_descriptor_rejects_wrong_pointer_target(self):
        from oracle.armv8m.coherent_descriptor import SOURCE, stage
        from oracle.armv8m.objects import CONFIG, archives

        sdk = os.environ["SIMPLICITY_SDK_PATH"]
        pinned = archives(sdk)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            source = output / SOURCE.name
            source.write_text(SOURCE.read_text().replace("ieee802154_2p4_coherent_channels",
                                                         "ieee802154_2p4_antdiv_channels"))
            with self.assertRaisesRegex(ValueError, "relocations"):
                stage(pinned, sdk, output, source=source)
            self.assertFalse((output / CONFIG).exists())

    def test_coherent_entries_reject_wrong_modem_delta(self):
        from oracle.armv8m.coherent_descriptor import ENTRIES_SOURCE, stage
        from oracle.armv8m.objects import CONFIG, archives

        sdk = os.environ["SIMPLICITY_SDK_PATH"]
        pinned = archives(sdk)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            source = output / ENTRIES_SOURCE.name
            source.write_text(ENTRIES_SOURCE.read_text().replace("ieee802154_2p4_coherent_11_25_modemConfig",
                                                                 "ieee802154_2p4_antdiv_11_25_modemConfig"))
            with self.assertRaisesRegex(ValueError, "relocations"):
                stage(pinned, sdk, output, entries_source=source)
            self.assertFalse((output / CONFIG).exists())

    def test_shared_metadata_rejects_wrong_stack_info(self):
        from oracle.armv8m.coherent_descriptor import METADATA_SOURCE, stage
        from oracle.armv8m.objects import CONFIG, archives

        sdk = os.environ["SIMPLICITY_SDK_PATH"]
        pinned = archives(sdk)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            source = output / METADATA_SOURCE.name
            source.write_text(METADATA_SOURCE.read_text().replace(".phy_id = 0", ".phy_id = 1"))
            with self.assertRaisesRegex(ValueError, "allocated bytes"):
                stage(pinned, sdk, output, metadata_source=source)
            self.assertFalse((output / CONFIG).exists())


class EngineFidelity(unittest.TestCase):
    """A memory hook inside an IT block must not disturb the instructions after it.

    Unicorn restores the IT state into xPSR before a memory hook and never
    clears it.  Unrepaired, the first instruction of the next translated
    block runs as a stale IT slot: skipped when the condition has become
    false, or executed without setting flags.
    """

    def run_words(self, words, arguments):
        from oracle.armv8m.engine import execute
        from oracle.armv8m.spec import PAGE

        code = b"".join(int(word, 16).to_bytes(2, "little") for word in words.split())
        return execute(code, bytes(PAGE), arguments, 0x25, instruction_budget=32)

    def test_instruction_after_a_hooked_it_load_is_not_skipped(self):
        from oracle.armv8m.spec import RAM

        # cmp r0,#0; it hi; ldrhi r3,[r1]; cmp r2,#9 (HI now false); b 1f; nop; 1: movs r0,#5; bx lr
        observation, visited = self.run_words("2800 bf88 680b 2a09 e000 bf00 2005 4770", (1, RAM + 0x100, 0, 0))
        self.assertIn(0xc, visited)
        self.assertEqual(observation.result, 5)

    def test_instruction_after_a_hooked_it_store_sets_flags(self):
        from oracle.armv8m.spec import RAM

        # cmp r0,#0; it hi; strhi r3,[r1]; b 1f; nop; 1: lsls r0,r2,#31 (Z set); it eq; moveq r0,#7; bx lr
        for access in ("600b", "680b"):
            with self.subTest(access=access):
                observation, _ = self.run_words(f"2800 bf88 {access} e000 bf00 07d0 bf08 2007 4770",
                                                (1, RAM + 0x100, 0, 0))
                self.assertEqual(observation.result, 7)

    # The cases below put a hooked access before later slots of its IT block.  Each runs unsplit
    # and with the instruction after an access on a translation-page boundary, where Unicorn
    # must start a new block and take the remaining IT state from xPSR.  r0 points at a RAM
    # word holding 0x100 (the next word holds 0x77), r1 = 0x1000, r2 = 5, and r3 picks the
    # condition: `cmp r3, #0` is EQ for 0.  Every sequence ends in
    # `ite eq; moveq r0,#0x10; movne r0,#0x20; adds r0,r0,r2`, so the result also says whether
    # the flags of the compare survived the block.
    BOUNDARY = 0x11000      # a page boundary for 1 KiB and for 4 KiB translation pages
    TAIL = "bf0c 2010 2020 1880"

    def run_placed(self, words, split, condition):
        """Run with the instruction at byte offset `split` on a page boundary (None: unsplit).
        Returns the result and the two RAM words."""
        from unicorn import UC_ARCH_ARM, UC_HOOK_BLOCK, UC_MODE_MCLASS, UC_MODE_THUMB, UC_PROT_EXEC, UC_PROT_READ, Uc
        from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R3, UC_ARM_REG_SP
        from oracle.armv8m.engine import ARM_M33_MODEL, CODE, RETURN_OFFSET, execute
        from oracle.armv8m.spec import PAGE, RAM

        code = b"".join(int(word, 16).to_bytes(2, "little") for word in words.split())
        base = CODE if split is None else self.BOUNDARY - split
        ram = bytearray(PAGE)
        ram[0x100:0x108] = (0x100).to_bytes(4, "little") + (0x77).to_bytes(4, "little")
        arguments = (RAM + 0x100, 0x1000, 5, condition)
        if split is not None:
            # The premise of the split cases: the translator does start a block at the boundary.
            plain = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
            plain.ctl_set_cpu_model(ARM_M33_MODEL)
            plain.mem_map(base & -PAGE, 3 * PAGE, UC_PROT_READ | UC_PROT_EXEC)
            plain.mem_write(base, code)
            plain.mem_map(RAM, PAGE)
            plain.mem_write(RAM, bytes(ram))
            starts = []
            plain.hook_add(UC_HOOK_BLOCK, lambda core, address, size, _: starts.append(address))
            for register, value in zip(range(UC_ARM_REG_R0, UC_ARM_REG_R3 + 1), arguments):
                plain.reg_write(register, value)
            plain.reg_write(UC_ARM_REG_SP, RAM + PAGE - 16)
            plain.reg_write(UC_ARM_REG_LR, (base + RETURN_OFFSET) | 1)
            plain.emu_start(base | 1, base + RETURN_OFFSET, count=32)
            self.assertIn(self.BOUNDARY, starts)
        observation, _ = execute(code, bytes(ram), arguments, 0x25, instruction_budget=32, code_base=base)
        return (observation.result, int.from_bytes(observation.memory[0x100:0x104], "little"),
                int.from_bytes(observation.memory[0x104:0x108], "little"))

    def check_placements(self, words, splits, expected):
        for split in (None, *splits):
            for condition, wanted in expected.items():
                with self.subTest(split=split, condition=condition):
                    self.assertEqual(self.run_placed(words, split, condition), wanted)

    def test_later_then_slot_after_a_hooked_load(self):
        # cmp r3,#0; itt eq; ldreq r1,[r0]; addeq r2,#1; ...; add r0,r1; bx lr
        # EQ: r1 = 0x100 and r2 = 6, and the 16-bit add inside the block leaves Z set.
        self.check_placements(f"2b00 bf04 6801 3201 {self.TAIL} 4408 4770", (6,),
                              {0: (0x10 + 6 + 0x100, 0x100, 0x77), 1: (0x20 + 5 + 0x1000, 0x100, 0x77)})

    def test_else_slot_after_a_hooked_store(self):
        # cmp r3,#0; ite ne; strne r1,[r0]; addeq r2,#1; ...; bx lr
        # NE stores and must skip the add; EQ skips the store and must add.
        self.check_placements(f"2b00 bf14 6001 3201 {self.TAIL} 4770", (6,),
                              {0: (0x10 + 6, 0x100, 0x77), 1: (0x20 + 5, 0x1000, 0x77)})

    def test_four_slots_with_two_hooked_accesses(self):
        # cmp r3,#0; itttt eq; ldreq r1,[r0]; addeq r2,#1; streq r2,[r0,#4]; addeq r2,#1; ...; add r0,r1; bx lr
        # Split after the load, and after the store.  EQ: 6 is stored, then r2 = 7.
        self.check_placements(f"2b00 bf01 6801 3201 6042 3201 {self.TAIL} 4408 4770", (6, 10),
                              {0: (0x10 + 7 + 0x100, 0x100, 6), 1: (0x20 + 5 + 0x1000, 0x100, 0x77)})

    def test_block_split_after_a_hooked_last_slot(self):
        # cmp r3,#0; it eq; ldreq r1,[r0]; adds r2,#1; ...; add r0,r1; bx lr
        # The add is outside the block: it must run and clear Z, so the tail takes its NE arm.
        # Unrepaired, the split case ran it as a stale EQ slot that keeps Z, and returned 0x116.
        self.check_placements(f"2b00 bf08 6801 3201 {self.TAIL} 4408 4770", (6,),
                              {0: (0x20 + 6 + 0x100, 0x100, 0x77), 1: (0x20 + 6 + 0x1000, 0x100, 0x77)})


_needs.apply(globals())
