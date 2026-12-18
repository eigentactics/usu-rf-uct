/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sc_decode_data_part_0(uint32_t, uint32_t, uint32_t, uint32_t)
    __asm__("sc_decode_data.part.0");

/* a3 is the decode mode sc_get_ssid_passwd passes (retail tail-calls .part.0 with it untouched;
 * .part.0 tests it with beqz a3), so it is a declared parameter here too: the value must not reach
 * .part.0 only by an untouched register (C3 snowball 06). */
uint32_t sc_decode_data(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    if (a1 == 0 || a2 == 0)
        return 0;

    return sc_decode_data_part_0(a0, a1, a2, a3);
}
