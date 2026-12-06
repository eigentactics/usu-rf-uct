/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint32_t (*word_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static uint16_t read16(uintptr_t addr)
{
    return *(const volatile uint16_t *)addr;
}

static void write16(uintptr_t addr, uint16_t value)
{
    *(volatile uint16_t *)addr = value;
}

static uint8_t read8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static word_fn plf_map_fn(void)
{
    return (word_fn)r_plf_funcs_p[47];
}

uint32_t r_lld_adv_adv_data_set(uint32_t index, uint32_t length,
                                uint32_t data, uint32_t release_old,
                                uint32_t release_kind)
{
    const uintptr_t env = ((const volatile uintptr_t *)lld_adv_env)[index];
    const uint32_t slot = (uint8_t)(index * 9u);
    uint16_t old_data = 0;
    uint32_t result;

    if (read16(env + 116u) & 0x10u) {
        const uint32_t offset = slot * 14u;
        const uint32_t length_offset = offset + 2u;
        const uint32_t data_offset = offset + 4u;
        uintptr_t addr;
        uint16_t value;
        word_fn map;

        if (release_old != 0)
            old_data = read16((uintptr_t)plf_map_fn()(0x1400u) + data_offset);

        addr = (uintptr_t)plf_map_fn()(0x1400u) + length_offset;
        value = (uint16_t)(((uint32_t)(uint8_t)(length + 6u) << 8) |
                           (read16(addr) & 0xffu));

        addr = (uintptr_t)plf_map_fn()(0x1400u) + length_offset;
        map = plf_map_fn();
        write16(addr, value);

        addr = (uintptr_t)map(0x1400u) + data_offset;
        write16(addr, (uint16_t)data);

        const uint32_t mode = (read16(env + 116u) & 4u) ? 3u : 2u;
        const uintptr_t config = ((word_fn)r_modules_funcs_p[104])(mode);
        result = (uint32_t)config;

        if (config != 0) {
            if (*(const volatile int32_t *)(uintptr_t)g_bt_plf_log_level > 2) {
                const unsigned pti = read8(config + 5u);
                const unsigned enable = read8(config + 4u);
                ets_printf(mode == 3u ? "TX PTI [HDC ADV] [EN%d] [%d] \n"
                                      : "TX PTI [LDC ADV] [EN%d] [%d] \n",
                           enable, pti);
            }

            const uint32_t pti_bits = (uint32_t)read8(config + 5u) << 8;
            const uint32_t pti_offset = offset + 10u;

            if (pti_bits & 0xf000u)
                ((assert_fn)r_plf_funcs_p[2])(0u, "lld_adv.c", 831u);

            addr = (uintptr_t)plf_map_fn()(0x1400u) + pti_offset;
            value = (uint16_t)((read16(addr) & 0xf0ffu) | pti_bits);

            addr = (uintptr_t)plf_map_fn()(0x1400u) + pti_offset;
            map = plf_map_fn();
            write16(addr, value);

            const uint32_t enable_bits = (uint32_t)read8(config + 4u) << 12;
            addr = (uintptr_t)map(0x1400u) + pti_offset;
            value = (uint16_t)((read16(addr) & 0xefffu) | enable_bits);

            addr = (uintptr_t)plf_map_fn()(0x1400u) + pti_offset;
            write16(addr, value);
            result = (uint32_t)addr;
        }
    } else {
        const uint32_t token = ((word_fn)r_osi_funcs_p[34])(index);
        write16(env + 118u,
                (uint16_t)((read16(env + 118u) & 0xf000u) |
                           (token & 0x0fffu)));

        if (release_old != 0) {
            const uint32_t offset = (uint32_t)(uint8_t)(slot + 1u) * 14u + 4u;
            old_data = read16((uintptr_t)plf_map_fn()(0x1400u) + offset);
        }

        void **ip = r_ip_funcs_p;
        const uint32_t event = read8(env + 135u);
        write16(env + 130u, (uint16_t)length);
        const word_fn update = (word_fn)ip[107];
        write16(env + 126u, (uint16_t)data);
        result = update(event);
    }

    if (release_old != 0 && old_data != 0)
        return ((word_fn)r_ip_funcs_p[release_kind != 0 ? 55 : 54])(old_data);

    return result;
}
