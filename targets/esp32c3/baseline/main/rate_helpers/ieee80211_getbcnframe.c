/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

extern uint8_t *g_beacon_eb[];
extern uint8_t g_beacon_idx;
extern uint8_t *ic_ebuf_alloc(uint32_t, uint32_t, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Use native-width accesses to the aligned fields of the SDK objects. */
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint8_t *ieee80211_getbcnframe(uint8_t **frame, uint32_t offset,
                              uint16_t length)
{
    uint8_t *eb = g_beacon_eb[g_beacon_idx];

    if (eb == 0) {
        int32_t configured = g_wifi_menuconfig.beacon_max_len;
        int32_t capacity = configured < 752 ? 752 : configured;

        wifi_log(1, 1, 3, "Init max length of beacon: %d/%d",
                 (int)configured, (int)capacity);
        eb = ic_ebuf_alloc(0, 4, (uint32_t)capacity);
        if (eb == 0) {
            wifi_log(1, 64, 2, "alloc eb len=%d type=%d fail\n", 752, 4);
            return 0;
        }
    }

    const uint8_t *desc =
        (const uint8_t *)(uintptr_t)*(const alias_u32 *)(eb + 4);
    uint32_t base = *(const alias_u32 *)(desc + 4);

    *frame = (uint8_t *)(uintptr_t)(base + offset);
    *(alias_u16 *)(eb + 22) = length;
    return eb;
}
