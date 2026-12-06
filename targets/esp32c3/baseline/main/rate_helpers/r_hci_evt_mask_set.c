/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t hci_env[];
extern uint8_t hci_rsvd_evt_msk[];
extern void **r_plf_funcs_p;

/* Use a distinct C identifier so the compiler retains the external call. */
extern void *hci_mask_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t r_hci_evt_mask_set(uint32_t mask_addr, uint32_t selector)
{
    switch (selector) {
    case 2:
        hci_mask_memcpy(hci_env + 8, (const void *)(uintptr_t)mask_addr, 8);
        break;

    case 3:
        hci_mask_memcpy(hci_env, (const void *)(uintptr_t)mask_addr, 8);
        for (size_t i = 0; i < 8; ++i)
            hci_env[i] |= hci_rsvd_evt_msk[i];
        break;

    case 4:
        hci_mask_memcpy(hci_env + 16, (const void *)(uintptr_t)mask_addr, 8);
        break;

    case 0:
    case 1:
        ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
             r_plf_funcs_p[3])(selector, selector, "hci.c", 1317);
        break;

    default:
        ((void (*)(uint32_t, const char *, uint32_t))
             r_plf_funcs_p[2])(0, "hci.c", 1344);
        break;
    }

    return 0;
}
