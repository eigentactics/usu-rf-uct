/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern uint8_t llcp_pdu_handler[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t llcp_word __attribute__((__may_alias__));
typedef uint16_t llcp_half __attribute__((__may_alias__));

typedef void *(*llcp_alloc_fn)(uint32_t, uint32_t);
typedef uint32_t (*llcp_pack_fn)(uint8_t *, const uint8_t *, uint16_t *,
                                 uint32_t, uint32_t);
typedef void (*llcp_enqueue_fn)(void *, void *);
typedef uint32_t (*llcp_kick_fn)(uint32_t);
typedef uint32_t (*llcp_report_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_llc_llcp_send(uint32_t link_id, uint32_t pdu_addr, uint32_t callback)
{
    const uint8_t *pdu = (const uint8_t *)(uintptr_t)pdu_addr;
    const uintptr_t env_slot = (uintptr_t)llc_env + link_id * UINT32_C(4);
    const uint32_t env = *(const volatile llcp_word *)env_slot;
    uint32_t opcode;

    if (pdu == 0 || env == 0 ||
        (opcode = *(const volatile uint8_t *)pdu) > 34u) {
        llcp_report_fn report = (llcp_report_fn)r_plf_funcs_p[12 / 4];
        uint32_t detail = pdu ? *(const volatile uint8_t *)pdu : UINT16_MAX;
        return report(link_id, detail, "llc_llcp.c", 849u);
    }

    const uint8_t *entry = llcp_pdu_handler + opcode * 12u;
    uint16_t length = *(const llcp_half *)(entry + 8);
    llcp_alloc_fn alloc = (llcp_alloc_fn)r_modules_funcs_p[288 / 4];
    uint8_t *node = alloc((uint32_t)length + 12u, 2u);

    opcode = *(const volatile uint8_t *)pdu;
    *(llcp_word *)(node + 4) = callback;
    entry = llcp_pdu_handler + opcode * 12u;

    llcp_pack_fn pack = (llcp_pack_fn)r_modules_funcs_p[16 / 4];
    uint32_t status = pack(node + 9, pdu, &length, 48u,
                           *(const llcp_word *)(entry + 4));
    if (status != 0u) {
        llcp_report_fn report = (llcp_report_fn)r_plf_funcs_p[12 / 4];
        return report(status, *(const volatile uint8_t *)pdu, "llc_llcp.c", 827u);
    }

    node[8] = (uint8_t)length;
    llcp_enqueue_fn enqueue = (llcp_enqueue_fn)r_modules_funcs_p[68 / 4];
    enqueue((void *)((uintptr_t)env + 40u), node);

    llcp_kick_fn kick = (llcp_kick_fn)r_ip_funcs_p[1464 / 4];
    return kick(link_id);
}
