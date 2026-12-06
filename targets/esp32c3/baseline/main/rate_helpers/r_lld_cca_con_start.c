/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;
extern uint8_t rwip_prog_delay[];

typedef uint32_t (*cca_callback_t)(uint32_t);

static uintptr_t cca_env_address(void)
{
    return (uintptr_t)*(volatile uint32_t *)&p_lld_cca;
}

static void **cca_ip_table(void)
{
    return *(void **volatile *)&r_ip_funcs_p;
}

static cca_callback_t cca_callback(void **table, unsigned int index)
{
    return (cca_callback_t)((void *volatile *)table)[index];
}

uint32_t r_lld_cca_con_start(uint32_t timestamp)
{
    uintptr_t env = cca_env_address();
    uint16_t config = *(volatile uint16_t *)(env + 4u);
    uintptr_t records = *(volatile uint32_t *)(env + 40u);
    uint8_t index = *(volatile uint8_t *)(env + 8u);
    void **table = cca_ip_table();

    if (config & 0x10u)
        return cca_callback(table, 623u)(timestamp);

    if (config & 0x04u)
        (void)cca_callback(table, 617u)(timestamp);

    table = cca_ip_table();
    cca_callback_t set_mode = cca_callback(table, 613u);
    uintptr_t record = records + 12u * index;
    volatile uint8_t *flags = (volatile uint8_t *)record;
    uint8_t state = *flags;

    if (state & 0x04u)
        return set_mode(1u);

    if (state & 0x02u) {
        env = cca_env_address();
        uint32_t previous = *(volatile uint32_t *)(record + 4u);
        uint32_t threshold = 2u * *(volatile uint16_t *)(env + 18u);
        uint32_t cap = 640u * *(volatile uint8_t *)(env + 37u);
        uint32_t elapsed = (timestamp - previous) & UINT32_C(0x0fffffff);

        /* Retail keeps the larger of the two (bgeu thr, cap keeps thr). */
        if (threshold < cap)
            threshold = cap;

        if (elapsed >= threshold)
            *flags = (uint8_t)((state & ~0x02u) | 0x01u);
    }

    uint32_t result;
    if (*flags & 0x01u) {
        result = set_mode(0u);
        uint32_t delay = *(volatile uint8_t *)&rwip_prog_delay[0];
        *(volatile uint32_t *)(record + 4u) = timestamp + delay - 1u;
        *flags = (uint8_t)(*flags & ~0x08u);
    } else {
        result = set_mode(1u);
    }

    env = cca_env_address();
    if (*(volatile uint16_t *)(env + 4u) & 0x02u) {
        table = cca_ip_table();
        cca_callback_t finish = cca_callback(table, 618u);
        return finish(*(volatile uint8_t *)(env + 8u));
    }

    return result;
}
