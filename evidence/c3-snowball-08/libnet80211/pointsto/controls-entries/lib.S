# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Nine global functions; the fake ESP-IDF tree that run.sh builds names each one in a different way.
    .text
    .globl f_c3caller, f_c2rom, f_eco3, f_eco7, f_lf, f_comment, f_alias, f_rom_ov, f_rom_nov
f_c3caller: ret
f_c2rom: ret
f_eco3: ret
f_eco7: ret
f_lf: ret
f_comment: ret
f_alias: ret
f_rom_ov: ret
f_rom_nov: ret
