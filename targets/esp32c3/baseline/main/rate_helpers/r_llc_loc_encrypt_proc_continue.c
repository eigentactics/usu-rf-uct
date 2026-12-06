/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*pdu_ack_fn)(void);

extern void llc_ll_pause_enc_req_pdu_send(uint32_t link_id);
extern void llc_ll_pause_enc_rsp_pdu_send(uint32_t link_id, pdu_ack_fn ack);
extern void llc_ll_enc_req_pdu_send(uint32_t link_id, uint32_t ediv,
                                   const uint8_t *rand, const uint8_t *iv,
                                   const uint8_t *skd);
extern void llc_ll_start_enc_rsp_pdu_send(uint32_t link_id, pdu_ack_fn ack);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint8_t *(*proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*state_get_fn)(uint8_t *);
typedef uint32_t (*continue_hook_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*link_fn)(uint32_t);
typedef void (*link_arg_fn)(uint32_t, uint32_t);
typedef void (*link_args_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*state_set_fn)(uint8_t *, uint32_t, uint32_t);
typedef void (*link_buffers_fn)(uint32_t, uint8_t *, uint8_t *);
typedef const uint8_t *(*config_get_fn)(void);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

#define IP(offset, type) ((type)r_ip_funcs_p[(offset) / 4u])
#define PLF(offset, type) ((type)r_plf_funcs_p[(offset) / 4u])
#define U16_AT(base, offset) (*(volatile alias_u16 *)((base) + (offset)))

static uint8_t *link_env_get(uint32_t link_id)
{
    uint32_t offset = link_id << 2;
    uint32_t addr = *(const volatile alias_u32 *)(llc_env + offset);
    return (uint8_t *)(uintptr_t)addr;
}

uint32_t r_llc_loc_encrypt_proc_continue(uint32_t link_id, uint32_t state,
                                        uint32_t status)
{
    uint8_t *env = link_env_get(link_id);
    uint8_t *proc = IP(1652, proc_get_fn)(link_id, 0);
    uint32_t current = IP(1664, state_get_fn)(proc);
    uint32_t handled = IP(2016, continue_hook_fn)(1, link_id, state, status);

    if (handled != 0)
        return handled;

    if (current != state) {
        if (state != 9 ||
            !(status == 19 || status == 8 || status == 34 ||
              (status == 26 && current == 4) ||
              (status == 6 && (current == 4 || current == 5)))) {
            IP(1372, link_args_fn)(link_id, 61, 1);
            status = 61;
        }
        goto finish;
    }

    switch (state) {
    case 0:
        IP(808, link_arg_fn)(link_id, 0);
        if (proc[58] == 0)
            goto generate;
        llc_ll_pause_enc_req_pdu_send(link_id);
        IP(1668, state_set_fn)(proc, link_id, 1);
        IP(1636, link_args_fn)(link_id, 1, 1);
        break;

    case 1:
        IP(1636, link_args_fn)(link_id, 0, 1);
        IP(1672, link_args_fn)(link_id, 1, 1);
        IP(1676, link_args_fn)(link_id, 0, 0);
        IP(928, link_arg_fn)(link_id, 0);
        IP(956, link_arg_fn)(link_id, 0);
        llc_ll_pause_enc_rsp_pdu_send(link_id, IP(1416, pdu_ack_fn));
        IP(1668, state_set_fn)(proc, link_id, 2);
        break;

    case 2:
    generate:
        IP(1412, link_fn)(link_id);
        IP(1668, state_set_fn)(proc, link_id, 3);
        break;

    case 3:
        llc_ll_enc_req_pdu_send(link_id, U16_AT(proc, 56),
                               proc + 8, proc + 40, proc + 32);
        IP(1668, state_set_fn)(proc, link_id, 4);
        IP(1676, link_args_fn)(link_id, 0, 1);
        IP(1636, link_args_fn)(link_id, proc[58] != 0 ? 2 : 1, 2);
        break;

    case 4:
        IP(1636, link_args_fn)(link_id, 0, 2);
        IP(1672, link_args_fn)(link_id, 1, 1);
        IP(1668, state_set_fn)(proc, link_id, 5);
        IP(1676, link_args_fn)(link_id, 0, 1);
        break;

    case 5:
        IP(1444, link_buffers_fn)(link_id, proc + 16, proc + 40);
        IP(1668, state_set_fn)(proc, link_id, 6);
        IP(1676, link_args_fn)(link_id, 0, 0);
        break;

    case 6:
        IP(820, link_buffers_fn)(link_id, proc + 16, proc + 32);
        IP(928, link_arg_fn)(link_id, 1);
        IP(956, link_arg_fn)(link_id, 1);
        llc_ll_start_enc_rsp_pdu_send(link_id, (pdu_ack_fn)0);
        IP(1668, state_set_fn)(proc, link_id, 8);
        IP(1676, link_args_fn)(link_id, 0, 1);
        U16_AT(env, 66) |= 0x0200u;
        break;

    case 8:
        IP(1676, link_args_fn)(link_id, 0, 0);
        goto finish;

    case 7:
    default:
        PLF(12, assert_fn)(link_id, state, "llc_encrypt.c", 684);
        status = 31;
        break;
    }

    goto report;

finish:
    {
        const uint8_t *config = PLF(56, config_get_fn)();

        if (link_id < config[13]) {
            const uint8_t *live_env = link_env_get(link_id);

            if (live_env != 0 && (live_env[68] & 3u) != 3u) {
                env[69] &= 0xF7u;
                IP(808, link_arg_fn)(link_id, 1);
                IP(1636, link_args_fn)(link_id, 2, 0);
                IP(1672, link_args_fn)(link_id, 1, 0);
                U16_AT(env, 66) = (uint16_t)((U16_AT(env, 66) & 0xFFDFu) |
                                            (status == 0 ? 0x0020u : 0u));
                IP(1552, link_fn)(link_id);
            }
        }
    }
    IP(1404, link_args_fn)(link_id, status, proc[58]);
    IP(1680, link_arg_fn)(link_id, 0);
    U16_AT(env, 66) &= 0xFDFFu;

report:
    return IP(2016, continue_hook_fn)(0, link_id, state, status);
}
