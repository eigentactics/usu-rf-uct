/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t sc_ieee80211_data_extract(const void *, uint32_t, uint32_t,
                                         void *, int32_t);
extern uint32_t sc_recv_callback_broadcast(void *);

typedef uint16_t sc_alias_u16 __attribute__((__may_alias__));

uint32_t sc_recv_callback(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    const unsigned char *rx = (const unsigned char *)(uintptr_t)arg0;
    _Alignas(8) unsigned char extracted[24];
    void *(*volatile clear)(void *, int, size_t) = memset;

    clear(extracted, 0, sizeof extracted);

    uint16_t metadata = *(const volatile sc_alias_u16 *)(rx + 10);
    int32_t rssi = *(const volatile signed char *)rx;
    extracted[21] = (unsigned char)(metadata & 0x0fu);

    if (sc_ieee80211_data_extract(rx + 48, arg1, arg2, extracted, rssi) != 1u)
        return 0;

    return sc_recv_callback_broadcast(extracted);
}
