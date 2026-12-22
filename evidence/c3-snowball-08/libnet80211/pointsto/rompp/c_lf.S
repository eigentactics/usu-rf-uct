# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-rompp controls: the flash side (one trivial function; the ROM bodies are the bound roots)
        .section .text.f_flash,"ax",@progbits
        .globl f_flash
        .type f_flash,@function
f_flash:
        ret
        .size f_flash, .-f_flash
