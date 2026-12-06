/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t (*address_fn)(uint32_t);
typedef uint32_t (*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(uint32_t);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_con_rx_llcp_check(uint32_t link, uint32_t con,
                                uint32_t llid, uint32_t length)
{
    uint32_t index = *(volatile uint8_t *)((uintptr_t)p_lld_env + 216u);
    uint32_t base = ((address_fn)r_plf_funcs_p[47])(4096u);
    uint16_t offset =
        *(volatile uint16_t *)(uintptr_t)(base + 20u * index + 18u);
    uint32_t msg;
    uint32_t payload;
    void **plf;

    if (llid == 3u) {
        msg = ((alloc_fn)r_modules_funcs_p[50])(
            523u, (link << 8) | 1u, 255u, (uint16_t)(length + 12u));
        *(volatile uint8_t *)(uintptr_t)(msg + 2u) = (uint8_t)length;
        plf = r_plf_funcs_p;
        *(volatile uint16_t *)(uintptr_t)(msg + 4u) = offset;
        payload = ((address_fn)plf[47])(offset);
        uint16_t event = *(volatile uint16_t *)(uintptr_t)(con + 124u);
        *(volatile uint32_t *)(uintptr_t)(msg + 8u) = payload;
        *(volatile uint16_t *)(uintptr_t)msg = event;
    } else if ((uint8_t)(llid - 1u) <= 1u) {
        msg = ((alloc_fn)r_modules_funcs_p[50])(
            525u, (link << 8) | 1u, 255u, 12u);
        plf = r_plf_funcs_p;
        *(volatile uint16_t *)(uintptr_t)msg = offset;
        payload = ((address_fn)plf[47])(offset);
        *(volatile uint32_t *)(uintptr_t)(msg + 4u) = payload;
        *(volatile uint16_t *)(uintptr_t)(msg + 8u) = (uint16_t)length;
        *(volatile uint8_t *)(uintptr_t)(msg + 10u) = (uint8_t)llid;
    } else {
        ((report_fn)r_plf_funcs_p[3])(llid, link, "lld_con.c", 2409u);
        return 1u;
    }

    ((send_fn)r_modules_funcs_p[56])(msg);
    volatile uint16_t *flags = (volatile uint16_t *)(uintptr_t)(con + 132u);
    *flags = (uint16_t)(*flags | 4u);
    return 0u;
}
