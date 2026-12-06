/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_env[];

static uint32_t mask_bit(unsigned int base, unsigned int bit)
{
    return (hci_env[base + (bit >> 3)] >> (bit & 7u)) & 1u;
}

uint32_t r_hci_evt_mask_check(void *message)
{
    const unsigned char *msg = message;
    unsigned int type = (unsigned int)msg[4] | ((unsigned int)msg[5] << 8);
    unsigned int event;

    if (type == 0x1103u) {
        event = msg[8];
    } else if (type == 0x1104u) {
        event = 62u;
    } else {
        return 0u;
    }

    if (event > 63u) {
        if (event > 88u)
            return 0u;
        return mask_bit(8u, event - 64u) ^ 1u;
    }

    if (mask_bit(0u, (uint8_t)(event - 1u)) == 0u)
        return 1u;

    if (event == 62u) {
        unsigned int subevent = msg[12];

        if (subevent <= 239u)
            return mask_bit(16u, (uint8_t)(subevent - 1u)) ^ 1u;
    }

    return 0u;
}
