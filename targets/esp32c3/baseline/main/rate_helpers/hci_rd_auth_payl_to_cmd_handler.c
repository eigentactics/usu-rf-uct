/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef const uint8_t *(*config_fn)(void *);
typedef void (*send_fn)(void *);

uint32_t hci_rd_auth_payl_to_cmd_handler(void *link_id, void *command)
{
    const uint32_t index = (uint32_t)(uintptr_t)link_id;
    const volatile alias_u16 *handle = command;
    const uint16_t initial_handle = *handle;
    uint8_t *event = ((alloc_fn)r_modules_funcs_p[50])(
        0x1101u, initial_handle, 0x0c7bu, 6u);
    const uint8_t *config = ((config_fn)r_plf_funcs_p[14])(event);
    uint8_t status = 0x0cu;

    if (index < config[13]) {
        const uint32_t address =
            *(const alias_u32 *)(llc_env + 4u * index);

        if (address != 0u) {
            const uint8_t *link = (const uint8_t *)(uintptr_t)address;

            if ((link[68] & 3u) != 3u) {
                *(volatile alias_u16 *)(event + 4) =
                    *(const alias_u16 *)(link + 62);
                status = 0;
            }
        }
    }

    *(volatile uint8_t *)event = status;
    *(volatile alias_u16 *)(event + 2) = *handle;
    ((send_fn)r_ip_funcs_p[35])(event);
    return 0;
}
