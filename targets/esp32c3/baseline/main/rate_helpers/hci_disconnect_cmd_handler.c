/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void *sdk_cfg_priv_opts;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef const volatile uint8_t *(*get_config_fn)(void *, uint32_t, uint32_t);
typedef void (*command_status_fn)(uint32_t, uint32_t, uint32_t);
typedef volatile uint8_t *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t,
                                         uint32_t);
typedef void (*proc_register_fn)(volatile uint8_t *, uint32_t, uint32_t);
typedef void (*msg_send_fn)(volatile uint8_t *);

uint32_t hci_disconnect_cmd_handler(void *arg0, uint32_t arg1, uint32_t arg2)
{
    uint32_t link = (uint32_t)(uintptr_t)arg0;
    uintptr_t slot = (uintptr_t)llc_env + (link << 2);
    volatile uint8_t *saved_env =
        (volatile uint8_t *)(uintptr_t)*(const volatile alias_u32 *)slot;
    const volatile uint8_t *config =
        ((get_config_fn)r_plf_funcs_p[56 / 4])(arg0, arg1, arg2);
    volatile uint8_t *live_env;
    uint32_t status;

    if (link >= config[13] ||
        (live_env = (volatile uint8_t *)(uintptr_t)
                        *(const volatile alias_u32 *)slot) == 0 ||
        (live_env[68] & 3u) == 3u) {
        uint16_t options = *(const volatile alias_u16 *)
            ((uintptr_t)&sdk_cfg_priv_opts + 14u);
        status = (options & 0x40u) ? 0u : 12u;
    } else if (saved_env[69] & 1u) {
        status = 58u;
    } else {
        uint32_t task = (link << 8) | 1u;
        volatile uint8_t *msg =
            ((msg_alloc_fn)r_modules_funcs_p[200 / 4])(264u, task, task, 12u);

        msg[4] = 1u;
        ((proc_register_fn)r_ip_funcs_p[1668 / 4])(msg, link, 0u);
        *(volatile alias_u32 *)msg =
            (uint32_t)(uintptr_t)r_ip_funcs_p[1384 / 4];

        uint8_t reason = *(const volatile uint8_t *)((uintptr_t)arg1 + 2u);
        msg[8] = reason;
        msg[9] = (reason == 19u) ? 22u : reason;
        ((msg_send_fn)r_modules_funcs_p[224 / 4])(msg);
        saved_env[69] = (uint8_t)(saved_env[69] | 1u);
        status = 0u;
    }

    ((command_status_fn)r_ip_funcs_p[1588 / 4])(link, arg2, status);
    return 0u;
}
