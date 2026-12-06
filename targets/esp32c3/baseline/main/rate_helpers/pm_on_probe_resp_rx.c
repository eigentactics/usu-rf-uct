/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

/* A byte view of g_pm with its retail size and the OS adapter as a pointer
   table, as this body has always read them; offsets come from the pinned
   layouts. */
extern uint8_t pm_probe_resp_pm[sizeof(struct pm)] __asm__("g_pm");
extern void **pm_probe_resp_osi __asm__("g_osi_funcs_p");

#define PM_FIELD(field) (pm_probe_resp_pm + offsetof(struct pm, field))
#define OSI_SLOT(field) (offsetof(struct wifi_osi_funcs, field) / sizeof(void *))
/* The default beacon interval: 100 TU in microseconds. */
#define PM_DEFAULT_BEACON_INTERVAL_US (100u << 10)

extern void pm_scale_listen_interval(void);
extern uint32_t pm_update_next_tbtt(uint32_t, uint64_t *, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

uint32_t pm_on_probe_resp_rx(uint32_t interval, uint32_t arg1,
                             uint32_t timestamp_lo, uint32_t timestamp_hi)
{
    typedef uint32_t (*query_fn)(void);
    typedef void (*set_interval_fn)(uint32_t);

    if (*PM_FIELD(started) == 0)
        return interval;

    /* The beacon interval in microseconds (TU << 10). */
    uint32_t scaled_interval = interval != 0
                             ? interval << 10
                             : PM_DEFAULT_BEACON_INTERVAL_US;

    if (load_le32(PM_FIELD(beacon_interval)) != scaled_interval) {
        store_le32(PM_FIELD(beacon_interval), scaled_interval);
        pm_scale_listen_interval();
    }

    query_fn query = (query_fn)pm_probe_resp_osi[OSI_SLOT(_coex_status_get)];
    if (query() != 0) {
        uint32_t value = load_le32(PM_FIELD(beacon_interval)) / UINT32_C(100);
        set_interval_fn set_interval =
            (set_interval_fn)pm_probe_resp_osi[OSI_SLOT(_coex_schm_interval_set)];
        set_interval(value);
    }

    /* Seed last_tsf with the BSS timestamp. */
    store_le32(PM_FIELD(last_tsf), timestamp_lo);
    store_le32(PM_FIELD(last_tsf) + 4, timestamp_hi);
    *PM_FIELD(tbtt_update_pending) = 1;

    uint64_t timestamp = ((uint64_t)timestamp_hi << 32) | timestamp_lo;
    return pm_update_next_tbtt(arg1, &timestamp, 0);
}
