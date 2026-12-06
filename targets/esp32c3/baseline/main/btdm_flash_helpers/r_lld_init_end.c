/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void *alias_ptr __attribute__((__may_alias__));

extern void *volatile lld_init_env;

extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_sch_arb_remove(void *, uint32_t);
extern void r_sch_slice_bg_remove(uint32_t);
extern void r_ke_free(void *);
extern void *r_ke_msg_alloc(uint16_t, uint16_t, uint16_t, uint16_t);
extern void r_ke_msg_send(void *);
extern void *r_emi_get_mem_addr_by_offset(uint32_t);

void r_lld_init_end(void)
{
    for (uint32_t i = 0; i < 2; ++i) {
        unsigned char *env = lld_init_env;
        volatile unsigned char *entry =
            *(alias_ptr volatile *)(env + 4u * i);

        if (entry == 0)
            continue;

        uint32_t field82 = entry[82];
        uint32_t field80 = entry[80];
        uint32_t field49 = entry[49];
        uint32_t word36 = *(const volatile alias_u32 *)(entry + 36);

        r_ble_log_internal_x2(
            UINT32_C(0x40020123), word36,
            (field49 << 24) | (field80 << 16) | (field82 << 8) | i);

        unsigned char state = entry[49];
        if (state == 0) {
            r_sch_arb_remove((void *)entry, 0);
            r_sch_slice_bg_remove(1);

            env = lld_init_env;
            r_ke_free(*(alias_ptr volatile *)(env + 4u * i));

            env = lld_init_env;
            *(alias_ptr volatile *)(env + 4u * i) = 0;

            volatile unsigned char *flags = env + 43;
            *flags = (unsigned char)(*flags & ~(1u << i));
        } else if (state == 1) {
            uint32_t index = entry[82];
            uintptr_t base = (uintptr_t)r_emi_get_mem_addr_by_offset(1024);
            *(volatile uint16_t *)(base + 90u * index + 32u) = 1;

            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);
            uint32_t value = *reg;
            *reg = (value & UINT32_C(0xfeffffff)) | UINT32_C(0x01000000);

            entry[49] = 2;
        }
    }

    const volatile unsigned char *env = lld_init_env;
    if (env[43] != 0)
        return;

    void *msg = *(alias_ptr const volatile *)(env + 8);
    if (msg == 0) {
        msg = r_ke_msg_alloc(521, 0, 255, 56);
        env = lld_init_env;
        unsigned char value = env[44];
        volatile unsigned char *payload = msg;
        payload[1] = 0;
        payload[0] = value;
    }

    r_ke_msg_send(msg);
    r_ke_free(lld_init_env);
    lld_init_env = 0;
}
