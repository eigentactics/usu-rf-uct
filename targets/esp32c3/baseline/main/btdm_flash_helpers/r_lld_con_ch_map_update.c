/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*irq_hook_t)(void);
typedef uint16_t alias_u16_t __attribute__((__may_alias__));

extern irq_hook_t const *volatile r_osi_funcs_p;
extern unsigned char *lld_con_env[];

extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_hex(uint32_t, uint32_t, const void *);

/* Use a distinct C name so the compiler emits the external memcpy call. */
extern void *channel_map_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

/*
 * The listing gives the relocation to .LC0, but not its contents.
 * If the archive's literal differs, define this macro to the extracted
 * literal for an exact match on the assertion path.
 */
#ifndef LLD_CON_CH_MAP_ASSERT_FILE
#define LLD_CON_CH_MAP_ASSERT_FILE "lld_con.c"
#endif

uint8_t r_lld_con_ch_map_update(uint32_t link_id, const void *map,
                               uint32_t instant)
{
    uint8_t status = 12;

    r_osi_funcs_p[5]();

    unsigned char *env = lld_con_env[link_id];
    if (env != NULL) {
        volatile unsigned char *pending = env + 70;
        uint8_t state = *pending;

        if (state == 0) {
            *pending = 2;
            *(volatile alias_u16_t *)(env + 68) = (uint16_t)instant;
            channel_map_memcpy(env + 52, map, 5);
            status = 0;
        } else {
            r_assert_param(state, 0, LLD_CON_CH_MAP_ASSERT_FILE, 0x10ba);
        }

        uint32_t event_counter = *(const volatile alias_u16_t *)(env + 124);
        r_ble_log_internal_x2(0x40a3011au,
                              (event_counter << 16) | instant, link_id);
        r_ble_log_internal_hex(0x40a3011bu, 5, map);
    }

    r_osi_funcs_p[6]();
    return status;
}
