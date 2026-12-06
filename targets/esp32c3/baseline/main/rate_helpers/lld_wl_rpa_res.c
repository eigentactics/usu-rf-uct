/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t lld_wl_res_list[12];
extern uint32_t lld_rpa_res(uint32_t, uint32_t);

/* Keep the call to the external memcpy symbol. */
extern void *lld_wl_copy(void *, const void *, size_t) __asm__("memcpy");

uint32_t lld_wl_rpa_res(uint32_t addr_arg, uint32_t type_arg)
{
    if (type_arg == 0 || addr_arg == 0)
        return 0;

    unsigned char *type = (unsigned char *)(uintptr_t)type_arg;
    unsigned char *addr = (unsigned char *)(uintptr_t)addr_arg;

    if (*type != 1 || (addr[5] & 0xc0u) != 0x40u)
        return 0;

    volatile const uint32_t *slots = lld_wl_res_list;
    for (unsigned int i = 0; i < 12; ++i) {
        uint32_t entry = slots[i];
        if (entry == 0)
            continue;

        uint32_t result = lld_rpa_res(entry + 7u, addr_arg);
        if (result == 0)
            continue;

        entry = slots[i];
        *type = *(const unsigned char *)(uintptr_t)entry;
        entry = slots[i];
        lld_wl_copy(addr, (const void *)(uintptr_t)(entry + 1u), 6u);
        return result;
    }

    return 0;
}
