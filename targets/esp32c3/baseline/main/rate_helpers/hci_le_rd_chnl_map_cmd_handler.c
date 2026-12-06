/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint8_t * __attribute__((__may_alias__)) env_pointer;

typedef uint8_t *(*alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef const uint8_t *(*get_config_fn)(void);
typedef void (*send_fn)(void *);

uint32_t hci_le_rd_chnl_map_cmd_handler(void *link_id, void *command)
{
    const volatile alias_u16 *handle = command;
    alloc_fn allocate = (alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *response = allocate(0x1101, *handle, 0x2015, 10);

    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[56 / 4];
    const uint8_t *config = get_config();
    uintptr_t index = (uintptr_t)link_id;
    uint8_t status = 12;

    if (index < config[13]) {
        const uint8_t *env =
            *(const env_pointer *)(const void *)(llc_env + 4 * index);

        if (env != NULL && (env[68] & 3u) != 3u) {
            void *(*volatile copy)(void *, const void *, size_t) = memcpy;
            copy(response + 4, env + 8, 5);
            status = 0;
        }
    }

    *(volatile uint8_t *)response = status;
    *(volatile alias_u16 *)(void *)(response + 2) = *handle;

    ((send_fn)r_ip_funcs_p[140 / 4])(response);
    return 0;
}
