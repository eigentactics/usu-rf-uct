/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern uint32_t r_llc_rem_encrypt_proc_continue(void *, uint32_t, uint32_t);
extern void llc_ll_start_enc_rsp_pdu_send(uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint8_t *(*proc_get_fn)(uint32_t, uint32_t);
typedef volatile alias_u16 *(*mask_get_fn)(uint8_t *);
typedef uint32_t (*state_get_fn)(uint8_t *);
typedef const uint8_t *(*config_get_fn)(void);
typedef void (*link_fn)(uint32_t);
typedef void (*link_arg_fn)(uint32_t, uint32_t);
typedef void (*link_args_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*link_result_fn)(uint32_t, uint32_t);

#define IP_FN(offset, type) ((type)r_ip_funcs_p[(offset) / 4u])
#define PLF_FN(offset, type) ((type)r_plf_funcs_p[(offset) / 4u])

uint32_t r_llc_rem_encrypt_proc_continue_eco(void *link, uint32_t expected_state,
                                             uint32_t status)
{
    const uint32_t link_id = (uint32_t)(uintptr_t)link;
    const volatile alias_u32 *const env_slot =
        (const volatile alias_u32 *)(llc_env + (link_id << 2));
    uint8_t *const saved_env = (uint8_t *)(uintptr_t)*env_slot;
    uint8_t *const proc = IP_FN(1652, proc_get_fn)(link_id, 1u);
    volatile alias_u16 *const mask = IP_FN(2320, mask_get_fn)(proc);
    const uint32_t link_bit = UINT32_C(1) << (link_id & 31u);

    if (IP_FN(1664, state_get_fn)(proc) != expected_state) {
        *mask = (uint16_t)(*mask & ~link_bit);
    } else {
        const uint32_t state = IP_FN(1664, state_get_fn)(proc);

        if (state == 16u) {
            volatile alias_u16 *const flags =
                (volatile alias_u16 *)(saved_env + 66);

            IP_FN(1676, link_args_fn)(link_id, 1u, 0u);
            IP_FN(956, link_arg_fn)(link_id, 1u);
            llc_ll_start_enc_rsp_pdu_send(link_id, 0u);
            *mask = (uint16_t)(*mask & ~link_bit);

            const uint8_t *const config = PLF_FN(56, config_get_fn)();
            if (link_id < config[13]) {
                const uint8_t *const current_env =
                    (const uint8_t *)(uintptr_t)*env_slot;

                if (current_env != 0 && (current_env[68] & 3u) != 3u) {
                    IP_FN(808, link_arg_fn)(link_id, 1u);
                    IP_FN(1636, link_args_fn)(link_id, 2u, 0u);

                    const uint32_t notify = proc[58];
                    if (status == 0u || notify != 0u)
                        IP_FN(1404, link_args_fn)(link_id, status, notify);

                    *flags = (uint16_t)((*flags & ~UINT32_C(0x20)) |
                                        (status == 0u ? 0x20u : 0u));
                    IP_FN(1552, link_fn)(link_id);
                    IP_FN(1672, link_args_fn)(link_id, 0u, 0u);
                }
            }

            const uint32_t result = IP_FN(1680, link_result_fn)(link_id, 1u);
            *flags = (uint16_t)(*flags & ~UINT32_C(0x200));
            return result;
        }

        if (state == 18u)
            *mask = (uint16_t)(*mask & ~link_bit);
    }

    return r_llc_rem_encrypt_proc_continue(link, expected_state, status);
}
