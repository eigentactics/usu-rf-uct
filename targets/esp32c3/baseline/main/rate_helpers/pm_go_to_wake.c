/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;
extern void **g_osi_funcs_p;

typedef void (*mesh_wake_fn)(uint32_t, uint8_t *, uint8_t *);
typedef uint64_t (*time_fn)(void);

/* The RV32 code reads a full word and accesses the mesh table in place. */
extern volatile uint32_t mesh_ps_type_word __asm__("g_mesh_init_ps_type");
extern mesh_wake_fn mesh_quick_table[] __asm__("esp_mesh_quick_funcs");

extern void pm_dream(void);
extern uint32_t ppCheckTxConnTrafficIdle(uint32_t);
extern void pm_tx_null_data_done_process(uint32_t, uint32_t, uint32_t);
extern uint32_t pm_is_in_wifi_slice_threshold(uint64_t, uint32_t);
extern void pm_send_nullfunc(uint32_t);

#define PM_BYTES ((volatile uint8_t *)(void *)&g_pm)
#define PM_OFFSET(field) offsetof(struct pm, field)

uint32_t pm_go_to_wake(uint32_t mesh_wake, uint32_t force)
{
    volatile uint8_t *const pm = PM_BYTES;

    if (pm[PM_OFFSET(started)] == 0 || pm[PM_OFFSET(on_channel)] == 0)
        return 0;

    const uint8_t sending_keep_alive = pm[PM_OFFSET(sending_keep_alive)];
    if (pm[PM_OFFSET(probing)] != 0 && sending_keep_alive == 0)
        return 0;

    if (pm[PM_OFFSET(wifi_slice)] != 0) {
        if (pm[PM_OFFSET(state)] == PM_STATE_SLEEP)
            pm_dream();

        if (mesh_wake != 0 && g_mesh_is_started != 0 &&
            g_mesh_is_root == 0 && mesh_ps_type_word != 0) {
            mesh_quick_table[0x8c / 4](
                0, (uint8_t *)PM_BYTES + PM_OFFSET(sleep_null_pending),
                (uint8_t *)PM_BYTES + PM_OFFSET(wake_null_pending));
            return 2;
        }

        if (pm[PM_OFFSET(wake_null_pending)] != 0 || force != 0) {
            if (sending_keep_alive != 0) {
                pm_send_nullfunc(0);
            } else {
                pm[PM_OFFSET(wake_null_pending)] = 1;
                pm_tx_null_data_done_process(0, 1, 0);
            }
            return 2;
        }

        const uint32_t idle = ppCheckTxConnTrafficIdle(1);
        if (idle != 0) {
            pm[PM_OFFSET(wake_null_pending)] = 1;
            pm_tx_null_data_done_process(0, 1, 0);
        }

        const uint64_t now = ((time_fn)g_osi_funcs_p[264 / 4])();
        if (pm_is_in_wifi_slice_threshold(now, 5000) != 0) {
            pm_send_nullfunc(0);
            return 3;
        }

        if (idle != 0)
            return 2;
    }

    pm[PM_OFFSET(wake_deferred)] = 1;
    return 1;
}
