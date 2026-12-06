/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void *p_lld_env;
extern void *sdk_cfg_priv_opts;
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint32_t (*get_word_fn)(void);
typedef void (*action_fn)(void);
typedef void (*release_fn)(uint32_t, uint32_t);
typedef uintptr_t (*map_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*assert_values_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef int32_t log_word_t __attribute__((__may_alias__));

static uint16_t read_half(uintptr_t address)
{
    return *(volatile uint16_t *)address;
}

static void write_half(uintptr_t address, uint16_t value)
{
    *(volatile uint16_t *)address = value;
}

static uintptr_t map_rx_ring(void)
{
    return ((map_fn)r_plf_funcs_p[188 / 4])(0x1000u);
}

static int32_t log_level(void)
{
    return *(const volatile log_word_t *)(const void *)g_bt_plf_log_level;
}

uint32_t lld_update_rxbuf_handler(void)
{
    volatile uint32_t *const rx_current = (volatile uint32_t *)0x600312d0u;
    volatile uint32_t *const rx_config = (volatile uint32_t *)0x600312d4u;

    ((action_fn)r_osi_funcs_p[20 / 4])();

    const uint32_t start = ((*rx_current & 0x7fffu) - 0x1000u) / 20u;
    const uint32_t end = start + 10u;

    for (uint32_t i = start; i != end; ++i) {
        const uintptr_t offset = (i % 10u) * 20u;
        uintptr_t base = map_rx_ring();
        const uint16_t buffer = read_half(base + offset + 18u);
        base = map_rx_ring();
        const uint16_t status = read_half(base + offset);
        if ((status & 0x8000u) == 0 && buffer != 0)
            ((release_fn)r_ip_funcs_p[260 / 4])(buffer, 0);
    }

    for (;;) {
        const uint32_t buffer = ((get_word_fn)r_ip_funcs_p[252 / 4])();
        if (buffer == 0)
            break;
        ((release_fn)r_ip_funcs_p[260 / 4])(buffer, 0);
    }

    ((action_fn)r_ip_funcs_p[276 / 4])();
    uint32_t config = ((get_word_fn)r_ip_funcs_p[236 / 4])();
    if (*((const volatile uint8_t *)&sdk_cfg_priv_opts + 6) != 0)
        config += 3u;

    const uint16_t config_half = (uint16_t)config;
    if ((config_half & 0xfe00u) != 0)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld.c", 0x286eu);

    *rx_config = (*rx_config & ~0x1ffu) | config_half;
    if (log_level() > 2)
        ets_printf("RX MAX LENGTH %d\n", (int32_t)config);

    for (uint32_t i = start; i != end; ++i) {
        const uintptr_t offset = (i % 10u) * 20u;
        uintptr_t base = map_rx_ring();
        map_fn map = (map_fn)r_plf_funcs_p[188 / 4];
        const uint16_t control = read_half(base + offset + 2u);
        base = map(0x1000u);
        write_half(base + offset + 2u, control | 0x8000u);

        const uint32_t count = ((get_word_fn)r_ip_funcs_p[232 / 4])();
        if ((int32_t)i < (int32_t)(start + count)) {
            const uint32_t buffer = ((get_word_fn)r_ip_funcs_p[252 / 4])();
            if (buffer != 0) {
                base = map_rx_ring();
                write_half(base + offset + 18u, (uint16_t)buffer);
                if (i != start) {
                    base = map_rx_ring();
                    const uint16_t status = read_half(base + offset);
                    base = map_rx_ring();
                    write_half(base + offset, status & 0x7fffu);
                }
            } else {
                ((assert_values_fn)r_plf_funcs_p[12 / 4])(i, start, "lld.c", 1889);
            }
            ((volatile uint8_t *)p_lld_env)[217] = (uint8_t)i;
        } else {
            base = map_rx_ring();
            write_half(base + offset + 18u, 0);
            base = map_rx_ring();
            const uint16_t status = read_half(base + offset);
            base = map_rx_ring();
            write_half(base + offset, status | 0x8000u);
        }
    }

    map_fn map = (map_fn)r_plf_funcs_p[188 / 4];
    volatile uint8_t *env = (volatile uint8_t *)p_lld_env;
    env[216] = (uint8_t)start;
    env[257] = 0;

    const uintptr_t first_offset = start * 20u;
    uintptr_t base = map(0x1000u);
    const uint16_t first_status = read_half(base + first_offset);
    base = map_rx_ring();
    action_fn unlock = (action_fn)r_osi_funcs_p[24 / 4];
    write_half(base + first_offset, first_status & 0x7fffu);
    unlock();

    if (log_level() > 2)
        ets_printf("RXBUF Update OK\n");

    return 0;
}
