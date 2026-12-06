/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/debug.h"
#include "pp/pm.h"

extern uint8_t g_mesh_is_root;
extern void **g_osi_funcs_p;
extern void **ptr_beacon_offset_funcs;

/* The original reads a word here and indexes the mesh table in place. */
extern volatile uint32_t mesh_init_ps_word __asm__("g_mesh_init_ps_type");
extern void *mesh_quick_slots[] __asm__("esp_mesh_quick_funcs");

/* Register-level declarations for calls whose a0 value is carried forward.
   A callee with no formal arguments ignores the incoming a0. */
extern uint32_t pm_disable_beacon_monitor_timer(void *);
extern uint32_t pm_coex_schm_overall_period_get(uint32_t);
extern void pm_beacon_monitor_tbtt_stop_unused(void);
extern uint32_t pm_beacon_monitor_tbtt_stop(void *);
extern uint32_t pm_local_tsf_process(uint64_t *);
extern uint32_t pm_parse_beacon(uint32_t, uint32_t, uint32_t *, uint32_t *);
extern void pm_update_next_tbtt(uint32_t, uintptr_t, uint32_t);
extern void pm_set_beacon_filter(uint32_t);
extern void hal_disable_sta_beacon_filter(void);
extern void pm_rx_beacon_process(uint32_t, uint32_t);
extern uint32_t pm_beacon_timestamp_statistic(uint32_t);

typedef uint32_t (*call_a0)(uint32_t);
typedef uint32_t (*call_a0_a1)(uint32_t, uint32_t);
typedef uint32_t (*call_a0_a1_a2)(uint32_t, uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t pm_on_beacon_rx(uint32_t rx, uint32_t beacon,
                         uint32_t beacon_arg, uint32_t filter_arg)
{
    struct {
        uint32_t word16;
        uint32_t word20;
        uint64_t local_tsf;
    } state = {0, 0, 0};

    uint32_t a0 = pm_disable_beacon_monitor_timer(&g_pm);
    a0 = ((call_a0)g_osi_funcs_p[400 / 4])(a0);
    if (a0 != 0) {
        a0 = pm_coex_schm_overall_period_get(a0);
        if (a0 != 1)
            a0 = pm_beacon_monitor_tbtt_stop(&g_pm);
    }

    if (g_mesh_is_root != 0 && mesh_init_ps_word != 0) {
        call_a0 mesh = (call_a0)mesh_quick_slots[0x94 / 4];
        if (mesh != 0)
            a0 = mesh(a0);
    }

    if (g_pm.started == 0)
        return a0;

    uint32_t tsf_result = pm_local_tsf_process(&state.local_tsf);
    uint32_t parse_result = 0;
    a0 = tsf_result;
    if (filter_arg == 0) {
        parse_result = pm_parse_beacon(beacon, beacon_arg,
                                       &state.word20, &state.word16);
        a0 = parse_result;
    }

    call_a0_a1_a2 offset_test = (call_a0_a1_a2)ptr_beacon_offset_funcs[3];
    uint32_t saved16 = state.word16;
    uint32_t saved20 = state.word20;
    uint32_t offset_result = 0;

    if (offset_test != 0)
        offset_result = offset_test(a0, saved16, saved20);

    if (offset_result != 0 && parse_result != 0) {
        pm_update_next_tbtt(rx, (uintptr_t)saved16, saved20);
    } else if (parse_result != 0 || tsf_result != 0) {
        pm_update_next_tbtt(rx, (uintptr_t)&state.local_tsf, state.word20);
    }

    if (g_pm_cfg.hw_beacon_filter != 0)
        pm_set_beacon_filter(filter_arg);
    else
        hal_disable_sta_beacon_filter();

    volatile alias_u16 *pm_count =
        (volatile alias_u16 *)&g_pm.beacon_count;
    volatile alias_u32 *rx_count =
        (volatile alias_u32 *)&g_pm_cnt.beacon;
    uint32_t process_arg = state.word20;

    *pm_count = (uint16_t)(*pm_count + 1u);
    *rx_count = *rx_count + 1u;
    pm_rx_beacon_process(process_arg, filter_arg);

    uint32_t timestamp_arg = state.word16;
    a0 = pm_beacon_timestamp_statistic(timestamp_arg);

    call_a0_a1 offset_update = (call_a0_a1)ptr_beacon_offset_funcs[11];
    if (offset_update != 0)
        a0 = offset_update(timestamp_arg, rx);

    return a0;
}
