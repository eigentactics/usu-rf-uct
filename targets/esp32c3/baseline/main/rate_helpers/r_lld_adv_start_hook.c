/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern uint32_t llm_csa_get(void);
extern void lld_rpa_renew_start(uint32_t own_addr_type);
extern void llm_ext_adv_get_own_addr(uint32_t adv_index,
                                    uint32_t own_addr_type,
                                    void *params);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uintptr_t (*ip_config_fn)(void *, uint32_t, uint32_t, uint32_t);
typedef uintptr_t (*plf_map_fn)(uint32_t);
typedef uintptr_t (*plf_config_fn)(void);
typedef void (*plf_assert_fn)(uint32_t, const char *, uint32_t);

static uint8_t read8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static uint16_t read16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static uint32_t read32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static void write16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static plf_map_fn map_slot(void *const volatile *table)
{
    return (plf_map_fn)table[188u / 4u];
}

uint32_t r_lld_adv_start_hook(void *mode, uint32_t arg1,
                              uint32_t adv_index, uint32_t params)
{
    if (mode != 0) {
        llm_ext_adv_get_own_addr(adv_index, read8(params + 30u),
                                (void *)(uintptr_t)params);
        return 0;
    }

    const uintptr_t env_slot =
        (uintptr_t)lld_adv_env + 4u * adv_index;
    const uint32_t desc_region = 0x1400u;
    const uint32_t bit5 = 0x20u;

    /* The first dispatch leaves all four incoming argument registers intact. */
    ip_config_fn get_ip_config = (ip_config_fn)r_ip_funcs_p[2324u / 4u];
    uintptr_t ip_config = get_ip_config(mode, arg1, adv_index, params);
    uint16_t first = read16(ip_config + 16u);

    if (first != 0 && read16(ip_config + 18u) != 0 &&
        read32(env_slot) != 0) {
        uint32_t offset = 90u * adv_index;
        uintptr_t base = map_slot(r_plf_funcs_p)(0x400u);
        write16(base + offset + 12u, first);

        void *const volatile *table = r_plf_funcs_p;
        uint16_t second = read16(ip_config + 18u);
        base = map_slot(table)(0x400u);
        write16(base + offset + 14u, second);
    }

    plf_config_fn get_plf_config = (plf_config_fn)r_plf_funcs_p[240u / 4u];
    uintptr_t plf_config = get_plf_config();

    if (read8(plf_config + 24u) == 0 &&
        (read16(params + 24u) & 0x10u) != 0) {
        uint8_t index = (uint8_t)(9u * adv_index);
        uint32_t offset0 = 14u * index + 2u;
        uint32_t offset1 = 14u * (uint8_t)(index + 1u) + 2u;

        uintptr_t base = map_slot(r_plf_funcs_p)(desc_region);
        plf_map_fn map_write = map_slot(r_plf_funcs_p);
        uint16_t value = read16(base + offset0);
        base = map_write(desc_region);

        plf_map_fn map_read = map_slot(r_plf_funcs_p);
        write16(base + offset0, (uint16_t)(value & ~bit5));
        base = map_read(desc_region);

        value = read16(base + offset1);
        base = map_slot(r_plf_funcs_p)(desc_region);
        write16(base + offset1, (uint16_t)(value & ~bit5));
    }

    uintptr_t env = read32(env_slot);
    uint32_t csa = llm_csa_get();
    uint8_t count = (read16(env + 116u) & 0x10u) != 0
                        ? 2u
                        : read8(env + 146u);

    if (csa != 0) {
        uint32_t bits = (uint32_t)(uint8_t)(csa - 1u) << 5;
        uint32_t offset = 126u * adv_index + 2u;

        for (uint32_t i = 0; i < count; ++i, offset += 14u) {
            if ((bits & ~bit5) != 0) {
                plf_assert_fn report = (plf_assert_fn)r_plf_funcs_p[8u / 4u];
                report(0u, "lld_adv.c", 354u);
            }

            uintptr_t base = map_slot(r_plf_funcs_p)(desc_region);
            uint16_t value = read16(base + offset);
            base = map_slot(r_plf_funcs_p)(desc_region);
            write16(base + offset, (uint16_t)((value & ~bit5) | bits));
        }
    }

    lld_rpa_renew_start(read8(params + 30u));
    return 0;
}
