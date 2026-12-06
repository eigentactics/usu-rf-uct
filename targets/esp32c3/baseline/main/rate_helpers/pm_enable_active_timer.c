/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;
/* Retail reads a full word here. */
extern uint32_t g_mesh_init_ps_type;

/*
 * Void in the original, but its a0 is a result for the callers that tail-return
 * it (pm_active_timeout_process, pm_tx_data_done_process; pm_send_probe_stop via
 * pm_wake_done). Retail leaves: the disarm call's a0 when the sleep type is NONE,
 * &g_pm on the mesh power-save return (the `lui a0, %hi(g_pm)` for the arm call
 * is hoisted above the mesh test), and the arm call's a0 otherwise.
 * Found by tools/seqdiff: pm_send_probe_stop returned a different value.
 */
/* Cast through void (*)(void), which -Wcast-function-type allows. */
typedef uint32_t (*timer_disarm_a0_fn)(void *);
typedef uint32_t (*timer_arm_us_a0_fn)(void *, uint32_t, bool);

uint32_t pm_enable_active_timer(void)
{
    uint32_t a0 = ((timer_disarm_a0_fn)(void (*)(void))g_osi_funcs_p->_timer_disarm)(&g_pm.active_timer);
    if (g_pm.sleep_type == 0)   /* WIFI_PS_NONE */
        return a0;
    if (g_mesh_is_started && !g_mesh_is_root && g_mesh_init_ps_type != 0)
        return (uint32_t)(uintptr_t)&g_pm;
    return ((timer_arm_us_a0_fn)(void (*)(void))g_osi_funcs_p->_timer_arm_us)(&g_pm.active_timer, g_pm.min_active_time, false);
}
