/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

uint32_t f_ll_enc_rsp_handler(uint32_t link_id);

/* Use a separate C name so both copies remain external calls to memcpy. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

typedef uint32_t (*get_state_fn)(uint32_t, uint32_t);
typedef uint8_t *(*get_proc_fn)(uint32_t, uint32_t);
typedef void (*proc_action_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t enc_rsp_impl(uint32_t link_id, uintptr_t pdu_addr)
    __asm__("enc_rsp_impl") __attribute__((__used__, __noinline__));

/* The original entry also consumes the incoming a1 on the local path.
 * A tail jump forwards it before any compiler-generated code can reuse it.
 */
__asm__(
    ".pushsection .text.f_ll_enc_rsp_handler,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl f_ll_enc_rsp_handler\n"
    ".type f_ll_enc_rsp_handler, @function\n"
    "f_ll_enc_rsp_handler:\n"
    "tail enc_rsp_impl\n"
    ".size f_ll_enc_rsp_handler, .-f_ll_enc_rsp_handler\n"
    ".popsection\n"
);

static uint32_t enc_rsp_impl(uint32_t link_id, uintptr_t pdu_addr)
{
    get_state_fn get_state = (get_state_fn)r_ip_funcs_p[1656 / 4];
    uint32_t env_slot = (uint32_t)(uintptr_t)llc_env + (link_id << 2);
    uintptr_t env_addr = *(const alias_u32 *)(uintptr_t)env_slot;
    uint16_t flags = *(const alias_u16 *)(env_addr + 66u);
    uint32_t local = flags & 1u;

    if (get_state(link_id, local ? 0u : 1u) != 3u)
        return 36u;

    if (!local) {
        ((proc_action_fn)r_ip_funcs_p[1436 / 4])(link_id, 19u, 61u);
    } else {
        uint8_t *proc = ((get_proc_fn)r_ip_funcs_p[1652 / 4])(link_id, 0u);
        const uint8_t *pdu = (const uint8_t *)pdu_addr;

        copy_bytes(proc + 36, pdu + 9, 4);
        copy_bytes(proc + 48, pdu + 1, 8);
        ((proc_action_fn)r_ip_funcs_p[1428 / 4])(link_id, 4u, 0u);
    }

    return 0u;
}
