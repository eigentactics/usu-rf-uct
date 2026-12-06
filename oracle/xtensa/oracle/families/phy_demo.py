# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""The three libphy bodies of ../../oracle-proto/oracle_demo.py, as a regression family: the same
cases, the same pinned retail mutations and the same wrong-C mutants, graded by the production
harness.  The smoke source is the prototype's (oracle-proto/demo/cand_*.c)."""
from ..layout import M32, PROTO

ARCHIVE = "libphy.a"
# The prototype's layout: phy_param and the g_phyFuns pointer and table at fixed arena offsets.
DATA_AT = {"phy_param": 0x2000, "g_phyFuns": 0x2400}
DATA_SIZES = {"phy_param": 0x400, "g_phyFuns": 16}
TABLES = {"g_phyFuns": dict(slots=0x200, prefix="phyfun_slot", at=0x2800)}
CALLEES = {"phy_printf": "s", "ets_delay_us": "i", "phyfun_slot_0x1c0": "i", "phyfun_slot_0x1cc": "p8",
           "phyfun_slot_0x1b0": "", "phyfun_slot_0x1b4": "", "phy_freq_module_resetn": "",
           "phy_i2c_enter_critical": "", "phy_i2c_exit_critical": "", "phy_force_rx_gain_trig": ""}
BUSY, IDLE = 0x80000001, 0x00000001


def wait_cases():
    out = []
    for start in (0x1000, 0xFFFFFE00):                       # the second start makes the timer wrap
        out.append(dict(reads={0x60035000: [start], 0x6000E168: [IDLE]}))
        for deltas in ([10], [10, 20, 30], [400, 800, 1000, 1001], [1000, 1000, 1000], [1001], [999, 1000, 5000]):
            polls = [BUSY] * len(deltas) + [IDLE]
            out.append(dict(reads={0x60035000: [start] + [(start + d) & M32 for d in deltas], 0x6000E168: polls}))
    return out


def i2c_cases():
    out = []
    for first0 in (0, 1 << 25, 0xFDFFFFFF, 0xFFFFFFFF, 1 << 24):
        for first1 in (0, 1 << 25, 0x01000000):
            for polls in (0, 1, 3):
                out.append(dict(reads={0x6000E000: [first0] + [1 << 25] * polls + [0x40], 0x6000E004: [first1] + [0x0200FF00] * polls + [0]}))
    return out


def sat_cases():
    field = lambda v: (v & 0x7F) << 12 | 0xABC00F3F
    out = [dict(reads={0x6001C08C: [field(100)]}), dict(reads={0x6001C08C: [field(0)]}),
           dict(reads={0x6001C08C: [field(70)]}), dict(reads={0x6001C08C: [field(69)] + [field(70)]}),
           dict(reads={0x6001C08C: [field(127)] * 99 + [field(3)]}), dict(reads={0x6001C08C: [field(127)] * 100 + [field(3)]}),
           dict(reads={0x6001C08C: [field(90 - i) for i in range(100)]})]
    for case in list(out):
        out.append(dict(case, seed=77, memory={"phy_param+0x2da": b"\x00"}))
    return out


NOTE = "The source is the phase 0 prototype's (oracle-proto/demo), regraded here as the regression check."
TARGETS = {
    "wait_freq_set_busy": dict(
        member="phy_hw_freq.o", ret="uint32_t", params="void", cases=wait_cases,
        contract="Poll the frequency-set busy flag against the MAC timer; reset and log after 1000 ticks.",
        mutation=(0x10, "c2a3e8", "c2a3e9"),          # movi a12, 1000 -> 1001
        smoke=PROTO / "demo/cand_wait_freq_set_busy.c", notes=NOTE),
    "ram_i2c_master_reset": dict(
        member="phy_basic.o", ret="void", params="void", cases=i2c_cases,
        contract="Reset both I2C masters inside the critical section, polling bit 25 until clear.",
        mutation=(0x11, "97f910", "87f910"),          # bbsi a9, 25 -> bbsi a9, 24
        smoke=PROTO / "demo/cand_ram_i2c_master_reset.c", notes=NOTE),
    "phy_check_rx_sat": dict(
        member="phy_rx_cal.o", ret="void", params="void", cases=sat_cases,
        contract="Force the RX gain table, poll the saturation field 100 times, flag phy_param[0x2da].",
        mutation=(0x53, "c2a045", "c2a044"),          # movi a12, 69 -> 68
        smoke=PROTO / "demo/cand_phy_check_rx_sat.c", notes=NOTE),
}

# Wrong-C mutants (label -> (old, new) or a tuple of such edits), verbatim from oracle_demo.py.
MUTANTS = {
    "wait_freq_set_busy": {
        "timeout >= 1000": ("- start > 1000", "- start >= 1000"),
        "timer read before busy flag": ("while ((int32_t)REG(0x6000e168) < 0) {\n        waited = 1;\n        if (REG(0x60035000) - start > 1000) {",
                                        "for (;;) {\n        uint32_t now = REG(0x60035000);\n        if ((int32_t)REG(0x6000e168) >= 0) break;\n        waited = 1;\n        if (now - start > 1000) {"),
        "printf before reset": ("phy_freq_module_resetn();\n            phy_printf(\"phy wait timeout\\n\");", "phy_printf(\"phy wait timeout\\n\");\n            phy_freq_module_resetn();"),
        "wrong format text": ("phy wait timeout\\n", "phy wait timeout"),
        "naked ret (S3 port bug class)": ("uint32_t wait_freq_set_busy(void)\n{", "__attribute__((naked)) uint32_t wait_freq_set_busy(void)\n{\n    __asm__(\"movi a2, 0\\nret\");\n}\nuint32_t unused_body(void)\n{")},
    "ram_i2c_master_reset": {
        "wrong register (e008 for e004)": ("reset_one(0x6000e004)", "reset_one(0x6000e008)"),
        "store after exit_critical": ("    reset_one(0x6000e004);\n    phy_i2c_exit_critical();", "    phy_i2c_exit_critical();\n    reset_one(0x6000e004);"),
        "pulse (extra store, same final value)": ("REG(address) = 1u << 26;", "REG(address) = 0; REG(address) = 1u << 26;"),
        "no poll": ("while (REG(address) & (1u << 25)) {\n        }", ""),
        "tests bit 24": ("if (REG(address) & (1u << 25))", "if (REG(address) & (1u << 24))")},
    "phy_check_rx_sat": {
        "threshold < 69": ("<= 69", "< 69"), "99 polls": ("i < 100", "i < 99"),
        "wrong gain table": ("{0x100, 0x100, 0x100, 0x100}", "{0x100, 0x100, 0x100, 0x101}"),
        "flag at 0x2db": ("phy_param[0x2da]", "phy_param[0x2db]"),
        "delay 50": ("ets_delay_us(5)", "ets_delay_us(50)"),
        "keeps data below its stack pointer": ("    phy_force_rx_gain_trig();",
            "    __asm__ volatile(\"movi a15, 1\\n addi a14, a1, -12\\n s32i a15, a14, 0\" ::: \"a14\", \"a15\", \"memory\");\n"
            "    phy_force_rx_gain_trig();\n"
            "    uint32_t stash;\n"
            "    __asm__ volatile(\"addi a14, a1, -12\\n l32i %0, a14, 0\" : \"=r\"(stash) :: \"a14\", \"memory\");\n"
            "    if (stash != 1) phy_param[0x2db] ^= 1;"),
        "same bytes through an unaligned store": ("        phy_param[0x2da] = 1;",
            "        { volatile uint8_t *p = &phy_param[0x2d9]; uint32_t t;\n"
            "          __asm__ volatile(\"l16ui %0, %1, 0\\n extui %0, %0, 0, 8\\n movi a15, 256\\n or %0, %0, a15\\n s16i %0, %1, 0\"\n"
            "                           : \"=&r\"(t) : \"r\"(p) : \"a15\", \"memory\"); }"),
        "slot 0x1b4 moved before the polls": (("    for (int i = 0;", "    SLOT(0x1b4, void (*)(void))();\n    for (int i = 0;"),
                                               ("    }\n    SLOT(0x1b4, void (*)(void))();", "    }"))},
}
