/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint16_t s_sta_igtk_active_idx;
extern uint8_t s_sta_igtk[2][40];
extern uint16_t s_ap_igtk_active_idx;
extern uint8_t s_ap_igtk[2][40];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int esp_wifi_set_igtk_internal(uint32_t interface, const uint8_t *record)
{
    uint16_t *active_idx;
    uint8_t (*slots)[40];

    switch (interface) {
    case 0:
        active_idx = &s_sta_igtk_active_idx;
        slots = s_sta_igtk;
        break;
    case 1:
        active_idx = &s_ap_igtk_active_idx;
        slots = s_ap_igtk;
        break;
    default:
        wifi_log(1, 4, 4, "Invalid interface");
        return -1;
    }

    unsigned idx = (unsigned)record[0] | ((unsigned)record[1] << 8);
    if (interface == 0) {
        if ((idx & 0xfeffu) == 0x0400u)
            idx >>= 8;
        idx &= 0xffu;
    }

    if (idx != 4 && idx != 5)
        return -1;

    *active_idx = (uint16_t)idx;

    /* Keep the external memcpy call even if the compiler can inline 40 bytes. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(slots[idx - 4], record, sizeof slots[0]);
    return 0;
}
