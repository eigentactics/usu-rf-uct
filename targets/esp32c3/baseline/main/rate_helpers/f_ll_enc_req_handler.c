/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

/* Use a distinct C name so the compiler emits the external memcpy calls. */
extern void *ll_enc_req_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t __attribute__((__may_alias__)) u16_alias;
typedef uint32_t __attribute__((__may_alias__)) u32_alias;

typedef uint32_t (*get_state_fn)(uint32_t, uint32_t);
typedef uint8_t *(*get_proc_fn)(uint32_t, uint32_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*register_proc_fn)(uint32_t, uint32_t, uint8_t *);
typedef void (*init_proc_fn)(uint8_t *, uint32_t, uint32_t);
typedef void (*action_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t ll_enc_req_impl(uint32_t link_id, const uint8_t *pdu)
    __asm__("f_ll_enc_req_handler_impl")
    __attribute__((__used__, __noinline__));

static uint32_t ll_enc_req_impl(uint32_t link_id, const uint8_t *pdu)
{
    get_state_fn get_state = (get_state_fn)r_ip_funcs_p[1656 / 4];
    const uint8_t *env = (const uint8_t *)(uintptr_t)
        *(const u32_alias *)(llc_env + (link_id << 2));

    if (*(const u16_alias *)(env + 66) & 1u) {
        if (get_state(link_id, 0) != 3)
            return 36;

        ((action_fn)r_ip_funcs_p[1428 / 4])(link_id, 9, 61);
        return 0;
    }

    uint32_t next_state = 12;
    if (get_state(link_id, 1) == 0) {
        uint8_t *proc = ((alloc_fn)r_modules_funcs_p[200 / 4])(265, 1, 1, 60);
        *(volatile uint8_t *)(proc + 4) = 3;

        void **ip = r_ip_funcs_p;
        uint32_t callback = (uint32_t)(uintptr_t)ip[1440 / 4];
        register_proc_fn register_proc = (register_proc_fn)ip[1660 / 4];

        *(volatile uint8_t *)(proc + 58) = 0;
        *(volatile u32_alias *)proc = callback;
        register_proc(link_id, 1, proc);

        next_state = 10;
        ((init_proc_fn)r_ip_funcs_p[1668 / 4])(proc, link_id, 10);
    }

    if (((get_state_fn)r_ip_funcs_p[1656 / 4])(link_id, 1) != 3)
        return 36;

    uint8_t *proc = ((get_proc_fn)r_ip_funcs_p[1652 / 4])(link_id, 1);
    *(u16_alias *)(proc + 56) = *(const u16_alias *)(pdu + 10);
    ll_enc_req_copy(proc + 32, pdu + 20, 4);
    ll_enc_req_copy(proc + 40, pdu + 12, 8);
    ll_enc_req_copy(proc + 8, pdu + 1, 8);

    ((action_fn)r_ip_funcs_p[1436 / 4])(link_id, next_state, 0);
    return 0;
}

/* The original entry point also reads the incoming a1 as the PDU pointer. */
__attribute__((__naked__))
uint32_t f_ll_enc_req_handler(uint32_t link_id)
{
    __asm__("tail f_ll_enc_req_handler_impl");
}
