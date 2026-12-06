/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a(pm.o) power-management state: g_pm (nm -S 0x248) and g_pm_cfg
 * (0x4c, initialised .data).
 *
 * Both are defined in pm_data.c as byte arrays of the retail sizes and
 * alignments. Files that include this header see the structures; unmigrated
 * files keep `extern uint8_t g_pm[584]` / `g_pm_cfg[76]`. Both name the same
 * storage. Only fields with evidence are named (noted inline); the field map
 * comes from tools/structmap.py on the retail archive. Unknown ranges stay
 * reserved_<offset>.
 */
#ifndef PP_PM_H
#define PP_PM_H

#include <stddef.h>
#include <stdint.h>

/* wifi_beacon_drop_t (esp_private/wifi_types.h). */
enum {
    WIFI_BEACON_DROP_DISABLED,
    WIFI_BEACON_DROP_AUTO,
    WIFI_BEACON_DROP_FORCED,
};

/*
 * The leading members of wifi_beacon_monitor_config_t
 * (esp_private/wifi_types.h; the ESP32-C3 has no PMU modem state fields).
 * pm_beacon_monitor_configure() copies them byte by byte.
 */
struct pm_beacon_monitor_config {
    uint8_t enable;
    uint8_t loss_timeout;
    uint8_t loss_threshold;
    uint8_t delta_intr_early;
    uint8_t delta_loss_timeout;
};

/*
 * wifi_beacon_monitor_config_t (esp_private/wifi_types.h) as the ESP32-C3
 * lays it out (no MAC_SUPPORT_PMU_MODEM_STATE fields): the argument of
 * pm_beacon_monitor_configure().
 */
struct pm_wifi_beacon_monitor_config {
    struct pm_beacon_monitor_config monitor;
    uint8_t reserved_5[3];
    uint32_t beacon_drop;   /* wifi_beacon_drop_t */
};

struct pm_cfg {
    uint8_t reserved_0[2];
    /* Set by pm_parse_beacon() when the beacon has no empty element;
       returned by pm_is_hw_beacon_filter_active() while PM is started. */
    uint8_t hw_beacon_filter;
    uint8_t reserved_3;
    /* pm_set_beacon_filter(): how long (MAC clock us) the hardware beacon
       filter may stay programmed before a nonzero call disables it. */
    uint32_t beacon_filter_timeout;
    /* TBTT wake-ahead times (us) pm_update_params() copies to
       g_pm.tbtt_ahead_time and hal_set_sta_tbtt_ahead_time(): without and
       with coexistence (_coex_status_get()). The *_default_params()
       functions set the first to 220. */
    uint32_t tbtt_ahead_time;
    uint32_t coex_tbtt_ahead_time;
    /* Written with g_pm.light_sleep_wake_ahead_time by
       ic_update_light_sleep_wake_ahead_time(); pm_attach() and
       pm_update_params() copy it there. */
    uint32_t light_sleep_wake_ahead_time;
    /* Copied to g_pm.beacon_timeout by pm_attach(). */
    uint32_t beacon_timeout;
    /* "mt_time: %d" (pm_start), passed to hal_set_rx_beacon_time(). */
    uint32_t mt_time;
    /* esp_wifi_set_keep_alive_time() (esp_private/wifi.h), in us:
       pm_set_keep_alive_time() / pm_get_keep_alive_time(). */
    uint32_t keep_alive_time;
    /* esp_wifi_set_sleep_min_active_time() (esp_private/wifi.h), in us:
       pm_set_sleep_min_active_time(). */
    uint32_t sleep_min_active_time;
    /* Copied to g_pm.sleep_delay_time by pm_attach(). */
    uint32_t sleep_delay_time;
    uint8_t reserved_28[0x34 - 0x28];
    /* pm_set_bss_max_idle(): nonzero while the AP advertises a BSS max idle
       period; pm_enable_keep_alive_timer() then arms the keep-alive timer
       bss_max_idle_margin us before the idle deadline. */
    uint8_t bss_max_idle_enable;
    uint8_t reserved_35[3];
    uint32_t bss_max_idle_margin;
    /* Written by pm_beacon_monitor_configure(), read by
       pm_beacon_monitor_init(). */
    struct pm_beacon_monitor_config beacon_monitor;
    uint8_t reserved_41[3];
    /* esp_wifi_set_sleep_wait_broadcast_data_time() (esp_private/wifi.h), in
       us: pm_set_sleep_wait_broadcast_data_time(). */
    uint32_t sleep_wait_broadcast_data_time;
    /* BSS max idle period in units of 1000 TUs (pm_enable_keep_alive_timer()
       multiplies it by 1024000 us); pm_set_bss_max_idle(). */
    uint16_t bss_max_idle_period;
    /* pm_coex_pwr_configure(), read by pm_coex_pwr_update(). */
    uint8_t coex_pwr;
    /* wifi_beacon_monitor_config_t.beacon_drop, stored as one byte by
       pm_beacon_monitor_configure(); WIFI_BEACON_DROP_* values. */
    uint8_t beacon_drop;
} __attribute__((aligned(4)));

/* g_pm.state, written only by pm_set_state(); the names follow
   pm_is_waked(), pm_is_dream() and pm_is_sleeping(). */
enum pm_state {
    PM_STATE_WAKE = 0,
    PM_STATE_DREAM = 1,
    PM_STATE_SLEEP = 2,
};

/* g_pm.disconnected_state: power management while the station is not
   connected (pm_enable_sta_disconnected_power_management(),
   pm_disconnected_start(), pm_disconnected_stop(), pm_disconnected_sleep(),
   pm_disconnected_wake()). */
enum pm_disconnected_state {
    PM_DISCONNECTED_OFF = 0,
    PM_DISCONNECTED_ENABLED = 1,
    PM_DISCONNECTED_AWAKE = 2,
    PM_DISCONNECTED_ASLEEP = 3,
};

/* The 20-byte OS timer the osi _timer_* entries take (ETSTimer layout). */
struct pm_timer {
    uint8_t opaque[20];
};

/*
 * One registered connectionless wake window: pm_register_connectionless_wake_window()
 * allocates the 8-byte node and links it into g_pm.connectionless_windows,
 * sorted by the window's leading u16 in decreasing order.
 */
struct pm_connectionless_node {
    const uint16_t *window;
    struct pm_connectionless_node *next;
};

struct pm {
    /* Set by pm_attach(), cleared by pm_deattach(), which only tears the
       timers down when it is 1. */
    uint8_t attached;
    /* enum pm_state; pm_set_state(). */
    uint8_t state;
    /* wifi_interface_t PM runs on: pm_start()'s first argument (WIFI_IF_STA
       from cnx_sta_pm). While dozing, pm_allow_tx() blocks only this
       interface. */
    uint8_t ifx;
    /* BSSID: pm_start() copies its third argument, the address of the
       joined node's macaddr (cnx_sta_pm). */
    uint8_t bssid[6];
    /* Resends of a failed wake (PM bit 0) and sleep (PM bit 1) null frame:
       pm_tx_null_data_done_process() increments them before resending and
       gives the wake null up once it exceeds 15; pm_start() clears both. */
    uint8_t wake_null_retries;
    uint8_t sleep_null_retries;
    /* "DTIM period = %u" (pm_parse_beacon); at least 1. */
    uint8_t dtim_period;
    /* Coexistence schedule period: pm_coex_pwr_update() stores
       pm_coex_schm_overall_period_get(). */
    uint8_t coex_period;
    /* The last _coex_status_get() value: pm_start() samples it and
       pm_update_params() reacts when it changes. */
    uint8_t coex_status;
    /* pm_start() returns early when it is set and sets it last;
       pm_stop() clears it. */
    uint8_t started;
    /* Set by pm_on_channel(), cleared by pm_off_channel();
       is_off_channel() returns its inverse. */
    uint8_t on_channel;
    /* Set by pm_send_probe_start(), cleared by pm_send_probe_stop(); PM
       stays awake while it is set. */
    uint8_t probing;
    /* pm_parse_beacon() logs illegal beacons only while this is clear and
       sets it once the first beacon's interval and DTIM period are taken. */
    uint8_t beacon_parsed;
    /* Set when the beacon interval, DTIM or listen interval changes
       (pm_start(), pm_parse_beacon(), pm_scale_listen_interval(),
       pm_on_probe_resp_rx()); pm_update_next_tbtt() recomputes the next TBTT
       and clears it. The hardware beacon filter stays off while it is set. */
    uint8_t tbtt_update_pending;
    /* Set at each TBTT by pm_tbtt_process(), cleared when the beacon
       arrives (pm_rx_beacon_process()). */
    uint8_t awaiting_beacon;
    /* The AP holds buffered frames for us: pm_process_tim() sets it from the
       TIM/DTIM bits and pm_rx_data_process() from the more-data bit; cleared
       once they are delivered and by pm_dream_timeout_process(). */
    uint8_t rx_buffered;
    /* pm_send_nullfunc() sets one of these for the null it queues (wake: PM
       bit 0, sleep: PM bit 1) and restores both if queuing fails;
       pm_tx_null_data_done_process() clears them when the frame completes. */
    uint8_t wake_null_pending;
    uint8_t sleep_null_pending;
    /* pm_noise_check_enable() / pm_noise_check_disable(); pm_noise_check()
       does nothing while it is clear. */
    uint8_t noise_check_enabled;
    uint8_t reserved_18[0x1a - 0x18];
    /* Inside Wi-Fi's coexistence time slice: set by
       pm_coex_customized_wifi_time_slice() and the coex schedule, cleared
       when the slice ends (pm_dream(), pm_coex_go_to_sleep()). Without PM,
       pm_tbtt_process() sets it and unblocks the TX queues. */
    uint8_t wifi_slice;
    /* A wake needed outside the Wi-Fi slice (pm_go_to_wake(),
       pm_tx_data_process(), pm_coex_go_to_sleep(),
       pm_tx_null_data_done_process()); pm_coex_tbtt_process() wakes and
       clears it. */
    uint8_t wake_deferred;
    /* Association ID: pm_start() stores its second argument, which
       cnx_sta_pm masks with 0x3fff (the 802.11 AID field); pm_stop()
       clears it. */
    uint16_t aid;
    /* TBTTs and beacons seen, bumped with g_pm_cnt.tbtt (pm_tbtt_process())
       and g_pm_cnt.beacon (pm_on_beacon_rx()); pm_noise_check() runs every
       so many TBTTs. */
    uint16_t tbtt_count;
    uint16_t beacon_count;
    /* "li: %u, scale listen interval" (pm_scale_listen_interval), in beacon
       intervals. */
    uint16_t listen_interval;
    /* wifi_ps_type_t (WIFI_PS_NONE, WIFI_PS_MIN_MODEM, WIFI_PS_MAX_MODEM):
       pm_set_sleep_type() / pm_get_sleep_type(); pm_attach() sets
       WIFI_PS_MIN_MODEM. */
    uint32_t sleep_type;
    /* WIFI_MAC_CLOCK_REG when pm_set_beacon_filter(0) last ran; measured
       against g_pm_cfg.beacon_filter_timeout. */
    uint32_t beacon_filter_time;
    /* The value last given to hal_set_sta_tbtt_ahead_time() by
       pm_update_params() (g_pm_cfg.tbtt_ahead_time or coex_tbtt_ahead_time). */
    uint32_t tbtt_ahead_time;
    /* hal_set_sta_light_sleep_wake_ahead_time() receives this plus
       tbtt_ahead_time; ic_update_light_sleep_wake_ahead_time() sets it. */
    uint32_t light_sleep_wake_ahead_time;
    /* "AP's beacon interval = %u us" (pm_parse_beacon); pm_start() sets it
       to its TU argument << 10 (default 102400). >> 10 gives TUs. */
    uint32_t beacon_interval;
    /* Active timer period (pm_enable_active_timer()); pm_attach() copies
       g_pm_cfg.sleep_min_active_time. */
    uint32_t min_active_time;
    /* "bcn_timeout: %d" (pm_start), passed to hal_set_rx_beacon_time();
       pm_attach() copies g_pm_cfg.beacon_timeout. */
    uint32_t beacon_timeout;
    /* Sleep delay timer period (pm_enable_sleep_delay_timer()); pm_attach()
       copies g_pm_cfg.sleep_delay_time. */
    uint32_t sleep_delay_time;
    /* The last _slowclk_cal_get() value (pm_update_tsf_tick_interval(),
       which reprograms the TSF timer when it changes). */
    uint32_t slowclk_cal;
    /* Zeroed by pm_attach() and pm_start(); nothing in libpp reads it. */
    uint32_t reserved_48;
    /* pm_incr_coex_active_cnt() increments it, skipping zero on wrap. */
    uint32_t coex_active_count;
    uint8_t reserved_50[0x58 - 0x50];
    /* pm_start() stores _esp_timer_get_time(); nothing in libpp reads it. */
    uint64_t reserved_58;
    /* MAC clock (WIFI_MAC_CLOCK_REG) at the last TBTT, stored by
       pm_tbtt_process() with the high word zero; cleared by pm_start(). */
    uint64_t last_tbtt_time;
    /* The last STA TSF pm_local_tsf_process() read; it sets
       tbtt_update_pending when the TSF does not increase. pm_start() and
       pm_on_probe_resp_rx() seed it with the BSS timestamp. */
    uint64_t last_tsf;
    /* _esp_timer_get_time() end of the current Wi-Fi slice, and when
       coex_slice_timer fires before it (the end less sleep_delay_time, or
       1000 us while PM is stopped): pm_coex_customized_wifi_time_slice().
       pm_dream() re-arms the timer for the time left. */
    uint64_t wifi_slice_end;
    uint64_t coex_slice_deadline;
    /* _esp_timer_get_time() at the last pm_sleep() and pm_dream(); the
       differences feed g_pm_cnt.sleept and g_pm_cnt.waket. */
    uint64_t sleep_start_time;
    uint64_t wake_start_time;
    /* _esp_timer_get_time() at pm_start(), and the sleep time accumulated
       since: "pm stop, total sleep time: %llu us / %llu us" (pm_stop). */
    uint64_t start_time;
    uint64_t total_sleep_time;
    uint8_t reserved_a0[0xb4 - 0xa0];
    /* The OS timers pm_attach() binds (callback names) and pm_deattach()
       releases. */
    struct pm_timer dream_timer;                 /* pm_dream_timeout */
    struct pm_timer active_timer;                /* pm_active_timeout */
    uint8_t reserved_dc[0xf0 - 0xdc];
    struct pm_timer coex_slice_timer;            /* pm_coex_slice_wifi_timeout */
    struct pm_timer sleep_delay_timer;           /* pm_sleep_delay_timeout */
    /* TSF of the next TBTT, computed by pm_update_params() and
       pm_update_next_tbtt(); hal_get_time_to_sta_next_tbtt() measures from
       its low word. */
    uint64_t next_tbtt;
    /* Set by pm_enable_send_wake_null_on_channel(); pm_on_channel() then
       sends a wake null and clears it. pm_start() clears it. */
    uint8_t send_wake_null_on_channel;
    /* Disconnected-sleep state: pm_disconnected_start() sets 2 (awake),
       pm_disconnected_stop() 1, pm_disconnected_wake() moves 3 (asleep,
       counted by pm_is_sleeping()) back to 2. pm_attach() clears it. */
    uint8_t disconnected_state;
    uint8_t reserved_122[0x124 - 0x122];
    /* Outstanding wake requests: pm_wake_up() increments it, pm_wake_done()
       decrements it, and the sleep paths only proceed while it is zero. */
    uint32_t wake_refs;
    struct pm_timer disconnected_sleep_delay_timer;      /* pm_disconnected_sleep_delay_timeout */
    struct pm_timer connectionless_wake_interval_timer;  /* pm_connectionless_wake_interval_timeout */
    struct pm_timer connectionless_wake_window_timer;    /* pm_connectionless_wake_window_timeout */
    /* Head of the registered wake windows, highest key first. */
    struct pm_connectionless_node *connectionless_windows;
    /* Beacon monitor state, loaded from g_pm_cfg.beacon_monitor by
       pm_beacon_monitor_init(). */
    uint8_t beacon_monitor_enable;
    uint8_t reserved_169[3];
    struct pm_timer beacon_monitor_timer;        /* pm_beacon_monitor_timeout, arg &g_pm */
    /* Also replaced by pm_beacon_offset_get_params() and reset from the
       config by pm_beacon_offset_reset(). */
    uint8_t beacon_monitor_loss_timeout;
    /* pm_beacon_monitor_timeout_process(): delta_loss_timeout times the
       beacons missed so far; cleared with the monitor state. */
    uint8_t beacon_monitor_loss_extension;
    uint8_t beacon_monitor_delta_intr_early;
    uint8_t beacon_monitor_delta_loss_timeout;
    /* Consecutive beacons the monitor has missed: compared against
       beacon_monitor_loss_threshold by pm_enable_beacon_monitor_timer(),
       cleared by pm_disable_beacon_monitor_timer(). */
    int16_t beacon_monitor_lost_count;
    /* Stored from the u8 config field; retail reads it with lh. */
    int16_t beacon_monitor_loss_threshold;
    /* pm_beacon_monitor_init() points it at the separate timer it binds to
       pm_beacon_monitor_tbtt_timeout. */
    struct pm_timer *beacon_monitor_tbtt_timer;
    /* pm_update_by_connectionless_status() sets it when it wakes for a
       connectionless window (pm_wake_up()) and clears it with
       pm_wake_done() on the next update. */
    uint8_t connectionless_awake;
    uint8_t reserved_18d;
    /* pm_connectionless_module_set_wake_interval(); pm_get_connectionless_status()
       compares window keys against it. */
    uint16_t connectionless_wake_interval;
    /* Set while connectionless_wake_interval_timer runs:
       pm_update_by_connectionless_status() arms it,
       pm_connectionless_wake_interval_timeout_process() clears it. */
    uint8_t connectionless_interval_armed;
    uint8_t reserved_191[0x194 - 0x191];
    /* Coexistence scheme status bits last given to _coex_schm_status_bit_set()
       by pm_on_coex_schm_status_config(). */
    uint32_t coex_schm_status;
    /* _esp_timer_get_time() when pm_update_by_connectionless_status()
       armed the wake interval timer, and the wake window length it chose
       (us; 0xffff when no window applies). */
    uint64_t connectionless_interval_start;
    /* _esp_timer_get_time() when the current wake-window timer is armed. */
    uint64_t connectionless_window_start;
    uint64_t connectionless_window_time;
    /* The rest of the coexistence period after wifi_slice_end, in us
       (pm_coex_schm_process(), pm_coex_recalculate_wifi_time_slice()); the
       next period starts at wifi_slice_end plus this. */
    uint64_t coex_period_rest;
    /* Set when pm_enable_sleep_delay_timer() or
       pm_enable_disconnected_sleep_delay_timer() arms its timer, cleared by
       the matching disable functions. */
    uint8_t sleep_delay_armed;
    uint8_t reserved_1b9[0x1c0 - 0x1b9];
    /* Zeroed by pm_start() and pm_stop() respectively; nothing in libpp
       reads them. */
    uint8_t reserved_1c0;
    uint8_t reserved_1c1;
    uint8_t reserved_1c2[0x1c4 - 0x1c2];
    /* Dream timer period (pm_enable_dream_timer()); pm_attach() copies
       g_pm_cfg.sleep_wait_broadcast_data_time. */
    uint32_t dream_time;
    /* pm_update_params() sets it and wakes when coexistence stops while
       power save is off (WIFI_PS_NONE); pm_on_coex_start() clears it ("Wi-Fi
       station would only keep waked when available"), as do pm_start() and
       pm_stop(). pm_on_channel() and pm_send_probe_stop() stay awake while
       it is set. */
    uint8_t wake_after_coex_stop;
    /* 1 from pm_attach() and pm_start(); pm_coex_set_reconnect_policy()
       clears it when coexistence applies its reconnect policy, and
       pm_coex_reconnect_policy() returns the inverse. */
    uint8_t reconnect_policy_clear;
    uint8_t reserved_1ca[0x1cc - 0x1ca];
    /* Calculated beacon offset in microseconds: pm_beacon_offset_get_params()
       stores it, pm_beacon_offset_check() logs it as "offset", and
       pm_get_tbtt_count() adds it to the TSF. */
    uint32_t beacon_offset;
    /* Beacon duration in microseconds: pm_set_beacon_duration() logs
       "bcnd: %lu -> %lu"; pm_beacon_offset_check() logs it as "bl". */
    uint32_t beacon_duration;
    /* pm_tbtt_quick_wake_configure(). */
    uint8_t tbtt_quick_wake;
    /* g_pm_cfg.coex_pwr while power save is on and PM is started, else 0
       (pm_coex_pwr_update()). */
    uint8_t coex_pwr_active;
    /* pm_save_tbtt_info(), from pm_get_tbtt_count() at each TBTT: the TBTT's
       index within the hardware TBTT period and that period in beacon
       intervals. pm_update_params() recomputes next_tbtt at index 0. */
    uint8_t tbtt_index;
    uint8_t tbtt_period;
    uint8_t reserved_1d8[0x1e0 - 0x1d8];
    /* Last successful keep-alive/data TX time: the TX-done paths update it
       and re-arm keep_alive_timer after 100 ms without an update. */
    uint64_t keep_alive_last_tx_time;
    /* pm_is_sending_keep_alive(). */
    uint8_t sending_keep_alive;
    uint8_t reserved_1e9[3];
    struct pm_timer keep_alive_timer;            /* pm_keep_alive_timeout */
    struct pm_timer coex_restart_timer;          /* pm_coex_restart_timeout */
    /* Beacons expected and missed: pm_beacon_add_total_counter(),
       pm_beacon_add_loss_counter(), pm_beacon_loss_info_get(), cleared by
       pm_beacon_loss_info_clean(). */
    uint32_t beacon_total_count;
    uint32_t beacon_loss_count;
    /* Set by pm_beacon_offset_get_params() when the expected beacon
       probability falls below the configured standard; with
       WIFI_BEACON_DROP_AUTO, pm_beacon_miss_exceeded_wakeup_disabled()
       returns it. */
    uint8_t beacon_drop_active;
    uint8_t reserved_21d;
    /* pm_start() clears it and nothing in libpp sets it, but the coex
       schedule (pm_coex_schm_process(), pm_coex_tbtt_process()) and
       pm_get_tx_blocks_retention_mask() treat it like a clear on_channel. */
    uint8_t reserved_21e;
    /* Nothing in libpp writes these two. When reserved_21f is set,
       pm_is_in_wifi_slice_threshold(), pm_sleep() and the coex slice code
       treat reserved_238 as a second deadline, compared with only the low
       word of the current time; pm_get_null_max_tx_time() then caps a null
       at 5000 us. */
    uint8_t reserved_21f;
    uint8_t reserved_220[0x238 - 0x220];
    uint64_t reserved_238;
    /* pm_is_force_return_home_chan(); cleared by pm_start() and
       pm_on_channel(). */
    uint8_t force_return_home_chan;
    uint8_t reserved_241[0x248 - 0x241];
};

_Static_assert(sizeof(struct pm_wifi_beacon_monitor_config) == 12, "wifi_beacon_monitor_config_t size");
_Static_assert(offsetof(struct pm_wifi_beacon_monitor_config, beacon_drop) == 8, "beacon_drop");
_Static_assert(sizeof(struct pm_cfg) == 0x4c, "g_pm_cfg size");
_Static_assert(_Alignof(struct pm_cfg) == 4, "g_pm_cfg alignment");
_Static_assert(offsetof(struct pm_cfg, hw_beacon_filter) == 0x02, "hw_beacon_filter");
_Static_assert(offsetof(struct pm_cfg, beacon_filter_timeout) == 0x04, "beacon_filter_timeout");
_Static_assert(offsetof(struct pm_cfg, tbtt_ahead_time) == 0x08, "cfg tbtt_ahead_time");
_Static_assert(offsetof(struct pm_cfg, coex_tbtt_ahead_time) == 0x0c, "coex_tbtt_ahead_time");
_Static_assert(offsetof(struct pm_cfg, light_sleep_wake_ahead_time) == 0x10, "cfg light_sleep_wake_ahead_time");
_Static_assert(offsetof(struct pm_cfg, beacon_timeout) == 0x14, "cfg beacon_timeout");
_Static_assert(offsetof(struct pm_cfg, mt_time) == 0x18, "mt_time");
_Static_assert(offsetof(struct pm_cfg, keep_alive_time) == 0x1c, "keep_alive_time");
_Static_assert(offsetof(struct pm_cfg, sleep_min_active_time) == 0x20, "sleep_min_active_time");
_Static_assert(offsetof(struct pm_cfg, sleep_delay_time) == 0x24, "cfg sleep_delay_time");
_Static_assert(offsetof(struct pm_cfg, bss_max_idle_enable) == 0x34, "bss_max_idle_enable");
_Static_assert(offsetof(struct pm_cfg, bss_max_idle_margin) == 0x38, "bss_max_idle_margin");
_Static_assert(offsetof(struct pm_cfg, beacon_monitor) == 60, "beacon_monitor");
_Static_assert(offsetof(struct pm_cfg, beacon_monitor.loss_timeout) == 61, "loss_timeout");
_Static_assert(offsetof(struct pm_cfg, beacon_monitor.loss_threshold) == 62, "loss_threshold");
_Static_assert(offsetof(struct pm_cfg, beacon_monitor.delta_intr_early) == 63, "delta_intr_early");
_Static_assert(offsetof(struct pm_cfg, beacon_monitor.delta_loss_timeout) == 64, "delta_loss_timeout");
_Static_assert(offsetof(struct pm_cfg, sleep_wait_broadcast_data_time) == 0x44, "sleep_wait_broadcast_data_time");
_Static_assert(offsetof(struct pm_cfg, bss_max_idle_period) == 0x48, "bss_max_idle_period");
_Static_assert(offsetof(struct pm_cfg, coex_pwr) == 0x4a, "coex_pwr");
_Static_assert(offsetof(struct pm_cfg, beacon_drop) == 75, "beacon_drop");

_Static_assert(sizeof(struct pm) == 0x248, "g_pm size");
_Static_assert(_Alignof(struct pm) == 8, "g_pm alignment");
_Static_assert(offsetof(struct pm, attached) == 0x0, "attached");
_Static_assert(offsetof(struct pm, state) == 0x1, "state");
_Static_assert(offsetof(struct pm, ifx) == 0x2, "ifx");
_Static_assert(offsetof(struct pm, bssid) == 0x3, "bssid");
_Static_assert(offsetof(struct pm, wake_null_retries) == 0x9, "wake_null_retries");
_Static_assert(offsetof(struct pm, sleep_null_retries) == 0xa, "sleep_null_retries");
_Static_assert(offsetof(struct pm, dtim_period) == 0xb, "dtim_period");
_Static_assert(offsetof(struct pm, coex_period) == 0xc, "coex_period");
_Static_assert(offsetof(struct pm, coex_status) == 0xd, "coex_status");
_Static_assert(offsetof(struct pm, started) == 0xe, "started");
_Static_assert(offsetof(struct pm, on_channel) == 0xf, "on_channel");
_Static_assert(offsetof(struct pm, probing) == 0x10, "probing");
_Static_assert(offsetof(struct pm, beacon_parsed) == 0x11, "beacon_parsed");
_Static_assert(offsetof(struct pm, tbtt_update_pending) == 0x12, "tbtt_update_pending");
_Static_assert(offsetof(struct pm, awaiting_beacon) == 0x13, "awaiting_beacon");
_Static_assert(offsetof(struct pm, rx_buffered) == 0x14, "rx_buffered");
_Static_assert(offsetof(struct pm, wake_null_pending) == 0x15, "wake_null_pending");
_Static_assert(offsetof(struct pm, sleep_null_pending) == 0x16, "sleep_null_pending");
_Static_assert(offsetof(struct pm, noise_check_enabled) == 0x17, "noise_check_enabled");
_Static_assert(offsetof(struct pm, wifi_slice) == 0x1a, "wifi_slice");
_Static_assert(offsetof(struct pm, wake_deferred) == 0x1b, "wake_deferred");
_Static_assert(offsetof(struct pm, aid) == 0x1c, "aid");
_Static_assert(offsetof(struct pm, tbtt_count) == 0x1e, "tbtt_count");
_Static_assert(offsetof(struct pm, beacon_count) == 0x20, "beacon_count");
_Static_assert(offsetof(struct pm, listen_interval) == 0x22, "listen_interval");
_Static_assert(offsetof(struct pm, sleep_type) == 0x24, "sleep_type");
_Static_assert(offsetof(struct pm, beacon_filter_time) == 0x28, "beacon_filter_time");
_Static_assert(offsetof(struct pm, tbtt_ahead_time) == 0x2c, "tbtt_ahead_time");
_Static_assert(offsetof(struct pm, light_sleep_wake_ahead_time) == 0x30, "light_sleep_wake_ahead_time");
_Static_assert(offsetof(struct pm, beacon_interval) == 0x34, "beacon_interval");
_Static_assert(offsetof(struct pm, min_active_time) == 0x38, "min_active_time");
_Static_assert(offsetof(struct pm, beacon_timeout) == 0x3c, "beacon_timeout");
_Static_assert(offsetof(struct pm, sleep_delay_time) == 0x40, "sleep_delay_time");
_Static_assert(offsetof(struct pm, slowclk_cal) == 0x44, "slowclk_cal");
_Static_assert(offsetof(struct pm, coex_active_count) == 0x4c, "coex_active_count");
_Static_assert(offsetof(struct pm, last_tbtt_time) == 0x60, "last_tbtt_time");
_Static_assert(offsetof(struct pm, reserved_48) == 0x48, "reserved_48");
_Static_assert(offsetof(struct pm, reserved_58) == 0x58, "reserved_58");
_Static_assert(offsetof(struct pm, last_tsf) == 0x68, "last_tsf");
_Static_assert(offsetof(struct pm, wifi_slice_end) == 0x70, "wifi_slice_end");
_Static_assert(offsetof(struct pm, coex_slice_deadline) == 0x78, "coex_slice_deadline");
_Static_assert(offsetof(struct pm, sleep_start_time) == 0x80, "sleep_start_time");
_Static_assert(offsetof(struct pm, wake_start_time) == 0x88, "wake_start_time");
_Static_assert(offsetof(struct pm, start_time) == 0x90, "start_time");
_Static_assert(offsetof(struct pm, total_sleep_time) == 0x98, "total_sleep_time");
_Static_assert(offsetof(struct pm, dream_timer) == 0xb4, "dream_timer");
_Static_assert(offsetof(struct pm, active_timer) == 0xc8, "active_timer");
_Static_assert(offsetof(struct pm, coex_slice_timer) == 0xf0, "coex_slice_timer");
_Static_assert(offsetof(struct pm, sleep_delay_timer) == 0x104, "sleep_delay_timer");
_Static_assert(offsetof(struct pm, next_tbtt) == 0x118, "next_tbtt");
_Static_assert(offsetof(struct pm, send_wake_null_on_channel) == 0x120, "send_wake_null_on_channel");
_Static_assert(offsetof(struct pm, disconnected_state) == 0x121, "disconnected_state");
_Static_assert(offsetof(struct pm, wake_refs) == 0x124, "wake_refs");
_Static_assert(offsetof(struct pm, disconnected_sleep_delay_timer) == 0x128, "disconnected_sleep_delay_timer");
_Static_assert(offsetof(struct pm, connectionless_wake_interval_timer) == 0x13c, "connectionless_wake_interval_timer");
_Static_assert(offsetof(struct pm, connectionless_wake_window_timer) == 0x150, "connectionless_wake_window_timer");
_Static_assert(offsetof(struct pm, connectionless_windows) == 0x164, "connectionless_windows");
_Static_assert(offsetof(struct pm, beacon_monitor_enable) == 0x168, "beacon_monitor_enable");
_Static_assert(offsetof(struct pm, beacon_monitor_timer) == 0x16c, "beacon_monitor_timer");
_Static_assert(offsetof(struct pm, beacon_monitor_loss_timeout) == 0x180, "beacon_monitor_loss_timeout");
_Static_assert(offsetof(struct pm, beacon_monitor_delta_intr_early) == 0x182, "beacon_monitor_delta_intr_early");
_Static_assert(offsetof(struct pm, beacon_monitor_delta_loss_timeout) == 0x183, "beacon_monitor_delta_loss_timeout");
_Static_assert(offsetof(struct pm, beacon_monitor_lost_count) == 0x184, "beacon_monitor_lost_count");
_Static_assert(offsetof(struct pm, beacon_monitor_loss_threshold) == 0x186, "beacon_monitor_loss_threshold");
_Static_assert(offsetof(struct pm, beacon_monitor_tbtt_timer) == 0x188, "beacon_monitor_tbtt_timer");
_Static_assert(offsetof(struct pm, connectionless_awake) == 0x18c, "connectionless_awake");
_Static_assert(offsetof(struct pm, connectionless_wake_interval) == 0x18e, "connectionless_wake_interval");
_Static_assert(offsetof(struct pm, connectionless_interval_armed) == 0x190, "connectionless_interval_armed");
_Static_assert(offsetof(struct pm, coex_schm_status) == 0x194, "coex_schm_status");
_Static_assert(offsetof(struct pm, connectionless_interval_start) == 0x198, "connectionless_interval_start");
_Static_assert(offsetof(struct pm, connectionless_window_start) == 0x1a0,
               "connectionless_window_start");
_Static_assert(offsetof(struct pm, connectionless_window_time) == 0x1a8, "connectionless_window_time");
_Static_assert(offsetof(struct pm, coex_period_rest) == 0x1b0, "coex_period_rest");
_Static_assert(offsetof(struct pm, sleep_delay_armed) == 0x1b8, "sleep_delay_armed");
_Static_assert(offsetof(struct pm, reserved_1c0) == 0x1c0, "reserved_1c0");
_Static_assert(offsetof(struct pm, dream_time) == 0x1c4, "dream_time");
_Static_assert(offsetof(struct pm, wake_after_coex_stop) == 0x1c8, "wake_after_coex_stop");
_Static_assert(offsetof(struct pm, reconnect_policy_clear) == 0x1c9, "reconnect_policy_clear");
_Static_assert(offsetof(struct pm, beacon_offset) == 0x1cc, "beacon_offset");
_Static_assert(offsetof(struct pm, beacon_duration) == 0x1d0, "beacon_duration");
_Static_assert(offsetof(struct pm, tbtt_quick_wake) == 0x1d4, "tbtt_quick_wake");
_Static_assert(offsetof(struct pm, coex_pwr_active) == 0x1d5, "coex_pwr_active");
_Static_assert(offsetof(struct pm, tbtt_index) == 0x1d6, "tbtt_index");
_Static_assert(offsetof(struct pm, tbtt_period) == 0x1d7, "tbtt_period");
_Static_assert(offsetof(struct pm, keep_alive_last_tx_time) == 0x1e0,
               "keep_alive_last_tx_time");
_Static_assert(offsetof(struct pm, sending_keep_alive) == 0x1e8, "sending_keep_alive");
_Static_assert(offsetof(struct pm, keep_alive_timer) == 0x1ec, "keep_alive_timer");
_Static_assert(offsetof(struct pm, coex_restart_timer) == 0x200, "coex_restart_timer");
_Static_assert(offsetof(struct pm, beacon_total_count) == 0x214, "beacon_total_count");
_Static_assert(offsetof(struct pm, beacon_loss_count) == 0x218, "beacon_loss_count");
_Static_assert(offsetof(struct pm, beacon_drop_active) == 0x21c, "beacon_drop_active");
_Static_assert(offsetof(struct pm, reserved_21e) == 0x21e, "reserved_21e");
_Static_assert(offsetof(struct pm, reserved_21f) == 0x21f, "reserved_21f");
_Static_assert(offsetof(struct pm, reserved_238) == 0x238, "reserved_238");
_Static_assert(offsetof(struct pm, force_return_home_chan) == 0x240, "force_return_home_chan");
_Static_assert(sizeof(struct pm_timer) == 20, "ETSTimer size");
_Static_assert(sizeof(struct pm_connectionless_node) == 8, "wake window node");

extern struct pm g_pm;
extern struct pm_cfg g_pm_cfg;

#endif
