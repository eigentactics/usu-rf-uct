/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t word32 __attribute__((__may_alias__));
typedef uint16_t word16 __attribute__((__may_alias__));

#define WORD(addr) (*(volatile word32 *)(uintptr_t)(addr))
#define HALF(addr) (*(volatile word16 *)(uintptr_t)(addr))
#define BYTE(addr) (*(volatile uint8_t *)(uintptr_t)(addr))
#define SLOT(table, offset) ((table)[(offset) / 4u])

typedef uint32_t (*call1_t)(uint32_t);
typedef uint32_t (*call2_t)(uint32_t, uint32_t);
typedef uint32_t (*call4_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*report_t)(uint32_t, const char *, uint32_t);

uint32_t r_lld_scan_end(void)
{
    uint32_t result;

    /* The original leaves a0 unchanged on a path that makes no calls. */
    __asm__ volatile ("mv %0, a0" : "=r"(result) : : "memory");

    for (uint32_t i = 0; i < 2; ++i) {
        uint32_t offset = 4u * i;
        uint32_t env = WORD(lld_scan_env);
        uint32_t scan = WORD(env + offset);

        if (scan == 0)
            continue;

        result = ((call2_t)SLOT(r_ip_funcs_p, 984))(scan, 1);
        uint8_t state = BYTE(scan + 60u);

        if (state == 0) {
            ((call2_t)SLOT(r_ip_funcs_p, 1720))(scan, 0);
            result = ((call1_t)SLOT(r_ip_funcs_p, 1816))(0);

            if (BYTE(scan + 61u) == 3) {
                uint32_t cfg = ((call1_t)SLOT(r_plf_funcs_p, 240))(result);
                if (BYTE(cfg + 24u) == 0)
                    ((report_t)SLOT(r_plf_funcs_p, 8))(0, "lld_scan.c", 1258);
                ((call1_t)SLOT(r_ip_funcs_p, 1096))(i);
            }

            env = WORD(lld_scan_env);
            result = ((call1_t)SLOT(r_modules_funcs_p, 272))(
                WORD(env + offset));

            env = WORD(lld_scan_env);
            WORD(env + offset) = 0;
            BYTE(env + 12u) = (uint8_t)(BYTE(env + 12u) & ~(1u << i));
        } else if (state == 1) {
            uint32_t index = BYTE(scan + 56u);
            result = ((call1_t)SLOT(r_plf_funcs_p, 188))(1024);
            HALF(result + 90u * index + 32u) = 1;

            uint32_t reg = WORD(0x60031000u);
            WORD(0x60031000u) = (reg & 0xfeffffffu) | 0x01000000u;
            BYTE(scan + 60u) = 2;
        }
    }

    uint32_t env = WORD(lld_scan_env);
    if (BYTE(env + 12u) == 0) {
        uint32_t msg = ((call4_t)SLOT(r_modules_funcs_p, 200))(518, 0, 255, 2);
        env = WORD(lld_scan_env);
        uint8_t reason = BYTE(env + 13u);
        BYTE(msg) = 0;
        BYTE(msg + 1u) = reason;
        ((call1_t)SLOT(r_modules_funcs_p, 224))(msg);

        env = WORD(lld_scan_env);
        result = ((call1_t)SLOT(r_modules_funcs_p, 272))(env);
        WORD(lld_scan_env) = 0;
    }

    return result;
}
