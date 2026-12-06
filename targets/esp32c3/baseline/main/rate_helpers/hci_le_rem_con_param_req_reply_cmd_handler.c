/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

typedef const uint8_t *(*platform_get_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*param_check_fn)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t);
typedef uint8_t *(*proc_get_fn)(uint32_t, uint32_t);
typedef void (*proc_continue_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*reply_complete_fn)(uint32_t, uint32_t, uint32_t);

typedef uint16_t halfword_alias __attribute__((__may_alias__));
typedef uint8_t *env_ptr_alias __attribute__((__may_alias__));

static uint16_t load_halfword(const uint8_t *p)
{
    return *(const volatile halfword_alias *)p;
}

static void raise_halfword(uint8_t *p, uint16_t minimum)
{
    uint16_t current = load_halfword(p);
    *(volatile halfword_alias *)p = current < minimum ? minimum : current;
}

uint32_t hci_le_rem_con_param_req_reply_cmd_handler(void *link_arg,
                                                    uint32_t params_arg,
                                                    uint32_t opcode)
{
    uint32_t link = (uint32_t)(uintptr_t)link_arg;
    const uint8_t *params = (const uint8_t *)(uintptr_t)params_arg;
    const uint8_t *config =
        ((platform_get_fn)r_plf_funcs_p[56 / 4])(link_arg, params_arg, opcode);
    uint32_t status = 12;

    if (link < config[13]) {
        const uint8_t *env =
            *(const env_ptr_alias *)(llc_env + 4u * link);

        if (env != 0 && (env[68] & 3u) != 3u) {
            param_check_fn check = (param_check_fn)r_ip_funcs_p[1512 / 4];
            uint16_t interval_min = load_halfword(params + 2);
            uint16_t timeout = load_halfword(params + 8);
            uint16_t latency = load_halfword(params + 6);
            uint16_t interval_max = load_halfword(params + 4);

            if (check(link, interval_max, interval_min, latency, timeout) == 0) {
                status = 32;
            } else {
                uint8_t *proc = ((proc_get_fn)r_ip_funcs_p[1652 / 4])(link, 1);
                if (proc != 0) {
                    raise_halfword(proc + 10, load_halfword(params + 4));
                    raise_halfword(proc + 8, load_halfword(params + 2));
                    raise_halfword(proc + 14, load_halfword(params + 8));
                    ((proc_continue_fn)r_ip_funcs_p[1536 / 4])(link, 8, 0);
                    status = 0;
                }
            }
        }
    }

    ((reply_complete_fn)r_ip_funcs_p[1584 / 4])(link, opcode, status);
    return 0;
}
