/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef const uint8_t *(*config_fn)(void *);
typedef int32_t (*read_rssi_fn)(uint32_t);
typedef int32_t (*adjustment_fn)(int32_t);
typedef void (*send_fn)(void *);

uint32_t hci_rd_rssi_cmd_handler(void *link, void *command)
{
    uint32_t link_id = (uint32_t)(uintptr_t)link;
    const volatile u16_alias *handle = command;
    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200 / 4];
    volatile uint8_t *event = alloc(0x1101u, *handle, 0x1405u, 6u);

    /* Preserve the value in a0 across each pair of adjacent calls. */
    config_fn get_config = (config_fn)r_plf_funcs_p[56 / 4];
    const uint8_t *config = get_config((void *)event);
    const uint8_t *connection = 0;

    if (link_id < config[13]) {
        uint32_t address = *(const u32_alias *)(llc_env + 4u * link_id);
        connection = (const uint8_t *)(uintptr_t)address;
    }

    uint8_t rssi = 0;
    if (connection == 0 || (connection[68] & 3u) == 3u) {
        event[0] = 12;
    } else {
        void **ip = r_ip_funcs_p;
        event[0] = 0;
        int32_t raw = ((read_rssi_fn)ip[904 / 4])(link_id);
        int32_t adjustment = ((adjustment_fn)r_ip_funcs_p[1268 / 4])(raw);
        rssi = (uint8_t)((uint32_t)raw + (uint32_t)(adjustment / 10));
    }

    event[4] = rssi;
    *(volatile u16_alias *)(event + 2) = *handle;
    ((send_fn)r_ip_funcs_p[140 / 4])((void *)event);
    return 0;
}
