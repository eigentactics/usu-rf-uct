/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/debug.h"
#include "pp/pm.h"

extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;
extern void **g_osi_funcs_p;

/* These relocations address a word and a table slot directly. */
extern volatile uint32_t mesh_init_ps_word __asm__("g_mesh_init_ps_type");
extern void *volatile mesh_quick_slots[] __asm__("esp_mesh_quick_funcs");

extern uint32_t pm_check_state(void);
extern uint32_t pm_is_in_wifi_slice_threshold(uint64_t now, uint32_t threshold);
extern void pm_disconnected_wake(void);
extern void pm_coex_schm_process_restart(void);
extern uint32_t pm_go_to_wake(uint32_t, uint32_t);
extern void pm_incr_coex_active_cnt(void);
extern void pm_dream(void);
extern void pm_enable_active_timer(void);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint32_t load_word(const uint8_t *p)
{
    return *(const volatile alias_u32 *)p;
}

static void store_word(uint8_t *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

static uint32_t load_byte(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static void set_slice_duration(uint32_t duration)
{
    ((void (*)(uint32_t, uint32_t, uint32_t))g_osi_funcs_p[102])(
        1u, 0u, duration);
}

uint32_t pm_tx_data_process(uint32_t interface, uint32_t tx)
{
    uint8_t result = 0;
    uint32_t mesh_started = load_byte(&g_mesh_is_started);

    if (mesh_started && !load_byte(&g_mesh_is_root) && mesh_init_ps_word) {
        ((void (*)(uint8_t *, uint32_t))mesh_quick_slots[32])(&result, tx);
        return result;
    }

    if (load_byte((const uint8_t *)&g_pm + offsetof(struct pm, ifx)) !=
        interface)
        return 0;

    uint32_t checked_state = pm_check_state();
    if (mesh_started && !checked_state)
        return 0;

    if (!load_byte((const uint8_t *)&g_pm + offsetof(struct pm, started))) {
        uint64_t now = ((uint64_t (*)(void))g_osi_funcs_p[66])();
        uint32_t in_slice = pm_is_in_wifi_slice_threshold(now, 5000u);
        uint32_t end_lo = load_word((const uint8_t *)&g_pm +
                                    offsetof(struct pm, wifi_slice_end));
        uint32_t end_hi = load_word((const uint8_t *)&g_pm +
                                    offsetof(struct pm, wifi_slice_end) + 4);
        uint64_t end = ((uint64_t)end_hi << 32) | end_lo;

        if (in_slice) {
            if (now < end)
                set_slice_duration(end_lo - (uint32_t)now);
            pm_disconnected_wake();
        } else {
            uint32_t extension_lo = load_word((const uint8_t *)&g_pm +
                                              offsetof(struct pm, coex_period_rest));
            uint32_t extension_hi = load_word((const uint8_t *)&g_pm +
                                              offsetof(struct pm, coex_period_rest) + 4);
            end += ((uint64_t)extension_hi << 32) | extension_lo;

            if (now < end) {
                ((void (*)(void *))g_osi_funcs_p[57])(&g_pm.coex_restart_timer);
                ((void (*)(void *, uint32_t, uint32_t))g_osi_funcs_p[60])(
                    &g_pm.coex_restart_timer,
                    (uint32_t)end - (uint32_t)now, 0u);
            } else {
                pm_coex_schm_process_restart();
            }
        }
        return 0;
    }

    uint32_t mode = load_byte((const uint8_t *)&g_pm +
                              offsetof(struct pm, state));
    if (mode == PM_STATE_DREAM || mode == PM_STATE_SLEEP) {
        uint64_t now = ((uint64_t (*)(void))g_osi_funcs_p[66])();
        uint32_t in_slice = pm_is_in_wifi_slice_threshold(now, 5000u);

        if (in_slice) {
            uint32_t end_hi = load_word((const uint8_t *)&g_pm +
                                        offsetof(struct pm, wifi_slice_end) + 4);
            uint32_t end_lo = load_word((const uint8_t *)&g_pm +
                                        offsetof(struct pm, wifi_slice_end));
            uint64_t end = ((uint64_t)end_hi << 32) | end_lo;

            if (now < end &&
                load_byte((const uint8_t *)&g_pm +
                          offsetof(struct pm, on_channel)))
                set_slice_duration(end_lo - (uint32_t)now);

            if (mode == PM_STATE_SLEEP)
                pm_dream();

            if (tx && pm_go_to_wake(0u, 1u) <= 1u)
                result = 1;
        } else if (tx) {
            *((volatile uint8_t *)&g_pm + offsetof(struct pm, wake_deferred)) = 1;
            result = 1;
        }

        if (mode == PM_STATE_SLEEP)
            store_word((uint8_t *)&g_pm_cnt.txwake,
                       load_word((const uint8_t *)&g_pm_cnt.txwake) + 1u);
    } else if (mode == PM_STATE_WAKE && tx &&
               load_word((const uint8_t *)&g_pm +
                         offsetof(struct pm, sleep_type))) {
        pm_enable_active_timer();
    }

    if (tx)
        pm_incr_coex_active_cnt();

    return result;
}
