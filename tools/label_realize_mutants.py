# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Review 47's mutants of the path-sensitive label code, re-anchored after R-A..R-H (tools/test_label_realize_mutants.py).

(id, file, description, find, replace). Every mutant must be killed: a test of tools/test_label_realize.py
(outside NegativeControls, CandidateMutantsFail and Integration, which grade bodies), test_w5x_stub_domain.py or
test_image_load.py fails.
"""
LR = "oracle/rv32/label_realize.py"
VF = "oracle/rv32/verify.py"
MUTANTS = [
    ("M1", VF, "the stub hook reads the RET slot, not the delivered a0 (ignores scripts and feeds)",
     "            self._session.on_stub(cb, cpu.reg_read(shared.rv.UC_RISCV_REG_A0), cpu.reg_read(shared.rv.UC_RISCV_REG_RA))",
     "            self._session.on_stub(cb, int.from_bytes(bytes(cpu.mem_read(wave51_callbacks.RET_MAP.get(cb, 0x400980), 4)), \"little\"),\n"
     "                                  cpu.reg_read(shared.rv.UC_RISCV_REG_RA))"),
    ("M2", LR, "a 32-bit addi rd,rs,0 is not a copy",
     '        if f3 == 0 and (w >> 20) == 0:\n            return 4, "copy", rd, [rs1], None',
     '        if False:\n            return 4, "copy", rd, [rs1], None'),
    ("M3", LR, "a reload from a spill slot loses provenance",
     "            self._set(rd, o)", "            self._set(rd, set())"),
    ("M4", LR, "no log callees (log-only uses count)",
     'LOG_CALLEES = ("wifi_log", "mesh_printf", "osi_slot_332")', "LOG_CALLEES = ()"),
    ("M5", LR, "a1 is not used at a 64-bit return",
     "                self.used |= self._of(self.returns)", "                self.used |= self._of(self.returns[:1])"),
    ("M6", VF, "the read hook reports every load as 2 bytes",
     "            self._session.on_read(address - shared.ARENA, size,",
     "            self._session.on_read(address - shared.ARENA, 2,"),
    ("M7", LR, "calls do not clobber caller-saved provenance",
     '            if kind == "call":\n                for r in CALLER_SAVED:',
     "            if False:\n                for r in CALLER_SAVED:"),
    ("M8", LR, "a load base is not a use",
     "            self.used |= self._of([base])\n            addr = (reg(base) + imm) & 0xFFFFFFFF",
     "            addr = (reg(base) + imm) & 0xFFFFFFFF"),
    ("M9", LR, "an indirect call/jump target is not a use",
     "            if treg is not None:\n                self.used |= self._of([treg])",
     "            if False:\n                self.used |= self._of([treg])"),
    ("M10", LR, "a store base is not a use",
     "            base, value = srcs\n            self.used |= self._of([base])", "            base, value = srcs"),
    ("M11", LR, "a load result inherits the base's provenance",
     "            self._set(rd, o)", "            self._set(rd, o | self._of([base]))"),
    ("M12", LR, "the c.swsp offset drops bits 7:6",
     '        off = (((h >> 9) & 15) << 2) | (((h >> 7) & 3) << 6)\n        return "store", 0, [SP, r2], (SP, off, 4)',
     '        off = (((h >> 9) & 15) << 2)\n        return "store", 0, [SP, r2], (SP, off, 4)'),
    ("M13", LR, "the jump-within-body range extends 4 KiB past the body",
     '            if kind == "jump" and self.body[0] <= target < self.body[1]:',
     '            if kind == "jump" and self.body[0] <= target <= self.body[1] + 0x1000:'),
    ("M14", LR, "only the first ALU source is a use",
     "            self.used |= self._of(srcs)\n            self._set(rd, set())",
     "            self.used |= self._of(srcs[:1])\n            self._set(rd, set())"),
    ("M15", LR, "every store counts as a spill (arena stores are not uses)",
     "            if self._in_stack(addr):\n                o = self._of([value])",
     "            if True:\n                o = self._of([value])"),
    ("M16", LR, "a global realizes only on same-width loads at its address",
     '            if c["kind"] == "global" and overlaps(off, size, c):',
     '            if c["kind"] == "global" and off == c["at"] and size == c["width"]:'),
    ("M16b", VF, "the read hook reports the next instruction's PC",
     "            pc = cpu.reg_read(shared.rv.UC_RISCV_REG_PC)\n",
     "            pc = cpu.reg_read(shared.rv.UC_RISCV_REG_PC) + 4\n"),
    ("M17", LR, "a copy merges stale destination provenance",
     '        if kind == "copy":\n            self._set(rd, self._of(srcs))',
     '        if kind == "copy":\n            self._set(rd, self._of(srcs) | self.origins.get(rd, set()))'),
    ("M18", VF, "unrealized conditions still label the case",
     "        beyond = domain_label.case_label(beyond, realized, cond_reasons)",
     "        beyond = domain_label.case_label(beyond, realized, cond_reasons + cond_unrealized)"),
    ("RD1", "oracle/rv32/domain_label.py", "a realized condition's reason before the code load's (review 47 R-D)",
     "    return code_load or (realized_conditions[0] if realized_conditions else None)",
     "    return (realized_conditions[0] if realized_conditions else None) or code_load"),
    # R-A / R-B: the rules review 47 asked for
    ("RA1", LR, "a delivered out-of-set stub result realizes whether or not the body uses it",
     "            elif i in self.reasons and (i in self.direct or tag_of(i) in used):", "            elif i in self.reasons:"),
    ("RB1", LR, "every callee reads a0..a7 (no arity)",
     "            live = self.arity[target]", "            live = ARG_REGS"),
]
