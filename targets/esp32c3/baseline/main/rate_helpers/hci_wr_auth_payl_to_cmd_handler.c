/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *(*alloc_complete_fn)(uint32_t, uint32_t, uint32_t,
                                      uint32_t);
typedef const uint8_t *(*get_config_fn)(void);
typedef uint8_t (*set_timeout_fn)(uint32_t, uint16_t);
typedef void (*send_complete_fn)(void *);

static uint16_t load_u16(const void *address)
{
    uint16_t value;
    __builtin_memcpy(&value, address, sizeof value);
    return value;
}

uint32_t hci_wr_auth_payl_to_cmd_handler(void *link_id_arg, void *command)
{
    uint32_t link_id = (uint32_t)(uintptr_t)link_id_arg;
    const uint8_t *params = command;
    alloc_complete_fn alloc_complete =
        (alloc_complete_fn)r_modules_funcs_p[200 / 4];
    uint8_t *complete = alloc_complete(0x1101, load_u16(params), 0x0c7c, 4);

    get_config_fn get_limits = (get_config_fn)r_plf_funcs_p[56 / 4];
    const uint8_t *limits = get_limits();
    uint8_t status = 0x0c;

    if (link_id < limits[13]) {
        const uint8_t *link;
        __builtin_memcpy(&link, llc_env + 4u * link_id, sizeof link);

        if (link != 0 && (link[68] & 3u) != 3u) {
            get_config_fn get_features =
                (get_config_fn)r_plf_funcs_p[240 / 4];
            if (get_features()[32] != 0) {
                set_timeout_fn set_timeout =
                    (set_timeout_fn)r_ip_funcs_p[1556 / 4];
                status = set_timeout(link_id, load_u16(params + 2));
            }
        }
    }

    complete[0] = status;
    uint16_t handle = load_u16(params);
    __builtin_memcpy(complete + 2, &handle, sizeof handle);

    send_complete_fn send_complete =
        (send_complete_fn)r_ip_funcs_p[140 / 4];
    send_complete(complete);
    return 0;
}
