/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/wdev.h"

/* These aliases describe the register arguments at the RV32 call sites. */
extern void *key_entry_memcpy(void *, const void *, size_t)
    __asm__("memcpy");
extern void key_entry_set(int, const void *, uint8_t, void *)
    __asm__("hal_crypto_set_key_entry");
extern void key_entry_enable(uint8_t, uint8_t, uint8_t, uint8_t)
    __asm__("hal_crypto_enable");

void wDev_Insert_KeyEntry(uint8_t arg0, uint8_t arg1, uint8_t arg2,
                          const void *addr, int arg4, const void *key,
                          uint8_t arg6, uint8_t arg7, uint8_t arg8)
{
    _Alignas(4) uint8_t entry[9];

    entry[0] = arg1;
    entry[1] = arg0;
    entry[2] = arg2;
    key_entry_memcpy(entry + 3, addr, 6);
    key_entry_set(arg4, key, arg6, entry);

    if (arg1 <= 1u && arg4 > 1) {
        volatile uint32_t *word = &wDevCtrl.key_entry_mask[arg1];
        uint32_t mask = UINT32_C(1) << ((uint32_t)arg4 & 31u);
        *word = *word | mask;
    }

    key_entry_enable(entry[0], entry[1], arg7, arg8);
}
