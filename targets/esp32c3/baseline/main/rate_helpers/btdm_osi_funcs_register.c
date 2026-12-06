/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern void **r_osi_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint32_t osi_word_t __attribute__((__may_alias__));

static uint32_t osi_load_word(const void *p)
{
    return *(const volatile osi_word_t *)p;
}

uint32_t btdm_osi_funcs_register(void *funcs)
{
    const unsigned int magic = 0xfadebeadu;
    const unsigned int version = 0x0001000bu;
    const unsigned char *table = funcs;

    if (!funcs)
        return UINT32_MAX;

    if ((int32_t)osi_load_word(g_bt_plf_log_level) > 3)
        ets_printf("MAGIC %08x VERSION %08x\n", magic, version);

    if (osi_load_word(table) != magic) {
        if ((int32_t)osi_load_word(g_bt_plf_log_level) > 0)
            ets_printf("OSI Magic mismatch: %08x\n", magic);
        return UINT32_MAX - 1u;
    }

    if (osi_load_word(table + 4) != version) {
        if ((int32_t)osi_load_word(g_bt_plf_log_level) > 0)
            ets_printf("OSI Version mismatch: %08x\n", version);
        return UINT32_MAX - 2u;
    }

    r_osi_funcs_p = funcs;
    return 0;
}
