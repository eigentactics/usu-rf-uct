/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *llc_env[];
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t length);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id, uint32_t state);
extern void r_llc_dle_proc_err_cb(void);

/* Raw RV32 ABI declaration: the original tail call forwards a0 unchanged. */
extern uintptr_t r_ke_msg_send(void *msg);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint16_t load_u16(const unsigned char *p)
{
    return *(const volatile alias_u16 *)p;
}

static void store_u16(unsigned char *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static void store_u32(unsigned char *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

uintptr_t r_dl_upd_proc_start(uint32_t link_id)
{
    const unsigned char *env = llc_env[link_id];
    uint16_t requested = load_u16(env + 32);
    uint16_t current = load_u16(env + 20);

    if (requested == current) {
        requested = load_u16(env + 34);
        current = load_u16(env + 24);
        if (requested == current)
            return link_id;
    }

    uint32_t task = (link_id << 8) | 1u;
    unsigned char *msg = r_ke_msg_alloc(266u, task, task, 20u);

    *(volatile unsigned char *)(msg + 4) = 7u;
    r_llc_proc_state_set(msg, link_id, 0u);

    store_u32(msg, (uint32_t)(uintptr_t)&r_llc_dle_proc_err_cb);
    store_u16(msg + 8, load_u16(env + 32));
    requested = load_u16(env + 34);
    *(volatile unsigned char *)(msg + 16) = 0u;
    store_u16(msg + 10, requested);
    store_u32(msg + 12, UINT32_C(0x429000fb));

    return r_ke_msg_send(msg);
}
