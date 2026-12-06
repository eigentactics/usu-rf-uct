/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern void *r_h4tl_eif_p;
extern int ets_printf(const char *, ...);

static uint32_t load_le32(const void *address)
{
    const unsigned char *p = address;

    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_h4tl_eif_register(void *eif)
{
    const uint32_t magic = UINT32_C(0xfadebead);
    const uint32_t version = UINT32_C(0x00010000);
    const unsigned char *header = eif;

    if (eif == 0)
        return UINT32_MAX;

    if ((int32_t)load_le32(g_bt_plf_log_level) > 3)
        ets_printf("MAGIC %08x VERSION %08x\n", magic, version);

    if (load_le32(header) != magic) {
        if ((int32_t)load_le32(g_bt_plf_log_level) > 0)
            ets_printf("H4TL EIF Magic mismatch: %08x\n", magic);
        return UINT32_MAX - 1u;
    }

    if (load_le32(header + 4) != version) {
        if ((int32_t)load_le32(g_bt_plf_log_level) > 0)
            ets_printf("H4TL EIF Version mismatch: %08x\n", version);
        return UINT32_MAX - 2u;
    }

    r_h4tl_eif_p = eif;
    return 0;
}
