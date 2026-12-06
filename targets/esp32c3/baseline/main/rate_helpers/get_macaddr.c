/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t read_macaddr_from_otp(void *);

typedef uint32_t mac_word_t __attribute__((__may_alias__));

uint32_t get_macaddr(void *dst)
{
    _Alignas(8) struct {
        uint32_t low;
        uint16_t high;
    } mac;

    uint32_t result = read_macaddr_from_otp(&mac);
    volatile mac_word_t *out = dst;

    out[0] = mac.low;
    out[1] = (uint32_t)mac.high;
    return result;
}
