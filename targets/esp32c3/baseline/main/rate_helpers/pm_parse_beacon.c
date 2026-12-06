/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **g_osi_funcs_p;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void pm_illegal_beacon_logger(void);
extern void pm_scale_listen_interval(void);
extern void pm_get_tbtt_count(uint32_t *, uint32_t *);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* Retail loads and stores each g_pm field separately; the volatile view
   keeps those accesses. */
#define PM (*(volatile struct pm *)&g_pm)

/* Beacon body (IEEE 802.11-2020 9.3.3.2): timestamp, beacon interval (+8),
   capability, then the elements (+12). The TIM element (ID 5) carries the
   DTIM count (+2) and DTIM period (+3). */
#define BEACON_INTERVAL_OFF 8u
#define BEACON_ELEMENTS_OFF 12u
#define ELEMENT_ID_TIM      5
#define TIM_DTIM_COUNT_OFF  2u
#define TIM_DTIM_PERIOD_OFF 3u

static inline uint32_t osi_query(void)
{
    return ((uint32_t (*)(void))g_osi_funcs_p[400 / 4])();
}

static inline void update_osi_interval(uint32_t interval)
{
    if (osi_query() != 0 && PM.on_channel != 0)
        ((void (*)(uint32_t))g_osi_funcs_p[436 / 4])(interval / 100u);
}

static inline void log_illegal_beacon(const char *reason)
{
    wifi_log(6, 4096, 3, reason);
    pm_illegal_beacon_logger();
}

uint32_t pm_parse_beacon(uint32_t beacon, uint32_t end,
                        uint32_t tim_out, uint32_t beacon_out)
{
    volatile alias_u32 *tim_slot;
    uint32_t interval;
    uint32_t pos;
    uint32_t tim;
    uint32_t dtim_period = 0;
    uint8_t saw_empty = 0;
    uint8_t initialized;
    uint8_t old_period;

    if ((int32_t)(end - beacon) <= 11)
        return 0;

    interval = *(const volatile alias_u16 *)(uintptr_t)(beacon + BEACON_INTERVAL_OFF);
    *(volatile alias_u32 *)(uintptr_t)beacon_out = beacon;

    if (interval != 0) {
        interval <<= 10;
    } else {
        interval = 100u << 10;
        if (PM.beacon_parsed == 0)
            log_illegal_beacon("Beacon interval IE of Beacon frame is 0.");
    }

    tim_slot = (volatile alias_u32 *)(uintptr_t)tim_out;
    pos = beacon + BEACON_ELEMENTS_OFF;
    for (;;) {
        int32_t remaining = (int32_t)(end - pos);
        const volatile uint8_t *ie;
        uint8_t length;

        if (remaining <= 1)
            break;
        ie = (const volatile uint8_t *)(uintptr_t)pos;
        length = ie[1];
        if ((int32_t)length + 1 >= remaining)
            break;
        if (length == 0)
            saw_empty = 1;
        if (ie[0] == ELEMENT_ID_TIM) {
            *tim_slot = pos;
            break;
        }
        pos += (uint32_t)length + 2u;
    }

    *(volatile uint8_t *)&g_pm_cfg.hw_beacon_filter = (uint8_t)(saw_empty ^ 1u);
    tim = *tim_slot;
    initialized = PM.beacon_parsed;

    if (tim == 0) {
        if (initialized == 0)
            log_illegal_beacon("There is no TIM IE in Beacon frame.");
    } else {
        dtim_period = *(const volatile uint8_t *)(uintptr_t)(tim + TIM_DTIM_PERIOD_OFF);
        if (dtim_period == 0) {
            dtim_period = 1;
            if (initialized == 0)
                log_illegal_beacon("DTIM PERIOD of Beacon frame is 0.");
        }
    }

    initialized = PM.beacon_parsed;
    if (initialized == 0) {
        uint32_t logged_interval;
        unsigned logged_period;

        tim = *tim_slot;
        PM.beacon_interval = interval;
        if (tim != 0)
            PM.dtim_period = (uint8_t)dtim_period;
        if (PM.dtim_period == 0)
            PM.dtim_period = 1;

        pm_scale_listen_interval();
        update_osi_interval(interval);
        PM.beacon_parsed = 1;
        PM.tbtt_update_pending = 1;
        logged_interval = PM.beacon_interval;
        logged_period = PM.dtim_period;
        wifi_log(6, 4096, 3, "AP's beacon interval = %u us, DTIM period = %u",
                 logged_interval, logged_period);
        return 1;
    }

    if (PM.beacon_interval != interval) {
        PM.beacon_interval = interval;
        pm_scale_listen_interval();
        update_osi_interval(interval);
        PM.tbtt_update_pending = 1;
    }

    tim = *tim_slot;
    if (tim == 0)
        return initialized;

    old_period = PM.dtim_period;
    if (old_period == dtim_period &&
        (PM.awaiting_beacon == 0 ||
         *(const volatile uint8_t *)(uintptr_t)(tim + TIM_DTIM_COUNT_OFF) == 0))
        return initialized;

    PM.dtim_period = (uint8_t)dtim_period;
    if (old_period != dtim_period)
        pm_scale_listen_interval();

    if (osi_query() != 0 && PM.coex_pwr_active == 0)
        return initialized;

    if (PM.sleep_type != 0) {
        uint32_t counts[2];

        pm_get_tbtt_count(&counts[0], &counts[1]);
        if (counts[0] == 0)
            PM.tbtt_update_pending = 1;
    }

    return initialized;
}
