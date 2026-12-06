/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern void **g_osi_funcs_p;
extern void hal_set_tx_pti(uint32_t, uint32_t, uint32_t, uint32_t,
                           uint32_t, uint32_t, uint32_t);

static const uint8_t *load_ptr(const uint8_t *base, size_t offset)
{
    const uint8_t *value;
    memcpy(&value, base + offset, sizeof value);
    return value;
}

int mac_tx_set_pti(void *arg)
{
    const uint8_t *tx = arg;
    const uint8_t *entry = load_ptr(tx, 0);
    const uint8_t *desc = load_ptr(entry, 44);
    uint8_t original = desc[32];
    uint8_t adjusted = original;

    typedef void (*adjust_pti_fn)(uint32_t, uint8_t *);
    adjust_pti_fn adjust_pti;
    memcpy(&adjust_pti, (const uint8_t *)g_osi_funcs_p + 424,
           sizeof adjust_pti);
    adjust_pti(1, &adjusted);

    desc = load_ptr(entry, 44);
    uint32_t pti = desc[32];
    uint16_t tail;
    memcpy(&tail, desc + 34, sizeof tail);

    uint32_t selected = adjusted < original ? adjusted : original;
    hal_set_tx_pti(tx[4], selected, pti, pti, pti, pti, tail);
    return 0;
}
