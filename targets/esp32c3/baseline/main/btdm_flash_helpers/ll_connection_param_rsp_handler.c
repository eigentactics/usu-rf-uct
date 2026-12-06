/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_llc_proc_id_get(void *, uint32_t);
extern void *r_llc_proc_get(void *, uint32_t);
extern uint32_t r_llc_con_upd_param_in_range_hack(void *, uint32_t, uint32_t,
                                                  uint32_t, uint32_t);
extern void r_llc_loc_con_upd_proc_continue_hack(void *, uint32_t, uint32_t);

typedef uint16_t halfword_t __attribute__((__may_alias__));

static inline uint16_t load_halfword(const unsigned char *p)
{
    return *(const volatile halfword_t *)p;
}

static inline void store_halfword(unsigned char *p, uint16_t value)
{
    *(volatile halfword_t *)p = value;
}

uint32_t ll_connection_param_rsp_handler(void *link, void *response)
{
    const unsigned char *rsp = response;

    if (r_llc_proc_id_get(link, 0) != 5)
        return 36;

    unsigned char *proc = r_llc_proc_get(link, 0);

    uint16_t timeout = load_halfword(rsp + 8);
    uint16_t latency = load_halfword(rsp + 6);
    uint16_t rsp_min = load_halfword(rsp + 2);
    uint16_t rsp_max = load_halfword(rsp + 4);
    uint32_t status = 30;

    if (r_llc_con_upd_param_in_range_hack(link, rsp_max, rsp_min, latency,
                                          timeout) != 0) {
        status = 32;
        rsp_min = load_halfword(rsp + 2);
        uint16_t proc_min = load_halfword(proc + 8);
        if (rsp_min < proc_min)
            goto finish;

        uint16_t proc_max = load_halfword(proc + 10);
        if (rsp_min > proc_max)
            goto finish;

        rsp_max = load_halfword(rsp + 4);
        if (rsp_max > proc_max || rsp_max < proc_min)
            goto finish;

        latency = load_halfword(rsp + 6);
        if (latency != load_halfword(proc + 12))
            goto finish;

        store_halfword(proc + 8, proc_max);
        timeout = load_halfword(rsp + 8);
        uint16_t proc_timeout = load_halfword(proc + 14);
        if (proc_timeout < timeout)
            proc_timeout = timeout;

        *(volatile unsigned char *)(proc + 38) = 0;
        store_halfword(proc + 14, proc_timeout);
        uint16_t offset = load_halfword(rsp + 12);
        store_halfword(proc + 34, 0);
        store_halfword(proc + 20, offset);
        offset = load_halfword(rsp + 14);
        store_halfword(proc + 22, offset);
        status = 0;
    }

finish:
    r_llc_loc_con_upd_proc_continue_hack(link, 2, status);
    return status;
}
