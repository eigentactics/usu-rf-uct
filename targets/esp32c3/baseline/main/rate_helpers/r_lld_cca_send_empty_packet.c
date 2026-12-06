/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_plf_funcs_p;

typedef uint32_t (*cca_get_base_fn)(uint32_t);

static uint32_t cca_load_state(void)
{
    return *(volatile uint32_t *)&p_lld_cca;
}

static void **cca_load_platform_table(void)
{
    return *(void **volatile *)&r_plf_funcs_p;
}

static uint32_t cca_get_base(void **table)
{
    cca_get_base_fn get_base =
        (cca_get_base_fn)((void *volatile *)table)[188u / 4u];
    return get_base(1024u);
}

static volatile uint16_t *cca_packet_field(uint32_t base, uint32_t index)
{
    return (volatile uint16_t *)(uintptr_t)(base + 90u * index + 28u);
}

uint32_t r_lld_cca_send_empty_packet(uint32_t enable)
{
    uint32_t state = cca_load_state();
    uint32_t index;
    uint32_t base;
    uint16_t saved;
    void **table;

    if (enable != 0u) {
        index = *(volatile uint8_t *)(uintptr_t)(state + 13u);
        base = cca_get_base(cca_load_platform_table());
        saved = *cca_packet_field(base, index);
        *(volatile uint16_t *)(uintptr_t)(state + 24u) = saved;

        state = cca_load_state();
        index = *(volatile uint8_t *)(uintptr_t)(state + 13u);
        base = cca_get_base(cca_load_platform_table());
        *cca_packet_field(base, index) = 0u;
        return base;
    }

    saved = *(volatile uint16_t *)(uintptr_t)(state + 24u);
    if (saved == 0u)
        return 0u;

    table = cca_load_platform_table();
    index = *(volatile uint8_t *)(uintptr_t)(state + 13u);
    base = cca_get_base(table);
    state = cca_load_state();
    *cca_packet_field(base, index) = saved;
    *(volatile uint16_t *)(uintptr_t)(state + 24u) = 0u;
    return base;
}
