/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t g_scan_forever[];

extern void lld_scan_sched_optimize(uint32_t, int32_t);
extern uint32_t r_lld_scan_evt_start_cbk(uint32_t);

typedef uint32_t (*word_callback_t)(uint32_t);
typedef void (*assert_callback_t)(uint32_t, const char *, uint32_t);

static uint16_t read16(uintptr_t addr)
{
    return *(volatile const uint16_t *)addr;
}

static void write16(uintptr_t addr, uint16_t value)
{
    *(volatile uint16_t *)addr = value;
}

static uintptr_t scan_register_base(void)
{
    return ((word_callback_t)r_plf_funcs_p[188 / 4])(1024);
}

uint32_t r_lld_scan_evt_start_cbk_eco(uint32_t event)
{
    uintptr_t evt = event;
    uintptr_t env = ((word_callback_t)r_ip_funcs_p[2324 / 4])(event);

    if (evt != 0) {
        uint16_t limit = read16(evt + 50);
        uint32_t time = *(volatile const uint32_t *)(evt + 36);

        if (time == limit)
            ((word_callback_t)r_ip_funcs_p[2256 / 4])((uint32_t)env);

        uint16_t config = read16(env + 24);
        if (config != 0) {
            uint8_t index = *(volatile const uint8_t *)(evt + 56);
            if ((config & 0xc0u) != 0)
                ((assert_callback_t)r_plf_funcs_p[8 / 4])(0, "lld_scan.c", 975);

            uintptr_t offset = 90u * index + 22u;
            uintptr_t base = scan_register_base();
            uint16_t old = read16(base + offset);
            base = scan_register_base();
            write16(base + offset,
                    (uint16_t)((old & 0xffc0u) | (uint8_t)config));
        }

        lld_scan_sched_optimize(event, -1);
    }

    if (*(volatile const uint8_t *)g_scan_forever != 0 && evt != 0 &&
        *(volatile const uint8_t *)(evt + 60) != 2) {
        uint8_t index = *(volatile const uint8_t *)(evt + 56);
        uintptr_t base = scan_register_base();

        if (read16(base + 90u * index + 32u) != 1) {
            index = *(volatile const uint8_t *)(evt + 56);
            base = scan_register_base();
            write16(base + 90u * index + 32u, 0);
            *(volatile uint32_t *)(evt + 36) = UINT32_MAX;
        }
    }

    return r_lld_scan_evt_start_cbk(event);
}
