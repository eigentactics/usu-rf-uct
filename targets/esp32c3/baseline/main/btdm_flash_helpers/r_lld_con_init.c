/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern unsigned char lld_con_env[];
extern void r_ble_log_internal_x0(uint32_t address);
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_lld_con_cleanup(uint8_t index, uint8_t flag, uint8_t reason);

/* Preserve the external call even when the compiler can inline memset. */
extern void *lld_con_memset(void *dest, int value, size_t size)
    __asm__("memset");

typedef uint32_t env_word_t __attribute__((__may_alias__));

uintptr_t r_lld_con_init(uintptr_t mode)
{
    if (mode == 2u) {
        r_ble_log_internal_x0(UINT32_C(0x60030120));
        const unsigned char *opts = r_sdk_config_get_opts();
        int index = (uint8_t)(opts[13] - 1);

        /* The initial index is sign-extended from its low byte. */
        if (index >= 128)
            index -= 256;

        for (; index >= 0; --index) {
            const volatile env_word_t *slot =
                (const volatile env_word_t *)(lld_con_env + 4u * (unsigned)index);
            if (*slot != 0)
                r_lld_con_cleanup((uint8_t)index, 0, 22);
        }
    } else if (mode != 1u) {
        return mode;
    }

    return (uintptr_t)lld_con_memset(lld_con_env, 0, 40);
}
