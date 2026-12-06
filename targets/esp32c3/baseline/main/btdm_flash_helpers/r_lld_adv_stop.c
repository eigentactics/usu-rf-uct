/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef struct {
    uint8_t reserved[20];
    void (*enter)(void);
    void (*leave)(void);
} adv_osi_table_t;

extern const adv_osi_table_t *volatile r_osi_funcs_p;
extern uint8_t *volatile lld_adv_env[];
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_lld_adv_end_hack(uint32_t activity_id, uint32_t arg1,
                               uint32_t arg2);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);

uint32_t r_lld_adv_stop(uint32_t activity_id)
{
    uint32_t status = 12;

    r_osi_funcs_p->enter();

    volatile uint8_t *env = lld_adv_env[activity_id];
    if (env != 0) {
        uint32_t state = env[137];
        r_ble_log_internal_x1(UINT32_C(0x400000ee),
                              (state << 8) | activity_id);

        state = env[137];
        if (state == 0) {
            r_lld_adv_end_hack(activity_id, 1, 0);
        } else if (state == 1) {
            uint32_t index = env[135];
            uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
            volatile uint16_t *entry =
                (volatile uint16_t *)(base + 32u + 90u * index);
            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);

            *entry = 1;
            uint32_t value = *reg;
            *reg = (value & UINT32_C(0xfdffffff)) | UINT32_C(0x02000000);
            env[137] = 2;
        }
        status = 0;
    }

    r_osi_funcs_p->leave();
    return status;
}
