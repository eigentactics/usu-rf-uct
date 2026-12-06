/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t lld_scan_env[];
extern uint8_t scan_anchor_point[];

extern uint32_t r_lld_scan_start(uint32_t, uint32_t);

typedef uint32_t (*scan_hook_fn)(uint32_t, uint8_t *, uint32_t, uint32_t);
typedef uintptr_t (*config_fn)(void);
typedef uintptr_t (*region_fn)(uint32_t);
typedef void (*report_fn)(uint32_t, const char *, uint32_t);

typedef uint16_t __attribute__((__may_alias__)) scan_u16;
typedef uint32_t __attribute__((__may_alias__)) scan_u32;

static uint16_t read16(uintptr_t address)
{
    return *(const volatile scan_u16 *)address;
}

static uint32_t read32(uintptr_t address)
{
    return *(const volatile scan_u32 *)address;
}

static void write16(uintptr_t address, uint16_t value)
{
    *(volatile scan_u16 *)address = value;
}

static void write32(uintptr_t address, uint32_t value)
{
    *(volatile scan_u32 *)address = value;
}

static void program_scan_field(uint16_t field)
{
    const uintptr_t reg = UINT32_C(0x60031364);

    if ((field & UINT32_C(0xfe00)) != 0)
        ((report_fn)r_plf_funcs_p[2])(0, "lld_scan.c", UINT32_C(0x29ed));

    write32(reg, (read32(reg) & UINT32_C(0xfffffe00)) | field);
}

uint32_t r_lld_scan_start_eco(uint32_t arg0, uint32_t arg1)
{
    uint8_t status = 12;

    if (((scan_hook_fn)r_ip_funcs_p[509])(1, &status, arg0, arg1) != 0)
        return status;

    uint32_t result = r_lld_scan_start(arg0, arg1);
    status = (uint8_t)result;

    if (result == 0) {
        uintptr_t config = ((config_fn)r_ip_funcs_p[581])();
        uint16_t field = read16(config + 32);

        if (field != 0) {
            write32(UINT32_C(0x60031124), UINT32_C(0x00010001));
            program_scan_field(field);
        } else {
            config = ((config_fn)r_plf_funcs_p[60])();
            if (read16(config + 20) != 0) {
                write32(UINT32_C(0x60031124), UINT32_C(0x00010001));
                config = ((config_fn)r_plf_funcs_p[60])();
                program_scan_field(read16(config + 20));
            }
        }

        if (status == 0 && read32((uintptr_t)lld_scan_env) != 0) {
            for (unsigned i = 0; i < 2; ++i) {
                uintptr_t env = read32((uintptr_t)lld_scan_env);
                uintptr_t scan = read32(env + 4u * i);

                if (scan != 0) {
                    uintptr_t offset =
                        90u * *(const volatile uint8_t *)(scan + 56);
                    uintptr_t read_base = ((region_fn)r_plf_funcs_p[47])(1024);
                    region_fn get_write_base = (region_fn)r_plf_funcs_p[47];
                    uint16_t control = read16(read_base + offset);
                    uintptr_t write_base = get_write_base(1024);
                    uint32_t anchor = read32(scan + 4);

                    write16(write_base + offset,
                            (uint16_t)(control & UINT32_C(0xffdf)));
                    write32((uintptr_t)scan_anchor_point + 4u * i, anchor);
                }
            }
        }
    }

    (void)((scan_hook_fn)r_ip_funcs_p[509])(0, &status, arg0, arg1);
    return status;
}
