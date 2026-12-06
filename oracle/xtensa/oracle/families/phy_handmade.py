# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""libphy.a bodies the automatic case search (phy_prepare.py) cannot run, with hand-written cases.

phy_get_romfunc_addr (phy_init.o): `g_phyFuns = phy_get_romfuncs();`, 30 stores of RAM override
addresses into that table, then rom_phy_param_addr(&phy_param).  The automatic draw answers phy_get_romfuncs with an integer, so every
case faults on the first table store; here the ROM getter returns a pointer to an arena table.  The
fixture's layout is phy_auto's (phy_param and the g_phyFuns pointer at fixed arena offsets); the
table the getter returns is an arena region away from them, so the stores are compared as memory.
Declaration: void phy_get_romfunc_addr(void) (ESP-IDF components/esp_phy/include/esp_private/phy.h).
"""
ARCHIVE = "libphy.a"
DATA_AT = {"phy_param": 0x2000, "g_phyFuns": 0x2400}
DATA_SIZES = {"phy_param": 0x400, "g_phyFuns": 16}
CALLEES = {"phy_get_romfuncs": "", "rom_phy_param_addr": "i"}       # the last call hands ROM the phy_param address
BUILTINS = ()


def romfunc_cases():
    # two table placements and two arena fills: the result pointer is stored to g_phyFuns, every slot store
    # lands at its own offset of the returned table
    return [dict(returns={"phy_get_romfuncs": ("ptr", 0x4000)}),
            dict(returns={"phy_get_romfuncs": ("ptr", 0x6000)}, seed=0x5A5A)]


TARGETS = {
    "phy_get_romfunc_addr": dict(
        member="phy_init.o", ret="void", params="void", cases=romfunc_cases,
        contract="Fetch the ROM's PHY function table and install the libphy RAM overrides into its slots.",
        declarations="/* result: declared void (ESP-IDF esp_private/phy.h) */",
        notes="Hand-written cases (families/phy_handmade.py): the ROM getter returns an arena table."),
}
