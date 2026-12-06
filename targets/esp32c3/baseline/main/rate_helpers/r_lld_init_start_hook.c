/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t llm_csa_get(void);
extern void lld_rpa_renew_start(uint8_t);

typedef const volatile uint8_t *(*platform_query_fn)(void *, uint32_t, void *);
typedef uintptr_t (*platform_base_fn)(uint32_t);
typedef void (*platform_assert_fn)(uint32_t, const char *, uint32_t);

static uintptr_t init_descriptor_base(void)
{
    platform_base_fn get_base = (platform_base_fn)r_plf_funcs_p[188 / 4];
    return get_base(0x1400u);
}

uint32_t r_lld_init_start_hook(void *first, uint32_t second, void *context)
{
    if (first != 0)
        return 0;

    const volatile uint8_t *ctx = (const volatile uint8_t *)context;
    uint32_t index = (uint8_t)(9u * ctx[19]);
    uint32_t offset = 14u * index + 2u;

    platform_query_fn query = (platform_query_fn)r_plf_funcs_p[240 / 4];
    const volatile uint8_t *config = query(first, second, context);

    if (config[24] == 0) {
        uintptr_t read_base = init_descriptor_base();
        uint16_t value = *(const volatile uint16_t *)(read_base + offset);
        uintptr_t write_base = init_descriptor_base();
        *(volatile uint16_t *)(write_base + offset) =
            (uint16_t)(value & ~0x20u);
    }

    uint32_t csa = llm_csa_get();
    if (csa != 0) {
        uint32_t bits = (uint32_t)(uint8_t)(csa - 1u) << 5;
        if ((bits & ~0x20u) != 0) {
            platform_assert_fn report =
                (platform_assert_fn)r_plf_funcs_p[8 / 4];
            report(0, "lld_init.c", 354);
        }

        uintptr_t read_base = init_descriptor_base();
        platform_base_fn get_write_base =
            (platform_base_fn)r_plf_funcs_p[188 / 4];
        uint16_t value = *(const volatile uint16_t *)(read_base + offset);
        uintptr_t write_base = get_write_base(0x1400u);
        *(volatile uint16_t *)(write_base + offset) =
            (uint16_t)((value & ~0x20u) | bits);
    }

    lld_rpa_renew_start(ctx[20]);
    return 0;
}
