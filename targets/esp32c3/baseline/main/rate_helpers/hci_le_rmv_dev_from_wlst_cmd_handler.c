/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void *p_llm_env;

extern uint32_t lld_peer_rpa_to_id(uint8_t *addr, uint8_t *addr_type);
extern void lld_wl_rpa_res(uint8_t *addr, uint8_t *addr_type);
extern void lld_wl_res_rem(uint32_t index);

uint32_t hci_le_rmv_dev_from_wlst_cmd_handler(uint32_t arg0, uint32_t arg1)
{
    typedef uint32_t (*update_allowed_fn)(void);
    typedef uint32_t (*find_entry_fn)(uint8_t *, uint32_t);
    typedef void (*remove_entry_fn)(uint32_t, uint8_t *, uint32_t);
    typedef void (*command_complete_fn)(uint32_t, uint32_t);

    uint32_t status = 12;

    if (((update_allowed_fn)r_ip_funcs_p[1288 / 4])() != 0) {
        const uint8_t *cmd = (const uint8_t *)(uintptr_t)arg0;
        uint8_t addr_type = cmd[0];

        status = 18;
        if ((uint8_t)(addr_type - 2) > 252) {
            uint8_t addr[6];
            void *(*volatile copy_fn)(void *, const void *, size_t) = memcpy;
            copy_fn(addr, cmd + 1, sizeof addr);

            if (lld_peer_rpa_to_id(addr, &addr_type) == 0)
                lld_wl_rpa_res(addr, &addr_type);

            uint32_t index =
                ((find_entry_fn)r_ip_funcs_p[1224 / 4])(addr, addr_type);

            if (index <= 11) {
                uint8_t *entry_flags =
                    (uint8_t *)p_llm_env + 45 + 10 * index;
                uint8_t flags = *entry_flags;

                if (flags & 2) {
                    *entry_flags = (uint8_t)(flags & ((flags & 4) ? 0xfd : 0xfc));
                    ((remove_entry_fn)r_ip_funcs_p[704 / 4])(
                        index, addr, addr_type);
                    lld_wl_res_rem(index);
                    status = 0;
                }
            }
        }
    }

    ((command_complete_fn)r_ip_funcs_p[1208 / 4])(arg1, status);
    return 0;
}
