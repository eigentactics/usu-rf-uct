/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t rwip_env[];
extern uint8_t rwip_param[];
extern uint8_t rwip_prog_delay[];

/* The relocations address the configuration symbol itself, not a pointee. */
extern uint8_t priv_opts[] __asm__("sdk_cfg_priv_opts");

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

typedef uint8_t *(*get_config_fn)(void);
typedef uint32_t (*get_flag_fn)(void);
typedef uint32_t (*register_event_fn)(uint32_t, void *);
typedef void (*clear_event_fn)(uint32_t);
typedef uint32_t (*convert_delay_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*param_get_fn)(uint32_t, uint8_t *, void *);
typedef param_get_fn param_get_slot __attribute__((__may_alias__));

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define ENV16(off) (*(volatile u16_alias *)(void *)(rwip_env + (off)))
#define ENV32(off) (*(volatile u32_alias *)(void *)(rwip_env + (off)))
#define ENV8(off)  (*(volatile uint8_t *)(rwip_env + (off)))

static uint32_t get_param(uint32_t id, uint8_t *len, void *out)
{
    return (*(param_get_slot *)(void *)rwip_param)(id, len, out);
}

static uint16_t config_u16(unsigned offset)
{
    return *(const u16_alias *)(const void *)(priv_opts + offset);
}

uint32_t r_rwip_driver_init(uint32_t mode)
{
    if (mode == 0) {
        uint8_t *cfg = ((get_config_fn)r_plf_funcs_p[60])();

        if (cfg[32] != 0) {
            void **modules = r_modules_funcs_p;
            ((register_event_fn)modules[64])(2, modules[165]);
        }

        if (priv_opts[69] != 0) {
            MMIO32(0x6003138c) = 0x80;
            MMIO32(0x6003138c) = 0x100;
            MMIO32(0x6003138c) = 0x1000;
        }

        MMIO32(0x6003100c) |= UINT32_C(0x1180);
        ((clear_event_fn)r_modules_funcs_p[173])(256);

        cfg = ((get_config_fn)r_plf_funcs_p[60])();
        if (cfg[25] == 0)
            return (uint32_t)(uintptr_t)cfg;

        ((register_event_fn)r_modules_funcs_p[64])(14, r_ip_funcs_p[147]);
        return ((register_event_fn)r_modules_funcs_p[64])(13, r_ip_funcs_p[171]);
    }

    uint32_t result = (uint8_t)(mode - 1u);
    if (result > 1)
        return result;

    struct {
        uint8_t len;
        uint8_t enabled;
        uint16_t delay13;
        uint16_t delay14;
        uint16_t delay15;
    } local;

    ENV32(8) = UINT32_MAX;
    ENV32(0) = UINT32_MAX;
    ENV32(4) = UINT32_MAX;
    local.enabled = 0;
    ENV16(22) = 0;

    MMIO32(0x60031000) |= UINT32_C(0x80000000);
    while (MMIO32(0x60031000) & UINT32_C(0x80000000)) {
    }

    local.len = 1;
    if (get_param(17, &local.len, &local.enabled) != 0)
        local.enabled = 0;

    uint8_t *cfg = ((get_config_fn)r_plf_funcs_p[14])();
    uint32_t enabled;
    if (cfg[14] == 1) {
        enabled = ((get_flag_fn)r_plf_funcs_p[13])();
        local.enabled = (uint8_t)enabled;
    } else {
        enabled = 0;
        local.enabled = 0;
    }

    if (enabled == 0) {
        ((clear_event_fn)r_modules_funcs_p[173])(256);
    } else {
        ENV8(24) = priv_opts[7];

        local.len = 2;
        if (get_param(46, &local.len, rwip_env + 20) != 0)
            ENV16(20) = 400;

        local.len = 2;
        ENV32(12) = 0;
        if (get_param(15, &local.len, &local.delay15) != 0)
            local.delay15 = config_u16(28);

        local.len = 2;
        if (get_param(14, &local.len, &local.delay14) != 0)
            local.delay14 = config_u16(30);

        local.len = 2;
        if (get_param(13, &local.len, &local.delay13) != 0)
            local.delay13 = config_u16(32);

        local.delay15 = (uint16_t)((convert_delay_fn)r_modules_funcs_p[169])(
            (uint32_t)local.delay15 << 1);
        local.delay14 = (uint16_t)((convert_delay_fn)r_modules_funcs_p[169])(
            (uint32_t)local.delay14 << 1);
        local.delay13 = (uint16_t)((convert_delay_fn)r_modules_funcs_p[169])(
            (uint32_t)local.delay13 << 1);

        uint32_t packed14 = (uint32_t)local.delay14 << 10;
        uint32_t packed13 = local.delay13;

        if (packed14 & UINT32_C(0x03e00000))
            ((assert_fn)r_plf_funcs_p[2])(0, "rwip_driver.c", 309);
        if (packed13 & UINT32_C(0xfc00))
            ((assert_fn)r_plf_funcs_p[2])(0, "rwip_driver.c", 310);

        MMIO32(0x6004200c) = packed14 | packed13 | (packed13 << 21);

        uint32_t max_delay = local.delay13;
        if (max_delay < local.delay15)
            max_delay = local.delay15;
        if (max_delay < local.delay14)
            max_delay = local.delay14;
        ENV32(16) = max_delay;

        uint32_t reg = MMIO32(0x60042000);
        MMIO32(0x60042000) = (reg & UINT32_C(0x7fffffff))
                            | (((uint32_t)ENV8(24) ^ 1u) << 31);
    }

    local.len = 1;
    result = get_param(24, &local.len, rwip_prog_delay);
    if (result != 0)
        rwip_prog_delay[0] = priv_opts[44];
    return result;
}
