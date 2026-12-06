/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/lmac.h"

extern void *our_tx_eb[12];
extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void lmacProcessShortRetryFail(void *, void *, uint32_t, uint32_t);

void lmacProcessCtsTimeout(uint8_t index, uint32_t status)
{
    if (index == 10u) {
        uint32_t descriptor_address;
        uint32_t descriptor_word;

        memcpy(&descriptor_address, (const uint8_t *)our_tx_eb[0] + 44,
               sizeof descriptor_address);
        memcpy(&descriptor_word,
               (const uint8_t *)(uintptr_t)descriptor_address + 4,
               sizeof descriptor_word);
        index = (uint8_t)((descriptor_word >> 4) & 0x0fu);
    }

    struct lmac_ac *ac = (struct lmac_ac *)(our_instances_ptr +
                         (size_t)index * sizeof(struct lmac_ac));
    uint32_t state = ac->state;

    wifi_assert(state - 1u < 2u, "lmac.c", "lmacProcessCtsTimeout", 1929u);
    lmacProcessShortRetryFail(ac, NULL, 1u, status);
}
