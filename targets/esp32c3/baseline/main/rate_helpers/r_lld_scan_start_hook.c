/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void lld_rpa_renew_start(uint8_t);

typedef uint32_t scan_word_t __attribute__((__may_alias__));
typedef uint16_t scan_half_t __attribute__((__may_alias__));

typedef uintptr_t (*scan_get_config_fn)(void);
typedef uintptr_t (*scan_get_base_fn)(uint32_t);
typedef void (*scan_assert_fn)(uint32_t, const char *, uint32_t);

static uint32_t scan_load_word(uintptr_t addr)
{
    return *(const volatile scan_word_t *)addr;
}

static uint16_t scan_load_half(uintptr_t addr)
{
    return *(const volatile scan_half_t *)addr;
}

static void scan_store_half(uintptr_t addr, uint16_t value)
{
    *(volatile scan_half_t *)addr = value;
}

static uintptr_t scan_get_base(void)
{
    return ((scan_get_base_fn)r_plf_funcs_p[188 / 4])(1024);
}

uint32_t r_lld_scan_start_hook(uint32_t status, uint32_t flags,
                               uint32_t unused, uint32_t params)
{
    (void)unused;

    if (status != 0)
        return 0;

    if (*(const volatile uint8_t *)(uintptr_t)flags == 0) {
        uintptr_t env = scan_load_word((uintptr_t)lld_scan_env);

        if (env != 0) {
            uintptr_t config =
                ((scan_get_config_fn)r_ip_funcs_p[2324 / 4])();

            for (unsigned i = 0; i < 2; ++i) {
                uintptr_t entry = scan_load_word(env + 4u * i);
                if (entry == 0)
                    continue;

                uint16_t first = scan_load_half(config + 20);
                uint32_t offset =
                    90u * *(const volatile uint8_t *)(entry + 56);

                if (first != 0 && scan_load_half(config + 22) != 0) {
                    uintptr_t base = scan_get_base();
                    scan_store_half(base + offset + 12, first);

                    void **table = r_plf_funcs_p;
                    uint16_t second = scan_load_half(config + 22);
                    base = ((scan_get_base_fn)table[188 / 4])(1024);
                    scan_store_half(base + offset + 14, second);
                }

                uint16_t control = scan_load_half(config + 24);
                if (control != 0) {
                    if ((control & 0xc0u) != 0)
                        ((scan_assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_scan.c", 975);

                    uintptr_t base = scan_get_base();
                    void **table = r_plf_funcs_p;
                    uint16_t old = scan_load_half(base + offset + 22);
                    base = ((scan_get_base_fn)table[188 / 4])(1024);

                    scan_store_half(base + offset + 22,
                                    (uint16_t)((old & 0xffc0u) |
                                               (uint8_t)control));
                }
            }
        }
    }

    lld_rpa_renew_start(*(const volatile uint8_t *)((uintptr_t)params + 18));
    return 0;
}
