/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uintptr_t (*map_fn)(uint32_t);
typedef uintptr_t (*config_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*ip_fn)(uint32_t);
typedef uint32_t (*osi_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

static uint8_t read8(uintptr_t addr)
{
    return *(volatile const uint8_t *)addr;
}

static uint16_t read16(uintptr_t addr)
{
    return *(volatile const alias_u16 *)addr;
}

static uint32_t read32(uintptr_t addr)
{
    return *(volatile const alias_u32 *)addr;
}

static void write16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static map_fn get_map(void)
{
    return (map_fn)r_plf_funcs_p[188 / 4];
}

uint32_t r_lld_adv_scan_rsp_data_set(uint32_t adv_id, uint32_t length,
                                   uint32_t data, uint32_t release_old,
                                   uint32_t release_kind)
{
    const uint32_t em_base = 0x1400u;
    const uint32_t env_index = adv_id * 4u;
    const uintptr_t env = read32((uintptr_t)lld_adv_env + env_index);
    const uint32_t slot_number = adv_id * 9u;
    const uint8_t slot = (uint8_t)slot_number;
    uint16_t old_data = 0;
    uint32_t result;

    if (read16(env + 116u) & 0x10u) {
        const uint32_t desc = 14u * (uint8_t)(slot + 1u);
        uintptr_t addr;
        uint16_t word;
        map_fn map;

        if (release_old != 0)
            old_data = read16(get_map()(em_base) + desc + 4u);

        word = read16(get_map()(em_base) + desc + 2u);
        addr = get_map()(em_base) + desc + 2u;
        map = get_map();
        write16(addr, (uint16_t)((word & 0xfff0u) | 4u));

        word = read16(map(em_base) + desc + 2u);
        word = (uint16_t)((word & 0x00ffu) |
                          ((uint32_t)(uint8_t)(length + 6u) << 8));
        addr = get_map()(em_base) + desc + 2u;
        map = get_map();
        write16(addr, word);

        addr = map(em_base) + desc + 4u;
        map = get_map();
        write16(addr, (uint16_t)data);

        word = read16(map(em_base) + desc);
        addr = get_map()(em_base) + desc;
        write16(addr, (uint16_t)((word & 0x8000u) |
                                (em_base + 14u * slot)));

        const uintptr_t config = ((config_fn)r_modules_funcs_p[416 / 4])(2u);
        result = (uint32_t)config;
        if (config != 0) {
            if ((int32_t)read32((uintptr_t)g_bt_plf_log_level) > 2) {
                const int pti = read8(config + 5u);
                const int enable = read8(config + 4u);
                ets_printf("TX PTI [LDC SCANRSP] [EN%d] [%d] \n", enable, pti);
            }

            const uint32_t pti_bits = (uint32_t)read8(config + 5u) << 8;
            if ((pti_bits & 0xf000u) != 0)
                ((assert_fn)r_plf_funcs_p[8 / 4])(0u, "lld_adv.c", 831u);

            word = read16(get_map()(em_base) + desc + 10u);
            word = (uint16_t)((word & 0xf0ffu) | pti_bits);
            addr = get_map()(em_base) + desc + 10u;
            map = get_map();
            write16(addr, word);

            const uint32_t enable_bits = (uint32_t)read8(config + 4u) << 12;
            word = read16(map(em_base) + desc + 10u);
            addr = get_map()(em_base) + desc + 10u;
            write16(addr, (uint16_t)((word & 0xefffu) | enable_bits));
            result = (uint32_t)addr;
        }
    } else {
        /* Preserve the argument registers at the OSI dispatch. */
        const uint32_t value = ((osi_fn)r_osi_funcs_p[136 / 4])(
            slot_number, length, data, release_old, env_index);
        const uint16_t word = read16(env + 118u);
        write16(env + 118u, (uint16_t)((word & 0xf000u) | (value & 0x0fffu)));

        if (release_old != 0) {
            const uint32_t desc = 14u * (uint8_t)(slot + 2u);
            old_data = read16(get_map()(em_base) + desc + 4u);
        }

        void **ip = r_ip_funcs_p;
        const uint32_t event = read8(env + 135u);
        write16(env + 132u, (uint16_t)length);
        const ip_fn update = (ip_fn)ip[428 / 4];
        write16(env + 128u, (uint16_t)data);
        result = update(event);
    }

    if (release_old != 0 && old_data != 0) {
        const ip_fn release =
            (ip_fn)r_ip_funcs_p[release_kind != 0 ? 220 / 4 : 216 / 4];
        return release(old_data);
    }
    return result;
}
