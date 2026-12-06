/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct osi_stop_callbacks {
    unsigned char reserved[20];
    void (*enter_critical)(void);
    void (*exit_critical)(void);
};

_Static_assert(offsetof(struct osi_stop_callbacks, enter_critical) == 20,
               "Unexpected OSI entry callback offset");
_Static_assert(offsetof(struct osi_stop_callbacks, exit_critical) == 24,
               "Unexpected OSI exit callback offset");

extern const struct osi_stop_callbacks *volatile r_osi_funcs_p;
extern unsigned char *volatile lld_con_env[];

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern bool r_sch_arb_remove(void *element, bool flush);
extern void r_lld_con_cleanup(uint8_t link_id, bool notify, uint8_t reason);

uint32_t r_lld_con_stop_hack(uint32_t link_id, uint32_t immediate)
{
    r_osi_funcs_p->enter_critical();

    unsigned char *env = lld_con_env[link_id];
    uint32_t log_value = link_id | (immediate << 8);
    uint32_t status = 0;

    if (env == NULL) {
        r_ble_log_internal_x1(UINT32_C(0x80030108), log_value);
        status = 12;
    } else {
        volatile unsigned char *state = env + 143;

        r_ble_log_internal_x1(UINT32_C(0x40030107),
                              log_value | ((uint32_t)*state << 16));

        unsigned char current = *state;
        if (current == 1 || (current == 0 && immediate == 0)) {
            *state = 2;
        } else if (current == 0) {
            (void)r_sch_arb_remove(env, false);
            r_lld_con_cleanup((uint8_t)link_id, true, 22);
        }
    }

    r_osi_funcs_p->exit_critical();
    return status;
}
