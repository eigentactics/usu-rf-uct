/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef void (*osi_hook_t)(void);
typedef uintptr_t (*exchange_address_t)(uint32_t);
typedef void (*assert_hook_t)(int, const char *, int);
typedef void (*set_rx_count_t)(uint8_t);
typedef void (*set_rx_size_t)(uint16_t);

static int32_t log_level(void)
{
    return *(const volatile int32_t *)(uintptr_t)g_bt_plf_log_level;
}

static uint16_t read_rx_descriptor(uint32_t offset)
{
    uintptr_t base = ((exchange_address_t)r_plf_funcs_p[47])(0x1000u);
    return *(const volatile uint16_t *)(base + offset);
}

uint32_t r_lld_update_rxbuf(uint32_t size, uint32_t count)
{
    if ((int32_t)size > 272 || count - 1u > 8u) {
        if (log_level() > 0)
            ets_printf("RXBUF Update failed, SZ %d, NB %d!\n", size, count);
        return 0;
    }

    ((osi_hook_t)r_osi_funcs_p[5])();

    uint32_t old_address =
        *(const volatile uint32_t *)(uintptr_t)0x60031024u & 0x7fffu;
    uint32_t old_index = (uint8_t)((old_address - 0x1000u) / 20u);
    uint16_t old_descriptor = read_rx_descriptor(old_index * 20u);

    uint32_t next_index =
        (((const uint8_t *)p_lld_env)[217] + 1u) % 10u;
    uint32_t next_offset = next_index * 20u;

    if ((read_rx_descriptor(next_offset) & 0x8000u) == 0)
        ((assert_hook_t)r_plf_funcs_p[2])(0, "lld.c", 1788);

    ((set_rx_count_t)r_ip_funcs_p[67])((uint8_t)count);
    ((set_rx_size_t)r_ip_funcs_p[68])((uint16_t)size);

    ((uint8_t *)p_lld_env)[257] = 1;

    volatile uint32_t *const rx_control =
        (volatile uint32_t *)(uintptr_t)0x600312d0u;
    uint32_t next_address = 0x1000u + next_offset;
    uint32_t control = *rx_control;
    *rx_control = (control & 0xffff8000u) | next_address;
    control = *rx_control;
    *rx_control = (control & 0xffff7fffu) | 0x8000u;

    ((osi_hook_t)r_osi_funcs_p[6])();

    if (log_level() > 2) {
        uint32_t next_status = read_rx_descriptor(next_offset) >> 15;
        uint32_t next_buffer = read_rx_descriptor(next_offset) & 0x7fffu;
        ets_printf("RXBUF Update RXDESC: Current %04x[%d], RD %d; Jump %04x[%d], RD %d, NextPTR %04x\n", old_address, old_index,
                   (uint32_t)old_descriptor >> 15, next_address,
                   next_index, next_status, next_buffer);
    }

    return 1;
}
