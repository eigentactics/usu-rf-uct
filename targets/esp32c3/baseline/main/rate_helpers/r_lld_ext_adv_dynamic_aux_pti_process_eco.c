/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t r_lld_ext_adv_dynamic_aux_pti_process(uint32_t, uint32_t,
                                                       void *);

typedef uint32_t (*plf_base_fn)(uint32_t);
typedef void (*plf_assert_fn)(uint32_t, const char *, uint32_t);

static inline void *volatile *plf_table(void)
{
    return *(void **volatile *)&r_plf_funcs_p;
}

static inline volatile uint16_t *aux_halfword(uint32_t base, uint32_t offset)
{
    return (volatile uint16_t *)(uintptr_t)(base + offset);
}

uint32_t r_lld_ext_adv_dynamic_aux_pti_process_eco(uint32_t flags,
                                                  uint32_t index,
                                                  void *config)
{
    uint32_t result =
        r_lld_ext_adv_dynamic_aux_pti_process(flags, index, config);

    if ((flags & 3u) != 2u)
        return result;

    const volatile uint8_t *cfg = config;
    const uint32_t region = 0x1400u;

    do {
        uint32_t bits = (uint32_t)cfg[9] << 8;
        index = (uint8_t)(index + 1u);

        if ((bits & 0xfffff0ffu) != 0u)
            ((plf_assert_fn)plf_table()[2])(0u, "lld_adv.c", 831u);

        uint32_t read_base = ((plf_base_fn)plf_table()[47])(region);
        uint32_t entry = index * 14u;
        uint32_t field = entry + 10u;
        plf_base_fn get_base = (plf_base_fn)plf_table()[47];
        uint32_t value = *aux_halfword(read_base, field);
        uint32_t write_base = get_base(region);
        *aux_halfword(write_base, field) =
            (uint16_t)((value & 0xfffff0ffu) | bits);

        bits = (uint32_t)cfg[10] << 12;
        if ((bits & 0xffffefffu) != 0u)
            ((plf_assert_fn)plf_table()[2])(0u, "lld_adv.c", 819u);

        read_base = ((plf_base_fn)plf_table()[47])(region);
        void *volatile *table = plf_table();
        value = *aux_halfword(read_base, field);
        write_base = ((plf_base_fn)table[47])(region);

        get_base = (plf_base_fn)plf_table()[47];
        *aux_halfword(write_base, field) =
            (uint16_t)((value & 0xffffefffu) | bits);

        result = get_base(region);
        if ((*aux_halfword(result, entry) & 0x7fffu) == 0u)
            break;
    } while (1);

    return result;
}
