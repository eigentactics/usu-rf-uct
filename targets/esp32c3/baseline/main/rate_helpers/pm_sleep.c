/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/debug.h"
#include "pp/pm.h"

/* g_pm_cnt (struct pm_ps_statis) as the unsized byte view this body has
   always used. */
extern uint8_t pm_sleep_cnt[] __asm__("g_pm_cnt");
extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;
extern uint8_t g_mesh_init_ps_type;
extern void **pm_sleep_osi __asm__("g_osi_funcs_p");

extern uint32_t ppCheckTxQIdle(uint32_t);
extern uint32_t ppCheckTxIdle(uint32_t);
extern void hal_clear_rx_beacon_pti(void);
extern void wifi_rf_phy_disable(uint32_t);
extern int32_t esp_wifi_get_mode(uint32_t *);
extern uint32_t pm_set_state(uint32_t);

static inline uint8_t load_byte(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint32_t load_word(const void *p)
{
    uint32_t value;
    /* Also used for the word load at the byte-declared mesh symbol. */
#ifndef __riscv
    value = *(const volatile uint32_t *)p;
#else /* __riscv */
    __asm__ volatile ("lw %0, 0(%1)" : "=r"(value) : "r"(p) : "memory");
#endif /* __riscv */
    return value;
}

static inline void store_word(void *p, uint32_t value)
{
#ifndef __riscv
    *(volatile uint32_t *)p = value;
#else /* __riscv */
    __asm__ volatile ("sw %1, 0(%0)" : : "r"(p), "r"(value) : "memory");
#endif /* __riscv */
}

static inline int mesh_ps_active(uint8_t started)
{
    return started && !load_byte(&g_mesh_is_root) &&
           load_word(&g_mesh_init_ps_type) != 0;
}

static inline void **osi_table(void)
{
    return *(void **volatile *)&pm_sleep_osi;
}

static inline void *osi_entry(void **table, unsigned byte_offset)
{
    return ((void *volatile *)table)[byte_offset / 4];
}

typedef uint32_t (*osi_query_fn)(void);
typedef uint64_t (*osi_time_fn)(void);
typedef void (*osi_control_fn)(uint32_t);
typedef void (*osi_object_fn)(void *);

#define PM_BYTES ((uint8_t *)(void *)&g_pm)
#define PM_OFFSET(field) offsetof(struct pm, field)
#define OSI_OFFSET(field) offsetof(struct wifi_osi_funcs, field)
#define CNT_OFFSET(field) offsetof(struct pm_ps_statis, field)

static uint32_t pm_sleep_impl(uint32_t a0)
    __asm__("pm_sleep_impl") __attribute__((used, noinline));

static uint32_t pm_sleep_impl(uint32_t a0)
{
    uint8_t started = load_byte(&g_mesh_is_started);
    uint8_t enabled = load_byte(PM_BYTES + PM_OFFSET(beacon_parsed));
    int mesh = mesh_ps_active(started);

    if (!enabled ||
        (!mesh && load_byte(PM_BYTES + PM_OFFSET(awaiting_beacon))) ||
        load_byte(PM_BYTES + PM_OFFSET(rx_buffered)) ||
        load_byte(PM_BYTES + PM_OFFSET(wake_null_pending)) ||
        load_byte(PM_BYTES + PM_OFFSET(sleep_null_pending)) ||
        !load_byte(PM_BYTES + PM_OFFSET(on_channel)) ||
        (!mesh && load_byte(PM_BYTES + PM_OFFSET(probing))) ||
        load_word(PM_BYTES + PM_OFFSET(wake_refs)))
        return a0;

    a0 = mesh ? ppCheckTxQIdle(1) : ppCheckTxIdle(1);
    if (a0 != 0) {
        a0 = ((osi_query_fn)osi_entry(osi_table(), OSI_OFFSET(_coex_status_get)))();
        if (a0 == 0)
            return a0;

        uint8_t flags = load_byte(PM_BYTES + PM_OFFSET(wifi_slice));
        if (mesh) {
            if (flags & 1u)
                return a0;
        } else if (flags != 0) {
            if (!load_byte(PM_BYTES + PM_OFFSET(reserved_21f)))
                return a0;

            uint64_t now = ((osi_time_fn)osi_entry(osi_table(), OSI_OFFSET(_esp_timer_get_time)))();
            a0 = (uint32_t)now;
            uint32_t now_hi = (uint32_t)(now >> 32);
            uint32_t deadline_hi =
                load_word(PM_BYTES + PM_OFFSET(reserved_238) + 4u);
            if (now_hi < deadline_hi ||
                (now_hi == deadline_hi &&
                 a0 < load_word(PM_BYTES + PM_OFFSET(reserved_238))))
                return a0;
        }
    }

    uint64_t now = ((osi_time_fn)osi_entry(osi_table(), OSI_OFFSET(_esp_timer_get_time)))();
    void **table = osi_table();
    store_word(PM_BYTES + PM_OFFSET(sleep_start_time) + 4u,
               (uint32_t)(now >> 32));
    store_word(PM_BYTES + PM_OFFSET(sleep_start_time), (uint32_t)now);

    ((osi_control_fn)osi_entry(table, OSI_OFFSET(_coex_wifi_release)))(1);
    ((osi_control_fn)osi_entry(osi_table(), OSI_OFFSET(_coex_wifi_release)))(2);
    ((osi_control_fn)osi_entry(osi_table(), OSI_OFFSET(_coex_wifi_release)))(38);
    ((osi_control_fn)osi_entry(osi_table(), OSI_OFFSET(_coex_wifi_release)))(0);
    hal_clear_rx_beacon_pti();

    if (load_byte(PM_BYTES + PM_OFFSET(coex_pwr_active)) &&
        ((osi_query_fn)osi_entry(osi_table(), OSI_OFFSET(_coex_status_get)))() != 0)
        ((osi_object_fn)osi_entry(osi_table(), OSI_OFFSET(_timer_disarm)))(
            PM_BYTES + PM_OFFSET(coex_slice_timer));

    wifi_rf_phy_disable(0);
    if (mesh_ps_active(load_byte(&g_mesh_is_started))) {
        uint32_t mode = 0;
        if (esp_wifi_get_mode(&mode) == 0 && mode == 3)
            wifi_rf_phy_disable(1);
    }

    uint32_t count = load_word(pm_sleep_cnt + CNT_OFFSET(sleep));
    uint32_t start_lo = load_word(PM_BYTES + PM_OFFSET(sleep_start_time));
    store_word(pm_sleep_cnt + CNT_OFFSET(sleep), count + 1u);

    uint32_t end_lo = load_word(PM_BYTES + PM_OFFSET(wake_start_time));
    uint32_t end_hi = load_word(PM_BYTES + PM_OFFSET(wake_start_time) + 4u);
    uint32_t start_hi =
        load_word(PM_BYTES + PM_OFFSET(sleep_start_time) + 4u);
    uint64_t delta = (((uint64_t)start_hi << 32) | start_lo) -
                     (((uint64_t)end_hi << 32) | end_lo);

    uint32_t sum1_lo = load_word(pm_sleep_cnt + CNT_OFFSET(waket));
    uint32_t sum1_hi = load_word(pm_sleep_cnt + CNT_OFFSET(waket) + 4u);
    uint64_t sum1 = (((uint64_t)sum1_hi << 32) | sum1_lo) + delta;
    store_word(pm_sleep_cnt + CNT_OFFSET(waket) + 4u, (uint32_t)(sum1 >> 32));

    uint32_t sum2_lo = load_word(pm_sleep_cnt + CNT_OFFSET(totalt));
    uint32_t sum2_hi = load_word(pm_sleep_cnt + CNT_OFFSET(totalt) + 4u);
    uint64_t sum2 = (((uint64_t)sum2_hi << 32) | sum2_lo) + delta;
    store_word(pm_sleep_cnt + CNT_OFFSET(waket), (uint32_t)sum1);
    store_word(pm_sleep_cnt + CNT_OFFSET(totalt), (uint32_t)sum2);
    store_word(pm_sleep_cnt + CNT_OFFSET(totalt) + 4u, (uint32_t)(sum2 >> 32));

    return pm_set_state(PM_STATE_SLEEP);
}

#ifndef __riscv
uint32_t pm_sleep(void) { return pm_sleep_impl(0); }
#else /* __riscv */
__attribute__((naked, section(".wifislprxiram.31")))
uint32_t pm_sleep(void)
{
    /* Early rejection can return the incoming a0 unchanged. */
    __asm__("tail pm_sleep_impl");
}
#endif /* __riscv */
