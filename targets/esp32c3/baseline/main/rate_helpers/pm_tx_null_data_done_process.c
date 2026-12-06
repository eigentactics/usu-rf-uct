/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "pp/debug.h"
#include "pp/pm.h"

/* g_ic and the OS adapter as the byte view and pointer table this body has
   always read; offsets come from the pinned layouts. */
extern uint8_t pm_null_ic[] __asm__("g_ic");
extern uint8_t g_mesh_is_started, g_mesh_is_root;
extern void **pm_null_osi __asm__("g_osi_funcs_p");
#define OSI_SLOT(field) (offsetof(struct wifi_osi_funcs, field) / sizeof(void *))

/* The object code reads a word at the first symbol and a slot directly
 * from the second symbol, without loading a table pointer first. */
extern volatile uint32_t mesh_ps_type_word __asm__("g_mesh_init_ps_type");
extern void *volatile mesh_quick_slots[] __asm__("esp_mesh_quick_funcs");

extern uint32_t pm_check_state(void);
extern uint32_t pm_dream(void);
extern uint32_t pm_offchan_execute_ready_cb(uint32_t);
extern uint32_t pm_tx_null_data_done_quick_wake_process(uint32_t);
extern uint32_t pm_is_in_wifi_slice_threshold(uint64_t, uint32_t);
extern uint32_t pm_send_nullfunc(uint32_t);
extern uint32_t ppProcessWaitingQueue(void);

extern void pm_enable_keep_alive_timer(void);
extern void pm_enable_active_timer(void);
extern void pm_enable_sleep_delay_timer(void);
extern void pm_set_state(uint32_t);
extern void pm_sleep(void);

/* Use the same variadic call ABI as wifi_log, but expose the raw a0
 * value, which the original code returns on some paths. */
extern uint32_t wifi_log_a0(unsigned, unsigned, unsigned, const char *, ...)
    __asm__("wifi_log");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*mesh_done_fn)(uint32_t, uint32_t, uint32_t);
typedef uint64_t (*osi_time_fn)(void);
typedef uint32_t (*osi_test_fn)(void);

static inline uint8_t load_byte(const volatile void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint32_t load_word(const volatile void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void store_word(volatile void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

uint32_t pm_tx_null_data_done_process(uint32_t kind, uint32_t status,
                                      uint32_t keep_alive)
{
    volatile uint8_t *const pm = (volatile uint8_t *)&g_pm;
    uint32_t a0 = kind;

    if (load_byte(&g_mesh_is_started) != 0 &&
        load_byte(&g_mesh_is_root) == 0 &&
        mesh_ps_type_word != 0) {
        if (status == 0) {
            status = 1;
        } else {
            mesh_done_fn done = (mesh_done_fn)mesh_quick_slots[33];
            a0 = done(kind, status,
                      pm[offsetof(struct pm, wake_null_retries)]);
        }
    }

    uint32_t completed = (status == 1);
    uint8_t mode = pm[offsetof(struct pm, on_channel)];
    uint8_t keep_alive_pending =
        pm[offsetof(struct pm, sending_keep_alive)];

    if (!(mode != 0 && pm[offsetof(struct pm, probing)] == 0) &&
        keep_alive_pending == 0) {
        completed = 1;
    } else if (kind == 0 &&
               pm[offsetof(struct pm, wake_null_retries)] > 15) {
        completed = 1;
    }

    if (load_byte(&g_mesh_is_started) == 0 || completed != 0) {
        a0 = pm_check_state();
        if (a0 == 0 && pm[offsetof(struct pm, started)] == 0)
            return pm_offchan_execute_ready_cb(0);
    }

    uint8_t wake_pending = pm[offsetof(struct pm, wake_null_pending)];
    if (wake_pending == 0 &&
        pm[offsetof(struct pm, sleep_null_pending)] == 0)
        return a0;

    if (completed == 0) {
        if (kind == 0) {
            if (wake_pending == 0)
                return a0;

            void **osi = pm_null_osi;
            pm[offsetof(struct pm, wake_null_pending)] = 0;
            uint64_t now = ((osi_time_fn)osi[OSI_SLOT(_esp_timer_get_time)])();

            if (pm_is_in_wifi_slice_threshold(now, 5000) != 0) {
                pm[offsetof(struct pm, wake_null_retries)] = (uint8_t)(
                    pm[offsetof(struct pm, wake_null_retries)] + 1u);
                return pm_send_nullfunc(0);
            }

            pm[offsetof(struct pm, wake_null_retries)] = 0;
            pm[offsetof(struct pm, wake_deferred)] = 1;
            return 0;
        }

        if (kind != 1 ||
            pm[offsetof(struct pm, sleep_null_pending)] == 0)
            return a0;

        uint8_t quick = pm[offsetof(struct pm, wifi_slice)];
        pm[offsetof(struct pm, sleep_null_pending)] = 0;
        if (quick != 0) {
            pm[offsetof(struct pm, sleep_null_retries)] = (uint8_t)(
                pm[offsetof(struct pm, sleep_null_retries)] + 1u);
            return pm_send_nullfunc(1);
        }

        pm[offsetof(struct pm, sleep_null_retries)] = 0;
        pm[offsetof(struct pm, wake_deferred)] = 1;
        pm_enable_sleep_delay_timer();
        return pm_offchan_execute_ready_cb(1);
    }

    if (pm[offsetof(struct pm, state)] == PM_STATE_SLEEP)
        a0 = pm_dream();

    if (pm[offsetof(struct pm, sending_keep_alive)] != 0) {
        uintptr_t station = load_word(pm_null_ic + offsetof(struct ieee80211com, sta_vif));
        if (station == 0)
            return wifi_log_a0(1, 8, 4, "pm tx null: sta not start");

        /* The joined AP's node; an AP that wants protected keep-alives
           only gets an encrypted one. */
        uintptr_t config = load_word((const volatile void *)
            (station + offsetof(struct net80211_vap, bss)));
        if (config != 0 &&
            (load_byte((const volatile void *)
                 (config + offsetof(struct net80211_node, max_idle_protected_keepalive))) == 0 ||
             keep_alive != 0)) {
            pm_enable_keep_alive_timer();
            uint64_t now = ((osi_time_fn)pm_null_osi[OSI_SLOT(_esp_timer_get_time)])();
            store_word(pm + offsetof(struct pm, keep_alive_last_tx_time),
                       (uint32_t)now);
            store_word(pm + offsetof(struct pm, keep_alive_last_tx_time) + 4,
                       (uint32_t)(now >> 32));
            pm[offsetof(struct pm, sending_keep_alive)] = 0;
            a0 = wifi_log_a0(6, 4096, 4, "%s null date to keep alive send successfully",
                             keep_alive != 0 ? "encrypted" : "unencrypted");
        }
    }

    if (kind == 0) {
        wake_pending = pm[offsetof(struct pm, wake_null_pending)];
        pm[offsetof(struct pm, wake_null_retries)] = 0;
        if (wake_pending == 0)
            return a0;

        if (pm[offsetof(struct pm, wake_after_coex_stop)] != 0)
            pm[offsetof(struct pm, wake_after_coex_stop)] = 0;

        uint8_t quick = pm[offsetof(struct pm, wifi_slice)];
        pm[offsetof(struct pm, wake_null_pending)] = 0;
        if (quick == 0) {
            pm[offsetof(struct pm, wake_deferred)] = 1;
            return a0;
        }

        a0 = pm_tx_null_data_done_quick_wake_process(status == 1);
        if (a0 == 0)
            return 0;

        pm[offsetof(struct pm, rx_buffered)] = 0;
        pm_set_state(PM_STATE_WAKE);
        pm_enable_active_timer();
        store_word(&g_pm_cnt.null0, load_word(&g_pm_cnt.null0) + 1u);
        return ppProcessWaitingQueue();
    }

    uint8_t sleep_pending = pm[offsetof(struct pm, sleep_null_pending)];
    pm[offsetof(struct pm, sleep_null_retries)] = 0;
    if (sleep_pending == 0)
        return pm_offchan_execute_ready_cb(0);

    uint8_t test_before_delay = pm[offsetof(struct pm, tbtt_quick_wake)];
    pm[offsetof(struct pm, sleep_null_pending)] = 0;

    if (test_before_delay != 0 &&
        (((osi_test_fn)pm_null_osi[OSI_SLOT(_coex_status_get)])() == 0 ||
         pm[offsetof(struct pm, wake_deferred)] == 0)) {
        pm_sleep();
    } else if (pm[offsetof(struct pm, reserved_21f)] == 0) {
        pm_enable_sleep_delay_timer();
    } else {
        uint64_t now = ((osi_time_fn)pm_null_osi[OSI_SLOT(_esp_timer_get_time)])();
        uint32_t now_hi = (uint32_t)(now >> 32);
        uint32_t deadline_hi =
            load_word(pm + offsetof(struct pm, reserved_238) + 4);

        if (now_hi < deadline_hi ||
            (now_hi == deadline_hi &&
             (uint32_t)now <
                 load_word(pm + offsetof(struct pm, reserved_238)))) {
            pm_enable_sleep_delay_timer();
        } else {
            pm_sleep();
        }
    }

    store_word(&g_pm_cnt.null1, load_word(&g_pm_cnt.null1) + 1u);
    return pm_offchan_execute_ready_cb(0);
}
