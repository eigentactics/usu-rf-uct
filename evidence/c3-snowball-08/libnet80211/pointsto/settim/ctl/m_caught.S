# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 89's mutation control r89_caught (its mut/m_caught.S), appended to a copy of the archive by settim_check.py --controls
    .section .text.r89_caught,"ax",@progbits
    .globl r89_caught
r89_caught:
    sh   a1,38(a0)
    lw   a5,12(a0)
    ori  a5,a5,16
    sw   a5,12(a0)
    call ieee80211_set_tim
    ret
