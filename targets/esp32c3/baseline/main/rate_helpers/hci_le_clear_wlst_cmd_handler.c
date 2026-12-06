/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void *p_llm_env;
extern void lld_wl_res_rem(uint8_t index);

typedef uint32_t (*clear_allowed_fn)(uint32_t, uint32_t);
typedef void (*remove_entry_fn)(uint8_t, const uint8_t *, uint8_t);
typedef void (*command_complete_fn)(uint32_t, uint8_t);

uint32_t hci_le_clear_wlst_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    uint8_t status = 12;
    clear_allowed_fn clear_allowed = (clear_allowed_fn)r_ip_funcs_p[322];

    if (clear_allowed(arg0, arg1) != 0) {
        for (uint8_t index = 0; index < 12; ++index) {
            uint8_t *entry = (uint8_t *)p_llm_env + 36u + 10u * index;
            uint8_t flags = entry[9];

            if ((flags & 1u) == 0)
                continue;

            entry[9] = (uint8_t)(flags & ((flags & 4u) ? 0xfdu : 0xfcu));

            remove_entry_fn remove_entry = (remove_entry_fn)r_ip_funcs_p[176];
            remove_entry(index, entry, entry[8]);
            lld_wl_res_rem(index);
        }
        status = 0;
    }

    command_complete_fn command_complete = (command_complete_fn)r_ip_funcs_p[302];
    command_complete(arg1, status);
    return 0;
}
