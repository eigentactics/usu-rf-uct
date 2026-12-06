/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern void hal_mac_set_bssid(uint32_t, const uint8_t *);
#ifndef __riscv
uint32_t ic_set_bssid(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    (void)a2; (void)a3;
    hal_mac_set_bssid(a0, (const uint8_t *)(uintptr_t)a1);
    return 0;
}
#else /* __riscv */
uint32_t ic_set_bssid(uint32_t, uint32_t, uint32_t, uint32_t);

/* Preserve all incoming argument registers and leave a0 as the callee
   leaves it, despite hal_mac_set_bssid's void C declaration. */
__asm__(
    ".pushsection .text.ic_set_bssid,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl ic_set_bssid\n"
    ".type ic_set_bssid, @function\n"
    "ic_set_bssid:\n"
    "tail hal_mac_set_bssid\n"
    ".size ic_set_bssid, .-ic_set_bssid\n"
    ".popsection\n"
);
#endif /* __riscv */
