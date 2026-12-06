/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern unsigned char *volatile llc_env[];

extern uint32_t r_llc_proc_id_get(uint32_t link_id, uint32_t procedure);
extern uint32_t r_llc_con_upd_param_in_range_hack(
    uint32_t link_id, uint32_t interval_max, uint32_t interval_min,
    uint32_t latency, uint32_t timeout);
extern uint32_t r_llm_le_evt_mask_check(uint32_t event);
extern uint32_t r_lld_con_count_get(void);
extern uint32_t r_llc_proc_collision_check(uint32_t link_id,
                                          uint32_t procedure);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t length);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id, uint32_t state);
extern void r_llc_rem_con_upd_proc_err_cb(void);
extern void r_llc_proc_reg(uint32_t link_id, uint32_t procedure, void *proc);
extern void r_llc_rem_con_upd_proc_continue_hack(uint32_t link_id,
                                                uint32_t state,
                                                uint32_t status);

static inline uint8_t load8(const unsigned char *p)
{
    return *(const volatile unsigned char *)p;
}

static inline uint16_t load16(const unsigned char *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline void store8(unsigned char *p, uint8_t value)
{
    *(volatile unsigned char *)p = value;
}

static inline void store16(unsigned char *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static inline void store32(unsigned char *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

uint32_t ll_connection_param_req_handler(uint32_t link_id, const void *param)
{
    unsigned char *env = llc_env[link_id];
    const unsigned char *req = param;

    if (r_llc_proc_id_get(link_id, 1) != 0)
        return 36;

    uint16_t timeout = load16(req + 8);
    uint16_t latency = load16(req + 6);
    uint16_t interval_min = load16(req + 2);
    uint16_t interval_max = load16(req + 4);

    if (r_llc_con_upd_param_in_range_hack(link_id, interval_max, interval_min,
                                         latency, timeout) == 0)
        return 30;

    if (r_llm_le_evt_mask_check(5) == 0)
        return 26;

    if (load16(req + 2) <= 10) {
        if (r_lld_con_count_get() > 1 ||
            load8(env + 28) == 3 ||
            load8(env + 29) == 3)
            return 35;
    }

    if ((load16(env + 66) & 1u) != 0) {
        uint32_t status = r_llc_proc_collision_check(link_id, 5);
        if (status != 0)
            return status;
    }

    uint32_t task = (link_id << 8) | 1u;
    unsigned char *proc = r_ke_msg_alloc(267, task, task, 48);

    store8(proc + 4, 5);
    r_llc_proc_state_set(proc, link_id, 7);
    store32(proc, (uint32_t)(uintptr_t)&r_llc_rem_con_upd_proc_err_cb);

    store16(proc + 8, load16(req + 2));
    store16(proc + 10, load16(req + 4));
    store16(proc + 12, load16(req + 6));
    store16(proc + 14, load16(req + 8));
    store8(proc + 39, load8(req + 10));
    store16(proc + 20, load16(req + 12));
    store16(proc + 22, load16(req + 14));
    store16(proc + 24, load16(req + 16));
    store16(proc + 26, load16(req + 18));
    store16(proc + 28, load16(req + 20));
    store16(proc + 30, load16(req + 22));

    uint16_t last = load16(req + 24);
    store8(proc + 45, 0);
    store8(proc + 46, 0);
    store16(proc + 32, last);

    r_llc_proc_reg(link_id, 1, proc);
    r_llc_rem_con_upd_proc_continue_hack(link_id, 7, 0);
    return 0;
}
