/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t (*isr_query_fn)(void);

extern unsigned char *lld_adv_env[];
extern unsigned char *r_osi_funcs_p;

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_ble_util_buf_adv_tx_free(uint16_t buffer);
extern void r_ble_util_buf_adv_tx_free_in_isr(uint16_t buffer);
extern uint32_t r_lld_adv_end(uint32_t adv_id, uint32_t arg1, uint32_t arg2);

static uint16_t load_halfword(const unsigned char *address)
{
    return *(const volatile uint16_t *)(const void *)address;
}

static void free_adv_buffer(const unsigned char *env, unsigned int offset)
{
    const unsigned char *table = r_osi_funcs_p;
    isr_query_fn in_isr =
        *(isr_query_fn const volatile *)(const void *)(table + 108);
    uint32_t isr = in_isr();
    uint16_t buffer = load_halfword(env + offset);

    if (isr != 0)
        r_ble_util_buf_adv_tx_free_in_isr(buffer);
    else
        r_ble_util_buf_adv_tx_free(buffer);
}

uint32_t r_lld_adv_end_hack(uint32_t adv_id, uint32_t arg1, uint32_t arg2)
{
    const unsigned char *env = lld_adv_env[adv_id];

    if (env != 0) {
        uint32_t state = *(const volatile unsigned char *)(env + 137);
        r_ble_log_internal_x1(UINT32_C(0x400000da),
                              adv_id | (arg1 << 8) | (arg2 << 16) |
                              (state << 24));

        uint16_t current = load_halfword(env + 36);
        if (current != 0) {
            uint16_t pending = load_halfword(env + 126);
            if (pending != 0 && pending != current) {
                uint16_t flags = load_halfword(env + 116);
                if ((flags & 0x14u) != 0x14u)
                    free_adv_buffer(env, 126);
            }
        }

        current = load_halfword(env + 38);
        if (current != 0) {
            uint16_t pending = load_halfword(env + 128);
            if (pending != 0 && pending != current) {
                uint16_t flags = load_halfword(env + 116);
                if ((flags & 0x12u) == 0x02u ||
                    (flags & 0x14u) == 0x10u)
                    free_adv_buffer(env, 128);
            }
        }
    }

    return r_lld_adv_end(adv_id, arg1, arg2);
}
