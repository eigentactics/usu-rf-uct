/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*osi_hook_t)(void);

struct osi_stop_hooks {
    uint32_t reserved[5];
    osi_hook_t enter;
    osi_hook_t leave;
};

extern const struct osi_stop_hooks *volatile r_osi_funcs_p;
extern uint8_t *lld_sync_env[];

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_sch_arb_remove(void *event, uint32_t flag);
extern void r_lld_sync_cleanup(uint32_t index, uint32_t flag);

uint32_t r_lld_sync_stop(uint32_t index)
{
    r_osi_funcs_p->enter();

    uint8_t *env = lld_sync_env[index];
    uint32_t result = 12;

    if (env != 0) {
        uint32_t handle = *(const volatile uint16_t *)(env + 74);
        volatile uint8_t *state = env + 91;
        uint32_t logged_state = *state;

        r_ble_log_internal_x1(UINT32_C(0x40050163),
                              handle | (index << 16) | (logged_state << 24));

        uint8_t current_state = *state;
        if (current_state == 0) {
            r_sch_arb_remove(env, 0);
            r_lld_sync_cleanup(index, 0);
        } else if (current_state == 1) {
            *state = 2;
        }

        result = 0;
    }

    r_osi_funcs_p->leave();
    return result;
}
