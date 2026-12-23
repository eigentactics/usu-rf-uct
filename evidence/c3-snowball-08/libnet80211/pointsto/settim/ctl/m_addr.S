# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# review 89's mutation control r89_addr (its mut/m_addr.S), appended to a copy of the archive by settim_check.py --controls
    .section .text.r89_addr,"ax",@progbits
    .globl r89_addr
r89_addr:
    lui  a5,%hi(ieee80211_set_tim)
    addi a5,a5,%lo(ieee80211_set_tim)
    jr   a5
