/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t lld_scan_max_aux_dur_tab[];
extern uint8_t rwip_priority[];
extern void *sdk_cfg_priv_opts;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile scan_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile scan_u32 *)addr;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile scan_u16 *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile scan_u32 *)addr = value;
}

typedef uint32_t (*scan_hook_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*scan_result_fn)(uint32_t);
typedef uint32_t (*scan_insert_fn)(uintptr_t);
typedef void (*scan_fallback_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*scan_stop_fn)(uint32_t);
typedef uintptr_t (*scan_base_fn)(uint32_t);
typedef uintptr_t (*scan_config_fn)(void);
typedef void (*scan_check_fn)(uint32_t, const char *, uint32_t);

static inline uintptr_t exchange_address(uint32_t offset)
{
    return ((scan_base_fn)r_plf_funcs_p[188 / 4])(1024) + offset;
}

static inline void scan_check(uint32_t line)
{
    ((scan_check_fn)r_plf_funcs_p[8 / 4])(0, "lld_scan.c", line);
}

uint32_t r_lld_scan_sched(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    uintptr_t env = load32((uintptr_t)lld_scan_env);
    uintptr_t scan = load32(env + index * 4u);
    uint32_t descriptor_offset = 90u * load8(scan + 56);
    uint32_t result =
        ((scan_hook_fn)r_ip_funcs_p[2044 / 4])(1, index, arg1, arg2);

    if (result != 0)
        return result;

    if (load8(scan + 62) == 1) {
        /* r_ip_funcs_p[454] = r_sch_slice_bg_remove(arg): retail passes a0 = the hook's
           result, which is 0 here. */
        ((scan_result_fn)r_ip_funcs_p[1816 / 4])(result);

        uint32_t start = load32(scan + 72);
        uint32_t rate = load8(scan + 85);
        uint8_t priority = load8(scan + 22);
        store32(scan + 4, start);
        store32(scan + 8, load32(scan + 76));

        uint32_t aux = load16((uintptr_t)lld_scan_max_aux_dur_tab + 2u * rate);
        uint32_t duration = load32(scan + 80);
        uint32_t margin = load16((uintptr_t)&sdk_cfg_priv_opts + 50u);
        store32(scan + 16, 2u * (aux + duration) + margin);

        uint8_t min_priority = load8((uintptr_t)rwip_priority + 2);
        uint8_t priority_flags = load8((uintptr_t)rwip_priority + 3);
        store8(scan + 22, priority < min_priority ? min_priority : priority);
        store16(scan + 20, (uint16_t)(0x2000u | (priority_flags & 0x0fu)));

        if (((scan_insert_fn)r_ip_funcs_p[1712 / 4])(scan) == 0) {
            rate = load8(scan + 85);
            duration = load32(scan + 80);
            uint32_t rate_bits = rate << 4;
            if ((rate_bits & ~0x30u) != 0)
                scan_check(447);

            uint16_t word = load16(exchange_address(descriptor_offset + 4));
            store16(exchange_address(descriptor_offset + 4),
                    (uint16_t)((word & ~0x30u) | rate_bits));

            aux = load16((uintptr_t)lld_scan_max_aux_dur_tab + 2u * rate);
            uint32_t rounded_duration = duration + 624u;
            uint32_t slots = (rounded_duration + aux) / 625u;
            store16(exchange_address(descriptor_offset + 32), (uint8_t)slots);

            uint16_t offset = (uint16_t)(1650u - load16(scan + 54));
            if ((offset & 0xf800u) != 0)
                scan_check(1728);

            word = load16(exchange_address(descriptor_offset + 40));
            store16(exchange_address(descriptor_offset + 40),
                    (uint16_t)((word & 0xf800u) | offset));

            uintptr_t window_addr = exchange_address(descriptor_offset + 26);
            if (duration < 0x4000u)
                store16(window_addr, (uint16_t)((duration + 1u) >> 1));
            else
                store16(window_addr,
                        (uint16_t)(0x8000u | (uint8_t)(rounded_duration / 625u)));

            uint32_t channel_bits = (uint32_t)load8(scan + 84) << 10;
            if ((channel_bits & 0x30000u) != 0)
                scan_check(1589);

            word = load16(exchange_address(descriptor_offset + 38));
            store16(exchange_address(descriptor_offset + 38),
                    (uint16_t)((word & 0x03ffu) | channel_bits));

            if (load8(scan + 111) != 255)
                store16(exchange_address(descriptor_offset + 20), 0);

            if (load8(scan + 61) == 3 && load8(scan + 57) == 1) {
                word = load16(exchange_address(descriptor_offset));
                store16(exchange_address(descriptor_offset),
                        (uint16_t)((word & ~0x1fu) | 10u));
            }

            store8(scan + 67, 0);
            goto finish;
        }

        if (load8(scan + 61) == 3) {
            uintptr_t config = ((scan_config_fn)r_plf_funcs_p[240 / 4])();
            if (load8(config + 24) == 0)
                scan_check(2432);

            ((scan_stop_fn)r_ip_funcs_p[1096 / 4])(index);
            store8(scan + 62, 0);
            store8(scan + 61, 0);
        }
    }

    ((scan_fallback_fn)r_ip_funcs_p[1952 / 4])(index, arg1, arg2);

finish:
    return ((scan_hook_fn)r_ip_funcs_p[2044 / 4])(0, index, arg1, arg2);
}
