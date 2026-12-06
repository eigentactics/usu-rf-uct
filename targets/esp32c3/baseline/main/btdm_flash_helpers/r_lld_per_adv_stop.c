/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef void (*osi_hook_t)(void);

struct per_adv_osi_table {
    uint32_t reserved[5];
    osi_hook_t enter_critical;
    osi_hook_t leave_critical;
};

extern const struct per_adv_osi_table *volatile r_osi_funcs_p;
extern unsigned char *lld_per_adv_env[];

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern bool r_sch_arb_remove(void *element, bool flush);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                            uint16_t length);
extern void r_ke_msg_send(void *message);
extern void r_lld_per_adv_cleanup(uint8_t activity_id);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);

_Static_assert(offsetof(struct per_adv_osi_table, enter_critical) == 20,
               "Unexpected OSI enter hook offset");
_Static_assert(offsetof(struct per_adv_osi_table, leave_critical) == 24,
               "Unexpected OSI leave hook offset");

uint8_t r_lld_per_adv_stop(uint8_t activity_id)
{
    uint8_t status = 0;

    r_osi_funcs_p->enter_critical();

    unsigned char *env = lld_per_adv_env[activity_id];
    if (env == NULL) {
        r_ble_log_internal_x1(UINT32_C(0x80040137), activity_id);
        status = 12;
    } else {
        uint32_t log_value = *(volatile uint16_t *)(env + 76);
        volatile unsigned char *state = env + 83;
        log_value |= (uint32_t)activity_id << 16;
        log_value |= (uint32_t)*state << 24;
        r_ble_log_internal_x1(UINT32_C(0x40040136), log_value);

        switch (*state) {
        case 0: {
            r_sch_arb_remove(env, false);
            unsigned char *message = r_ke_msg_alloc(520, 0, 255, 2);
            message[0] = activity_id;
            message[1] = 0;
            r_ke_msg_send(message);
            r_lld_per_adv_cleanup(activity_id);
            break;
        }

        case 1: {
            uint32_t index = *(volatile unsigned char *)(env + 82);
            uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
            *(volatile uint16_t *)(base + 32u + 90u * index) = 1;

            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);
            uint32_t value = *reg;
            *reg = value | UINT32_C(0x02000000);
            *state = 2;
            break;
        }

        default:
            break;
        }
    }

    r_osi_funcs_p->leave_critical();
    return status;
}
