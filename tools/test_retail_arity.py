# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""retail_arity and extern_arity_audit --catalog-retail: argument registers from retail code."""
import unittest

import extern_arity_audit as audit
import retail_arity as ra


def dis(section, name, lines, labels=()):
    """objdump -dr text: LINES are (offset, op, operands[, [(reloc type, symbol)]]); LABELS
    {offset: '.Lnn'} add local label lines."""
    out = [f"Disassembly of section {section}:", "", f"00000000 <{name}>:"]
    labels = dict(labels)
    for line in lines:
        off, op, args = line[:3]
        if off in labels and off:
            out += ["", f"{off:08x} <{labels[off]}>:"]
        out.append(f"  {off:x}:\t00000000          \t{op}\t{args}")
        for typ, sym in (line[3] if len(line) > 3 else ()):
            out.append(f"\t\t\t{off:x}: R_RISCV_{typ}\t{sym}")
            out.append(f"\t\t\t{off:x}: R_RISCV_RELAX\t*ABS*")
    return "\n".join(out) + "\n\n"


def funcs(text, member="m.o", jump_tables=None):
    fs = ra.parse(text, member)
    labels = {lb for f in fs for lb in f.labels}
    for f in fs:
        f.text_labels, f.jump_tables = labels, dict(jump_tables or {})
    return fs


def call(off, sym):
    return [(off, "auipc", "ra,0x0", [("CALL", sym)]), (off + 4, "jalr", f"ra # {off:x} <x+0x{off:x}>")]


# Retail mesh_parent.o _mesh_find_root_competitor (excerpt): the entry tests a1, and the
# competitor loop reads a2..a5 (here reduced to the reads). The catalog listed two registers.
FIND = dis(".text._mesh_find_root_competitor", "_mesh_find_root_competitor", [
    (0x0, "addi", "sp,sp,-368"),
    (0x2, "sw", "s0,360(sp)"),
    (0x4, "bnez", "a1,c <.L5>", [("RVC_BRANCH", ".L5")]),
    (0x6, "mv", "s0,a0"),
    (0x8, "j", "1a <.L6>", [("RVC_JUMP", ".L6")]),
    (0xc, "lbu", "a6,4(a1)"),
    (0x10, "lw", "a7,0(a2)"),
    (0x14, "add", "a6,a3,a4"),
    (0x18, "sw", "a5,0(sp)"),
    (0x1a, "addi", "sp,sp,368"),
    (0x1c, "ret", ""),
], {0xc: ".L5", 0x1a: ".L6"})

# A caller that sets up six registers for it: constants, an address, and loaded values.
CALLER = dis(".text.esp_mesh_parent_select", "esp_mesh_parent_select", [
    (0x0, "addi", "sp,sp,-32"),
    (0x2, "lw", "a5,0(s0)"),
    (0x4, "beqz", "a5,30 <.L2>", [("RVC_BRANCH", ".L2")]),
    (0x6, "li", "a0,1"),
    (0x8, "addi", "a1,sp,8"),
    (0xa, "lui", "a2,0x0", [("HI20", "g_buf")]),
    (0xe, "mv", "a2,a2", [("LO12_I", "g_buf")]),
    (0x12, "lw", "a3,4(s0)"),
    (0x14, "li", "a4,0"),
    (0x16, "lbu", "a5,8(s0)"),
    *call(0x18, "_mesh_find_root_competitor"),
    (0x20, "j", "30 <.L2>", [("RVC_JUMP", ".L2")]),
    (0x30, "ret", ""),
], {0x30: ".L2"})


class EntryTaintTest(unittest.TestCase):
    def test_reads_on_some_path_and_derefs(self):
        (f,) = funcs(FIND)
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["reads"]), [0, 1, 2, 3, 4, 5])
        self.assertEqual(sorted(t["derefs"]), [1, 2])
        self.assertEqual(sorted(t["nullchecks"]), [1])  # bnez a1 at entry
        self.assertFalse(t["varargs"])

    def test_write_before_read_is_not_an_argument(self):
        (f,) = funcs(dis(".text.f", "f", [(0, "li", "a1,3"), (2, "sw", "a1,0(a0)"), (4, "ret", "")]))
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["reads"]), [0])
        self.assertEqual(sorted(t["derefs"]), [0])

    def test_copy_into_saved_register_then_deref(self):
        (f,) = funcs(dis(".text.f", "f", [(0, "mv", "s0,a2"), *call(2, "g"), (0xa, "lw", "a0,4(s0)"),
                                           (0xc, "ret", "")]))
        t = ra.entry_taint(f, f.text_labels)
        self.assertIn(2, t["reads"])
        self.assertEqual(sorted(t["derefs"]), [2])  # s0 survives the call; a2 does not

    def test_call_clobbers_argument_registers(self):
        (f,) = funcs(dis(".text.f", "f", [*call(0, "g"), (8, "sw", "a1,0(a0)"), (0xa, "ret", "")]))
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(t["reads"], set())

    def test_ret_with_entry_a0_is_not_a_read(self):
        # esp_mesh_rx_task_deinit: one path returns a0 unwritten; the body takes no argument.
        (f,) = funcs(dis(".text.f", "f", [(0, "beqz", "s1,6 <.L1>", [("RVC_BRANCH", ".L1")]),
                                          (2, "li", "a0,0"), (6, "ret", "")], {6: ".L1"}))
        t = ra.entry_taint(f, f.text_labels, ("a0",))
        self.assertEqual(t["reads"], set())
        self.assertEqual(t["returns"], {0})

    def test_varargs_prologue_spills_are_not_reads(self):
        lines = [(0, "addi", "sp,sp,-48")] + [(2 + 2 * i, "sw", f"a{i},{20 + 4 * i}(sp)") for i in range(1, 8)]
        lines += [(0x20, "lw", "a5,0(a0)"), (0x22, "ret", "")]
        (f,) = funcs(dis(".text.v", "v", lines))
        t = ra.entry_taint(f, f.text_labels)
        self.assertTrue(t["varargs"])
        self.assertEqual(sorted(t["reads"]), [0])

    def test_tail_call_forwards_and_derive_arity_resolves_it(self):
        # esp_phy_ble_rx-style trampoline: auipc t1; jr t1 with the caller's a0..a2 untouched.
        text = dis(".text.tramp", "tramp", [(0, "auipc", "t1,0x0", [("CALL", "callee")]), (4, "jr", "t1")])
        (f,) = funcs(text)
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(t["reads"], set())
        self.assertEqual({j for c, j, _ in t["forwards"] if c == "callee"}, set(range(8)))
        taint = {("m.o", "tramp"): t}
        self.assertEqual(ra.derive_arity(taint, lambda n: 3 if n == "callee" else None)[0][("m.o", "tramp")], 3)
        self.assertEqual(ra.derive_arity(taint, lambda n: None)[0][("m.o", "tramp")], 0)

    def test_switch_is_not_an_indirect_tail_call(self):
        lines = [(0, "lui", "a4,0x0", [("HI20", ".L9")]), (4, "slli", "a5,a0,0x2"),
                 (6, "mv", "a4,a4", [("LO12_I", ".L9")]), (0xa, "add", "a5,a5,a4"),
                 (0xc, "lw", "a5,0(a5)"), (0xe, "jr", "a5"),
                 (0x10, "lw", "a0,0(a1)"), (0x12, "ret", ""), (0x14, "li", "a0,0"), (0x16, "ret", "")]
        (f,) = funcs(dis(".text.sw", "sw", lines, {0x10: ".L3", 0x14: ".L4"}), jump_tables={".L9": {".L3", ".L4"}})
        kinds = [ra.classify(f, i, f.text_labels)[0] for i in range(len(f.insns))]
        self.assertEqual(kinds[5], "switch")
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["reads"]), [0, 1])  # a1 read through the .L3 case
        self.assertEqual(t["forwards"], [])

    def test_function_pointer_table_is_an_indirect_tail_call(self):
        # libnet80211 ieee80211_send_action: a handler loaded from .LANCHOR0 (a table of
        # function pointers, no text-label entries) and tail-called with jr a5 @0x62. a4 is
        # written (slli a4,a2,2) before the only path that adds it; .L35 is not a successor
        # of the jr, so entry a4 is not read. The body reads a0..a2 and forwards a3 to the
        # handler (its 14 callers set at most a0..a3), so the 4-register catalog prototype
        # stands; before the fix .L35 made a4 a read and the audit called it short (5).
        lines = [(0x0, "li", "a5,7"), (0x2, "beq", "a1,a5,54 <.L19>", [("BRANCH", ".L19")]),
                 (0x6, "blt", "a5,a1,22 <.L20>", [("BRANCH", ".L20")]),
                 (0xa, "li", "a5,3"), (0xc, "beq", "a1,a5,3c <.L21>", [("BRANCH", ".L21")]),
                 (0x10, "li", "a5,4"), (0x12, "beq", "a1,a5,78 <.L22>", [("BRANCH", ".L22")]),
                 (0x16, "beqz", "a0,8e <.L18>", [("RVC_BRANCH", ".L18")]),
                 (0x18, "lui", "a5,0x0", [("HI20", "send_inval")]),
                 (0x1c, "mv", "a5,a5", [("LO12_I", "send_inval")]),
                 (0x20, "j", "62 <.L28>", [("RVC_JUMP", ".L28")]),
                 (0x22, "li", "a5,8"), (0x24, "beq", "a1,a5,64 <.L24>", [("BRANCH", ".L24")]),
                 (0x28, "li", "a5,127"), (0x2c, "bne", "a1,a5,16 <.L23>", [("BRANCH", ".L23")]),
                 (0x30, "bnez", "a2,16 <.L23>", [("RVC_BRANCH", ".L23")]),
                 (0x32, "lui", "a5,0x0", [("HI20", ".LANCHOR2")]),
                 (0x36, "lw", "a5,0(a5)", [("LO12_I", ".LANCHOR2")]),
                 (0x3a, "j", "5e <.L26>", [("RVC_JUMP", ".L26")]),
                 (0x3c, "li", "a5,2"), (0x3e, "bltu", "a5,a2,16 <.L23>", [("BRANCH", ".L23")]),
                 (0x42, "lui", "a5,0x0", [("HI20", ".LANCHOR0")]),
                 (0x46, "slli", "a4,a2,0x2"),
                 (0x4a, "mv", "a5,a5", [("LO12_I", ".LANCHOR0")]),
                 (0x4e, "add", "a5,a5,a4"), (0x50, "lw", "a5,0(a5)"),
                 (0x52, "j", "5e <.L26>", [("RVC_JUMP", ".L26")]),
                 (0x54, "bnez", "a2,16 <.L23>", [("RVC_BRANCH", ".L23")]),
                 (0x56, "lui", "a5,0x0", [("HI20", ".LANCHOR1")]),
                 (0x5a, "lw", "a5,0(a5)", [("LO12_I", ".LANCHOR1")]),
                 (0x5e, "beqz", "a0,8e <.L18>", [("RVC_BRANCH", ".L18")]),
                 (0x60, "beqz", "a5,8e <.L18>", [("RVC_BRANCH", ".L18")]),
                 (0x62, "jr", "a5"),
                 (0x64, "li", "a5,1"), (0x66, "bltu", "a5,a2,16 <.L23>", [("BRANCH", ".L23")]),
                 (0x6a, "lui", "a5,0x0", [("HI20", ".LANCHOR3")]),
                 (0x6e, "slli", "a4,a2,0x2"),
                 (0x72, "mv", "a5,a5", [("LO12_I", ".LANCHOR3")]),
                 (0x76, "j", "4e <.L35>", [("RVC_JUMP", ".L35")]),
                 (0x78, "li", "a5,33"), (0x7c, "bltu", "a5,a2,16 <.L23>", [("BRANCH", ".L23")]),
                 (0x80, "lui", "a5,0x0", [("HI20", ".LANCHOR4")]),
                 (0x84, "slli", "a4,a2,0x2"),
                 (0x88, "mv", "a5,a5", [("LO12_I", ".LANCHOR4")]),
                 (0x8c, "j", "4e <.L35>", [("RVC_JUMP", ".L35")]),
                 (0x8e, "li", "a0,1"), (0x90, "ret", "")]
        labels = {0x16: ".L23", 0x22: ".L20", 0x3c: ".L21", 0x4e: ".L35", 0x54: ".L19", 0x5e: ".L26",
                  0x62: ".L28", 0x64: ".L24", 0x78: ".L22", 0x8e: ".L18"}
        # .LANCHORn hold handler pointers: entries name functions, never text labels.
        tables = {f".LANCHOR{k}": set() for k in range(5)}
        (f,) = funcs(dis(".text.ieee80211_send_action", "ieee80211_send_action", lines, labels), jump_tables=tables)
        jr = next(i for i, ins in enumerate(f.insns) if ins.off == 0x62)
        self.assertEqual(ra.classify(f, jr, f.text_labels)[0], "itail")
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["reads"]), [0, 1, 2])
        self.assertIn(3, {j for c, j, _ in t["forwards"]})
        taint = {("m.o", "ieee80211_send_action"): t}
        self.assertLessEqual(ra.derive_arity(taint, lambda n: None)[0][("m.o", "ieee80211_send_action")], 4)
        # the bug: with .LANCHOR0 taken for a jump table, .L35 follows the jr and a4 is read
        (g,) = funcs(dis(".text.ieee80211_send_action", "ieee80211_send_action", lines, labels),
                     jump_tables={".LANCHOR0": {".L35"}})
        self.assertIn(4, ra.entry_taint(g, g.text_labels)["reads"])

    def test_string_label_before_tail_call_is_not_a_switch(self):
        # libbtdm_app co_list.o r_co_list_insert_before: an assert file name (.LC0, a string,
        # no table entries) is formed @0x1a before `lw a5,76(a5); jr a5` through
        # r_modules_funcs_p @0x48. a4 is written @0x4c before its use @0x54, so with the jr
        # an indirect tail call the body reads a0..a2 and its arity is 3.
        lines = [(0x0, "addi", "sp,sp,-16"), (0x2, "sw", "s0,8(sp)"), (0x4, "sw", "s1,4(sp)"),
                 (0x6, "sw", "s2,0(sp)"), (0x8, "sw", "ra,12(sp)"), (0xa, "mv", "s1,a0"),
                 (0xc, "mv", "s2,a1"), (0xe, "mv", "s0,a2"),
                 (0x10, "bnez", "a2,2c <.L66>", [("RVC_BRANCH", ".L66")]),
                 (0x12, "lui", "a5,0x0", [("HI20", "r_plf_funcs_p")]),
                 (0x16, "lw", "a5,0(a5)", [("LO12_I", "r_plf_funcs_p")]),
                 (0x1a, "lui", "a1,0x0", [("HI20", ".LC0")]), (0x1e, "li", "a2,383"),
                 (0x22, "lw", "a5,8(a5)"), (0x24, "mv", "a1,a1", [("LO12_I", ".LC0")]),
                 (0x28, "li", "a0,0"), (0x2a, "jalr", "a5"),
                 (0x2c, "bnez", "s2,4a <.L67>", [("BRANCH", ".L67")]),
                 (0x30, "lui", "a5,0x0", [("HI20", "r_modules_funcs_p")]),
                 (0x34, "lw", "a5,0(a5)", [("LO12_I", "r_modules_funcs_p")]),
                 (0x38, "mv", "a1,s0"), (0x3a, "lw", "s0,8(sp)"), (0x3c, "lw", "ra,12(sp)"),
                 (0x3e, "lw", "s2,0(sp)"), (0x40, "lw", "a5,76(a5)"), (0x42, "mv", "a0,s1"),
                 (0x44, "lw", "s1,4(sp)"), (0x46, "addi", "sp,sp,16"), (0x48, "jr", "a5"),
                 (0x4a, "lw", "a5,0(s1)"), (0x4c, "li", "a4,0"),
                 (0x4e, "beq", "a5,s2,54 <.L69>", [("BRANCH", ".L69")]),
                 (0x52, "bnez", "a5,66 <.L70>", [("RVC_BRANCH", ".L70")]),
                 (0x54, "beqz", "a4,30 <.L74>", [("RVC_BRANCH", ".L74")]),
                 (0x56, "sw", "s0,0(a4)"), (0x58, "lw", "ra,12(sp)"), (0x5a, "sw", "a5,0(s0)"),
                 (0x5c, "lw", "s0,8(sp)"), (0x5e, "lw", "s1,4(sp)"), (0x60, "lw", "s2,0(sp)"),
                 (0x62, "addi", "sp,sp,16"), (0x64, "ret", ""),
                 (0x66, "mv", "a4,a5"), (0x68, "lw", "a5,0(a5)"),
                 (0x6a, "j", "4e <.L68>", [("RVC_JUMP", ".L68")])]
        labels = {0x2c: ".L66", 0x30: ".L74", 0x4a: ".L67", 0x4e: ".L68", 0x54: ".L69", 0x66: ".L70"}
        (f,) = funcs(dis(".text.r_co_list_insert_before", "r_co_list_insert_before", lines, labels),
                     jump_tables={".LC0": set()})
        jr = next(i for i, ins in enumerate(f.insns) if ins.off == 0x48)
        self.assertEqual(ra.classify(f, jr, f.text_labels)[0], "itail")
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["reads"]), [0, 1, 2])
        taint = {("co_list.o", "r_co_list_insert_before"): t}
        self.assertEqual(ra.derive_arity(taint, lambda n: None)[0][("co_list.o", "r_co_list_insert_before")], 3)

    def test_jump_tables_from_relocations(self):
        # A real jump table (.L9 names .L3/.L4) and a function-pointer table (.LANCHOR0).
        rel = ("RELOCATION RECORDS FOR [.rodata.sw]:\nOFFSET   TYPE              VALUE\n"
               "00000000 R_RISCV_32        .L3\n00000004 R_RISCV_32        .L4\n\n"
               "RELOCATION RECORDS FOR [.data.handlers]:\nOFFSET   TYPE              VALUE\n"
               "00000000 R_RISCV_32        send_inval\n")
        sym = ("  [ 5] .text.sw          PROGBITS        00000000 000034 000018 00  AX  0   0  2\n"
               "  [ 7] .rodata.sw        PROGBITS        00000000 00004c 000008 00   A  0   0  4\n"
               "  [ 9] .data.handlers    PROGBITS        00000000 000054 000004 00  WA  0   0  4\n"
               "     4: 00000000     0 NOTYPE  LOCAL  DEFAULT    7 .L9\n"
               "     5: 00000000     0 NOTYPE  LOCAL  DEFAULT    9 .LANCHOR0\n"
               "     6: 00000010     0 NOTYPE  LOCAL  DEFAULT    5 .L3\n")
        self.assertEqual(ra.jump_tables(rel, sym), {".L9": {".L3", ".L4"}, ".LANCHOR0": set()})

    def test_indirect_jr_without_table_is_a_tail_call(self):
        # esp_mesh_io_sem_wait: lw a5,60(a5); jr a5 through g_osi_funcs_p.
        lines = [(0, "lui", "a5,0x0", [("HI20", "g_osi_funcs_p")]), (4, "lw", "a5,0(a5)", [("LO12_I", "g_osi_funcs_p")]),
                 (8, "li", "a1,-1"), (0xa, "lw", "a5,60(a5)"), (0xc, "jr", "a5")]
        (f,) = funcs(dis(".text.w", "w", lines))
        self.assertEqual(ra.classify(f, 4, f.text_labels)[0], "itail")
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual({j for c, j, _ in t["forwards"]}, {0, 2, 3, 4, 6, 7})


# Retail libbttestmode bt_rw_le_pq.o rw_ble_pq_get_TMDA: a1 and a2 are spilled across the call
# and dereferenced after the reload (@0x16, @0x1c). coord-1 retyped a1/a2 to `void *` by hand.
TMDA = dis(".text.rw_ble_pq_get_TMDA", "rw_ble_pq_get_TMDA", [
    (0x0, "addi", "sp,sp,-32"), (0x2, "sw", "ra,28(sp)"), (0x4, "sw", "a1,12(sp)"), (0x6, "sw", "a2,8(sp)"),
    *call(0x8, "rw_le_v9_get_rxdone"),
    (0x10, "beqz", "a0,20 <.L56>", [("RVC_BRANCH", ".L56")]),
    (0x12, "lw", "a1,12(sp)"), (0x14, "lw", "a2,8(sp)"), (0x16, "lw", "a5,0(a1)"),
    (0x18, "lhu", "a4,4(a1)"), (0x1c, "sw", "a5,0(a2)"), (0x1e, "sw", "a4,4(a2)"),
    (0x20, "lw", "ra,28(sp)"), (0x22, "addi", "sp,sp,32"), (0x24, "ret", ""),
], {0x20: ".L56"})


class SpillSlotTest(unittest.TestCase):
    def taint(self, lines, labels=()):
        (f,) = funcs(dis(".text.f", "f", lines, labels))
        return ra.entry_taint(f, f.text_labels)

    def test_spilled_pointer_dereferenced_after_reload(self):
        (f,) = funcs(TMDA)
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["reads"]), [1, 2])  # the spills are the reads
        self.assertEqual(sorted(t["derefs"]), [1, 2])

    def test_slot_overwritten_before_reload_is_not_a_pointer(self):
        t = self.taint([(0, "addi", "sp,sp,-16"), (2, "sw", "a1,12(sp)"), (4, "sw", "zero,12(sp)"),
                        (6, "lw", "a5,12(sp)"), (8, "lw", "a0,0(a5)"), (0xa, "ret", "")])
        self.assertEqual(sorted(t["reads"]), [1])
        self.assertEqual(t["derefs"], set())
        # a byte store into the slot forgets it too
        t = self.taint([(2, "sw", "a1,12(sp)"), (4, "sb", "zero,13(sp)"), (6, "lw", "a5,12(sp)"),
                        (8, "lw", "a0,0(a5)"), (0xa, "ret", "")])
        self.assertEqual(t["derefs"], set())

    def test_overwrite_on_one_path_only_still_may_be_the_pointer(self):
        t = self.taint([(0, "sw", "a1,12(sp)"), (2, "beqz", "a0,8 <.L1>", [("RVC_BRANCH", ".L1")]),
                        (4, "sw", "zero,12(sp)"), (8, "lw", "a5,12(sp)"), (0xa, "lw", "a0,0(a5)"),
                        (0xc, "ret", "")], {8: ".L1"})
        self.assertEqual(sorted(t["derefs"]), [1])

    def test_other_slot_and_written_register(self):
        # a reload from a different slot carries nothing; a register written before its spill is
        # not an argument
        t = self.taint([(0, "addi", "sp,sp,-16"), (2, "sw", "a1,12(sp)"), (4, "lw", "a5,8(sp)"),
                        (6, "lw", "a0,0(a5)"), (8, "li", "a2,3"), (0xa, "sw", "a2,4(sp)"),
                        (0xc, "lw", "a4,4(sp)"), (0xe, "lw", "a0,0(a4)"), (0x10, "ret", "")])
        self.assertEqual(sorted(t["reads"]), [1])
        self.assertEqual(t["derefs"], set())

    def test_sp_adjustment_forgets_slots(self):
        t = self.taint([(0, "sw", "a1,12(sp)"), (2, "addi", "sp,sp,-16"), (4, "lw", "a5,12(sp)"),
                        (6, "lw", "a0,0(a5)"), (8, "ret", "")])
        self.assertEqual(t["derefs"], set())

    def test_escaped_stack_address_and_calls(self):
        # libbttestmode rw_le_v9_rx_phyinfo: a3 is spilled at 12(sp); &24(sp) is passed to
        # rw_byte_addr_inc, which may write 24(sp) and up but not 12(sp).
        t = self.taint([(0, "addi", "sp,sp,-48"), (2, "sw", "a3,12(sp)"), (4, "sw", "a4,28(sp)"),
                        (6, "addi", "a0,sp,24"), *call(8, "rw_byte_addr_inc"),
                        (0x10, "lw", "a3,12(sp)"), (0x12, "sw", "a2,0(a3)"),
                        (0x14, "lw", "a4,28(sp)"), (0x16, "sw", "a2,0(a4)"), (0x18, "ret", "")])
        self.assertEqual(sorted(t["derefs"]), [3])
        # without an escaped address the call leaves every slot alone
        t = self.taint([(0, "sw", "a4,28(sp)"), *call(2, "g"), (0xa, "lw", "a4,28(sp)"),
                        (0xc, "sw", "zero,0(a4)"), (0xe, "ret", "")])
        self.assertEqual(sorted(t["derefs"]), [4])

    def test_store_through_computed_address_with_escaped_frame(self):
        lines = [(0, "sw", "a1,12(sp)"), (2, "mv", "a5,sp"), (4, "sw", "zero,0(a0)"),
                 (6, "lw", "a4,12(sp)"), (8, "lw", "a0,0(a4)"), (0xa, "ret", "")]
        self.assertEqual(sorted(self.taint(lines)["derefs"]), [0])  # sp+0 escaped: a1 lost
        lines[1] = (2, "mv", "a5,s0")
        self.assertEqual(sorted(self.taint(lines)["derefs"]), [0, 1])  # no escape: a1 kept

    def test_reload_is_forwarded_to_callees(self):
        t = self.taint([(0, "sw", "a2,4(sp)"), *call(2, "g"), (0xa, "lw", "a0,4(sp)"),
                        *call(0xc, "memset"), (0x14, "ret", "")])
        self.assertIn(("memset", 0, frozenset({2})), t["forwards"])
        ptrs = ra.derive_pointers({("m.o", "f"): t})
        self.assertEqual(ptrs[("m.o", "f")], {2})


# libphy phy_tx_gain.o rom1_get_rate_fcc_index (0x0..0x1e): a2 and a3 are tables indexed by the
# channel a0 (`add a2,a2,a0; lbu -1(a2)`). a0 is a number (`addi a5,a0,-3; zext.b`).
FCC = dis(".text.rom1_get_rate_fcc_index", "rom1_get_rate_fcc_index", [
    (0x0, "addi", "a5,a0,-3"), (0x4, "add", "a2,a2,a0"), (0x6, "zext.b", "a5,a5"), (0xa, "li", "a4,8"),
    (0xc, "lbu", "a7,-1(a2)"), (0x10, "lbu", "a6,13(a2)"), (0x14, "lbu", "a2,27(a2)"),
    (0x18, "bltu", "a4,a5,26 <.L38>", [("BRANCH", ".L38")]),
    (0x1c, "add", "a3,a3,a0"), (0x1e, "lbu", "a5,-3(a3)"),
    (0x22, "sb", "a7,0(a1)"), (0x26, "ret", ""),
], {0x26: ".L38"})

# libphy phy_tx_gain.o rom2_get_tx_gain_value1 (whole body): a4, a5 and a6 are tables indexed by
# a loop counter (`add a4,a4,t1; lbu 0(a4)`, `lhu 0(a5+2i)`, `lh -2(a6+2i)`).
GAIN = dis(".text.rom2_get_tx_gain_value1", "rom2_get_tx_gain_value1", [
    (0x0, "li", "t3,0"), (0x2, "zext.b", "t1,t3"), (0x6, "bltu", "t1,a7,12 <.L59>", [("BRANCH", ".L59")]),
    (0xa, "addi", "a7,a7,-1"), (0xc, "zext.b", "t1,a7"), (0x10, "j", "22 <.L58>", [("RVC_JUMP", ".L58")]),
    (0x12, "addi", "t3,t3,1"), (0x14, "slli", "t4,t3,0x1"), (0x18, "add", "t4,t4,a6"),
    (0x1a, "lh", "t4,-2(t4)"), (0x1e, "blt", "a0,t4,2 <.L57>", [("BRANCH", ".L57")]),
    (0x22, "add", "a4,a4,t1"), (0x24, "lbu", "a4,0(a4)"), (0x28, "slli", "t1,t1,0x1"),
    (0x2a, "add", "a5,a5,t1"), (0x2c, "sb", "a4,0(a1)"), (0x30, "lhu", "a5,0(a5)"),
    (0x34, "add", "t1,t1,a6"), (0x36, "sh", "a5,0(a2)"), (0x3a, "lhu", "a5,0(t1)"),
    (0x3e, "sub", "a5,a0,a5"), (0x42, "sh", "a5,0(a3)"), (0x46, "ret", ""),
], {0x2: ".L57", 0x12: ".L59", 0x22: ".L58"})

# libphy phy_hw_freq.o freq_i2c_write_set (excerpt): the 9th argument is loaded from the
# caller's frame (`lw t6,16(sp)` @0x28 after `addi sp,sp,-16`) and indexed (`add t5,t6,t1;
# lbu 0(t5)` @0xa2). freq_i2c_data_write passes sp+88.
I2C = dis(".text.freq_i2c_write_set", "freq_i2c_write_set", [
    (0x0e, "slli", "t1,a7,0xa"), (0x20, "addi", "sp,sp,-16"), (0x26, "sw", "s0,12(sp)"),
    (0x28, "lw", "t6,16(sp)"), (0x2a, "li", "t3,0"), (0x32, "li", "t1,0"),
    (0x34, "zext.b", "t5,t1"), (0x38, "bltu", "t5,a7,a2 <.L21>", [("BRANCH", ".L21")]),
    (0x9c, "lw", "s0,12(sp)"), (0x9e, "addi", "sp,sp,16"), (0xa0, "ret", ""),
    (0xa2, "add", "t5,t6,t1"), (0xa6, "lbu", "t5,0(t5)"), (0xb4, "addi", "t1,t1,1"),
    (0xb6, "j", "34 <.L19>", [("RVC_JUMP", ".L19")]),
], {0x34: ".L19", 0xa2: ".L21"})


class IndexedBaseTest(unittest.TestCase):
    def taint(self, lines, labels=()):
        (f,) = funcs(dis(".text.f", "f", lines, labels))
        return ra.entry_taint(f, f.text_labels)

    def test_rx_chan_dc_sort_scaled_index_plus_entry_pointer(self):
        # libphy rx_chan_dc_sort: s8 = a0; s0 = 4*i; `add s0,s0,s8; lw a4,0(s0)` @0xc0
        t = self.taint([(0x1c, "mv", "s8,a0"), (0x20, "li", "s4,0"), (0xb4, "mul", "s0,s0,s10"),
                        (0xbc, "add", "s0,s0,s4"), (0xbe, "slli", "s0,s0,0x2"), (0xc0, "add", "s0,s0,s8"),
                        (0xc2, "lw", "a4,0(s0)"), (0xd2, "sw", "a5,0(s0)"), (0xd4, "ret", "")])
        self.assertEqual(sorted(t["derefs"]), [0])
        self.assertEqual(t["nullchecks"], set())

    def test_rom1_get_rate_fcc_index_channel_is_the_index(self):
        (f,) = funcs(FCC)
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["derefs"]), [1, 2, 3])  # a0 (the channel) is not a pointer
        # Without its numeric use (zext.b) a0 + a2 is ambiguous: neither becomes a pointer.
        (g,) = funcs(FCC.replace("zext.b	a5,a5", "mv	a6,a5"))
        self.assertEqual(sorted(ra.entry_taint(g, g.text_labels)["derefs"]), [1])

    def test_rom2_get_tx_gain_value1_tables(self):
        (f,) = funcs(GAIN)
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["derefs"]), [1, 2, 3, 4, 5, 6])
        self.assertNotIn(7, t["derefs"])  # a7 is the count (addi/zext.b), added to a4 only as t1
        self.assertNotIn(0, t["derefs"])

    def test_entry_value_added_to_a_known_address_is_an_index(self):
        t = self.taint([(0, "lui", "a5,0x0", [("HI20", "tab")]), (4, "addi", "a5,a5,0", [("LO12_I", "tab")]),
                        (8, "add", "a5,a5,a0"), (0xa, "lbu", "a0,0(a5)"),
                        (0xe, "addi", "a4,sp,8"), (0x10, "add", "a4,a4,a1"), (0x12, "sb", "zero,0(a4)"),
                        (0x14, "ret", "")])
        self.assertEqual(t["derefs"], set())
        self.assertEqual(sorted(t["reads"]), [0, 1])

    def test_entry_value_added_to_a_loaded_pointer_is_an_index(self):
        # libnet80211 ccmp_decap(key, mbuf, hdrlen): the frame pointer is loaded from the mbuf
        # and hdrlen a2 is added to it; a2 is an integer.
        t = self.taint([(0, "lw", "a5,4(a1)"), (2, "add", "a5,a5,a2"), (4, "lbu", "a4,3(a5)"),
                        (6, "ret", "")])
        self.assertEqual(sorted(t["derefs"]), [1])

    def test_call_clobbers_indexed_pointer(self):
        t = self.taint([(0, "add", "a5,a0,s1"), *call(2, "g"), (0xa, "lw", "a4,0(a5)"), (0xc, "ret", "")])
        self.assertEqual(t["derefs"], set())


class StackArgumentTest(unittest.TestCase):
    def test_freq_i2c_write_set_ninth_argument(self):
        (f,) = funcs(I2C)
        t = ra.entry_taint(f, f.text_labels)
        self.assertIn(8, t["reads"])
        self.assertEqual(sorted(t["derefs"]), [8])
        self.assertEqual(ra.derive_arity({("m.o", "f"): t}, lambda n: None)[0][("m.o", "f")], 9)

    def test_entry_frame_offsets_before_and_after_adjustment(self):
        lines = [(0, "lw", "a5,4(sp)"), (2, "addi", "sp,sp,-32"), (4, "lw", "a4,40(sp)"),
                 (6, "lw", "a3,8(sp)"), (8, "lw", "a2,0(a4)"), (0xa, "addi", "sp,sp,32"),
                 (0xc, "lw", "a0,12(sp)"), (0xe, "ret", "")]
        (f,) = funcs(dis(".text.f", "f", lines))
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["reads"]), [9, 10, 11])  # sp+4, sp+8 and sp+12; 8(sp) is local
        self.assertEqual(sorted(t["derefs"]), [10])

    def test_own_frame_is_not_an_argument(self):
        lines = [(0, "addi", "sp,sp,-16"), (2, "sw", "zero,12(sp)"), (4, "lw", "a5,12(sp)"),
                 (6, "lw", "a4,16(sp)"), (8, "sw", "zero,16(sp)"), (0xa, "lw", "a3,16(sp)"),
                 (0xc, "lw", "a0,0(a3)"), (0xe, "addi", "sp,sp,16"), (0x10, "ret", "")]
        (f,) = funcs(dis(".text.f", "f", lines))
        t = ra.entry_taint(f, f.text_labels)
        self.assertEqual(sorted(t["reads"]), [8])  # 16(sp) read once before the store
        self.assertEqual(t["derefs"], set())


class CallSiteTest(unittest.TestCase):
    def test_tags_at_a_call(self):
        (f,) = funcs(CALLER)
        (site,) = ra.call_sites(f, f.text_labels)
        callee, off, kind, tags = site
        self.assertEqual((callee, off, kind), ("_mesh_find_root_competitor", 0x18, "call"))
        self.assertEqual(tags["a0"], {"I"})
        self.assertEqual(tags["a1"], {"P"})
        self.assertEqual(tags["a2"], {"P"})
        self.assertEqual(tags["a3"], {"W"})
        self.assertEqual(tags["a5"], {"W"})
        self.assertEqual({a: ra.site_state(t) for a, t in tags.items() if ra.site_state(t) == "set"},
                         {f"a{i}": "set" for i in range(6)})
        self.assertEqual(ra.site_state(tags["a6"]), "maybe")  # the caller's own entry a6
        self.assertEqual(ra.site_state(tags["a6"], caller_arity=0), "unset")

    def test_temporary_that_is_read_is_not_set(self):
        lines = [(0, "lw", "a5,0(s0)"), (2, "bnez", "a5,e <.L1>", [("RVC_BRANCH", ".L1")]), (4, "li", "a0,2"),
                 *call(6, "g"), (0xe, "ret", "")]
        (f,) = funcs(dis(".text.f", "f", lines, {0xe: ".L1"}))
        (site,) = ra.call_sites(f, f.text_labels)
        self.assertEqual(ra.site_state(site[3]["a5"]), "maybe")
        self.assertEqual(ra.site_state(site[3]["a0"]), "set")

    def test_registers_after_a_call_are_unset(self):
        lines = [(0, "li", "a1,1"), *call(2, "g"), *call(0xa, "h"), (0x12, "ret", "")]
        (f,) = funcs(dis(".text.f", "f", lines))
        sites = {s[0]: s[3] for s in ra.call_sites(f, f.text_labels)}
        self.assertEqual(ra.site_state(sites["g"]["a1"]), "set")
        self.assertEqual(ra.site_state(sites["h"]["a1"]), "unset")
        self.assertEqual(sites["h"]["a0"], {"R"})


class CatalogRetailTest(unittest.TestCase):
    def rows(self, catalog, text=FIND + CALLER):
        fs = {"libmesh.a": funcs(text, "mesh_parent.o")}
        rows = audit.retail_rows("libmesh.a", fs, catalog, lambda m, fam: "libmesh.a")
        return {r["name"]: r for r in rows}

    def test_short_catalog_prototype_is_flagged(self):
        rows = self.rows({"_mesh_find_root_competitor": ("mesh_parent.o", "uint32_t", "uint32_t, uint32_t", "wave51", ())})
        r = rows["_mesh_find_root_competitor"]
        self.assertIn("short", r["findings"])
        self.assertEqual((r["needed"], r["caller_set_all"]), (6, 6))
        self.assertIn("pointer_as_int", r["findings"])
        self.assertEqual(r["pointer_as_int"], [1])  # a2 is past the two listed registers

    def test_fixed_prototype_passes(self):
        rows = self.rows({"_mesh_find_root_competitor": ("mesh_parent.o", "uint32_t",
                                                         "uint32_t, void *, void *, uint32_t, uint32_t, uint32_t", "wave51", ())})
        self.assertEqual(rows["_mesh_find_root_competitor"]["findings"], [])

    def test_mutated_prototype_is_caught(self):
        # Negative control: a correct prototype with one pointer swapped back to an integer.
        rows = self.rows({"_mesh_find_root_competitor": ("mesh_parent.o", "uint32_t",
                                                         "uint32_t, void *, uint32_t, uint32_t, uint32_t, uint32_t", "wave51", ())})
        self.assertEqual(rows["_mesh_find_root_competitor"]["pointer_as_int"], [2])

    def test_constant_passed_as_pointer(self):
        rows = self.rows({"_mesh_find_root_competitor": ("mesh_parent.o", "uint32_t",
                                                         "void *, void *, void *, uint32_t, uint32_t, uint32_t", "wave51", ())})
        r = rows["_mesh_find_root_competitor"]
        self.assertEqual(r["int_as_pointer"], [0])

    def test_forward_counts_only_when_every_caller_sets_it(self):
        tramp = dis(".text.tramp", "tramp", [(0, "auipc", "t1,0x0", [("CALL", "_mesh_find_root_competitor")]), (4, "jr", "t1")])
        one = dis(".text.c1", "c1", [(0, "li", "a0,1"), (2, "li", "a1,2"), *call(4, "tramp"), (0xc, "ret", "")])
        two = dis(".text.c2", "c2", [(0, "li", "a0,1"), *call(2, "tramp"), (0xa, "ret", "")])
        cat = {"tramp": ("mesh_parent.o", "void", "uint32_t", "wave51", ()),
               "_mesh_find_root_competitor": ("mesh_parent.o", "uint32_t", "uint32_t, void *, void *, uint32_t, uint32_t, uint32_t", "wave51", ())}
        self.assertEqual(self.rows(cat, FIND + tramp + one)["tramp"]["findings"][0], "short")
        self.assertEqual(self.rows(cat, FIND + tramp + one + two)["tramp"]["findings"][0], "forward_only")

    def test_spilled_pointers_need_pointer_types(self):
        # rw_ble_pq_get_TMDA before coord-1's hand fix (a1/a2 integers) and after it.
        catalog = lambda params: {"rw_ble_pq_get_TMDA": ("bt_rw_le_pq.o", "uint32_t", params, "wave53", ())}
        fs = {"libbttestmode.a": funcs(TMDA, "bt_rw_le_pq.o")}
        rows = lambda params: {r["name"]: r for r in audit.retail_rows(
            "libbttestmode.a", fs, catalog(params), lambda m, fam: "libbttestmode.a")}
        r = rows("uint32_t, uint32_t, uint32_t")["rw_ble_pq_get_TMDA"]
        self.assertEqual(r["pointer_as_int"], [1, 2])
        self.assertEqual(r["pointer_evidence"], {1: "deref", 2: "deref"})
        self.assertEqual(rows("void *, void *, void *")["rw_ble_pq_get_TMDA"]["findings"], [])

    def test_stack_argument_rows(self):
        fs = {"libphy.a": funcs(I2C, "phy_hw_freq.o")}
        cat = lambda params: {"freq_i2c_write_set": ("phy_hw_freq.o", "void", params, "wave43", ())}
        row = lambda params: audit.retail_rows("libphy.a", fs, cat(params), lambda m, fam: "libphy.a")[0]
        r = row(", ".join(["uint32_t"] * 8))
        self.assertEqual((r["derived"], r["findings"][0], r["needed"]), (9, "short", 9))
        self.assertEqual(r["stack_args"], [{"arg": 8, "offset": 0, "class": "pointer"}])
        self.assertEqual(r["reads"], [7])  # registers only; the stack word is in stack_args
        r = row(", ".join(["uint32_t"] * 9))
        self.assertEqual((r["findings"], r["pointer_as_int"]), (["pointer_as_int"], [8]))
        self.assertIn("sp+0", audit.markdown("libphy.a", [r], []))
        self.assertEqual(row(", ".join(["uint32_t"] * 8 + ["const uint8_t *"]))["findings"], [])

    def test_pointer_typedefs(self):
        # esp_now.h: esp_now_register_recv_cb(esp_now_recv_cb_t cb) has no `*` in its text.
        hdr = ("typedef void (*esp_now_recv_cb_t)(const esp_now_recv_info_t * esp_now_info,\n"
               "                                  const uint8_t *data, int data_len);\n"
               "typedef void (*esp_now_send_cb_t)(const esp_now_send_info_t *tx_info, esp_now_send_status_t status);\n"
               "typedef struct mesh_ctx *mesh_handle_t;\n"
               "typedef mesh_handle_t mesh_alias_t;\n"
               "typedef uint32_t esp_now_status_t; /* typedef void (*not_this)(void); */\n"
               "typedef struct { int a; } esp_now_peer_info_t;\n")
        tds = audit.pointer_typedefs(texts=[hdr])
        self.assertEqual(tds, {"esp_now_recv_cb_t", "esp_now_send_cb_t", "mesh_handle_t", "mesh_alias_t"})
        self.assertTrue(audit.is_pointer("esp_now_recv_cb_t cb", tds))
        self.assertTrue(audit.is_pointer("const uint8_t *peer_addr", tds))
        self.assertFalse(audit.is_pointer("esp_now_status_t status", tds))
        self.assertFalse(audit.is_pointer("esp_now_recv_cb_t cb"))  # the old reading

    def test_catalog_registers(self):
        self.assertEqual(audit.catalog_registers("void"), [])
        self.assertEqual(audit.catalog_registers("uint32_t, uint64_t"), ["uint32_t", None, "uint64_t", "uint64_t"])
        self.assertIsNone(audit.catalog_registers("const char *, ..."))


if __name__ == "__main__":
    unittest.main()
