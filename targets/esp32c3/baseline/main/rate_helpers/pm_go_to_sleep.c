/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;

extern uint32_t pm_check_state(void);
extern uint32_t pm_send_nullfunc(uint32_t sleep);

/* pm_set_state()'s a0 is the result on one path. */
extern uint32_t pm_set_state_a0(uint32_t) __asm__("pm_set_state");

typedef uint32_t (*mesh_sleep_fn)(uint32_t, uint8_t *, uint8_t *);

/* Retail loads a word from g_mesh_init_ps_type and reads the callback from
   the esp_mesh_quick_funcs table itself. */
extern volatile uint32_t mesh_init_ps_type_word
    __asm__("g_mesh_init_ps_type");
extern mesh_sleep_fn volatile mesh_quick_slots[]
    __asm__("esp_mesh_quick_funcs");

uint32_t pm_go_to_sleep(void)
{
    uint32_t result = pm_check_state();

    if (result == 0 || g_pm.state == PM_STATE_SLEEP)
        return result;

    result = pm_set_state_a0(PM_STATE_DREAM);

    if (g_mesh_is_started != 0 && g_mesh_is_root == 0 &&
        mesh_init_ps_type_word != 0) {
        mesh_sleep_fn sleep = mesh_quick_slots[0x88 / 4];
        return sleep(1, &g_pm.sleep_null_pending, &g_pm.wake_null_pending);
    }

    if (!g_pm.sleep_null_pending)
        return pm_send_nullfunc(1);

    return result;
}
