/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef void *alias_ptr __attribute__((__may_alias__));

typedef uint32_t (*unary_fn)(uint32_t);
typedef uint32_t (*binary_fn)(uint32_t, uint32_t);
typedef uint32_t (*range_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t);
typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_fn)(void *, uint32_t, uint32_t);
typedef void (*register_fn)(uint32_t, uint32_t, void *);
typedef void (*continue_fn)(uint32_t, uint32_t, uint32_t);

static uint16_t load_u16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static void store_u16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

uint32_t ll_connection_param_req_handler(uint32_t link_id, void *param)
{
    const uint8_t *req = param;
    const uint8_t *env = *(alias_ptr *)(llc_env + (link_id << 2));

    if (((binary_fn)r_ip_funcs_p[1656 / 4])(link_id, 1) != 0)
        return 36;

    range_fn in_range = (range_fn)r_ip_funcs_p[1512 / 4];
    if (in_range(link_id, load_u16(req + 4), load_u16(req + 2),
                 load_u16(req + 6), load_u16(req + 8)) == 0)
        return 30;

    uint32_t available = ((unary_fn)r_ip_funcs_p[1248 / 4])(5);
    if (available == 0)
        return 26;

    if (load_u16(req + 2) <= 10) {
        /* At this call site a0 still holds the previous call's result. */
        if (((unary_fn)r_ip_funcs_p[1992 / 4])(available) > 1 ||
            env[28] == 3 || env[29] == 3)
            return 35;
    }

    if ((load_u16(env + 66) & 1u) != 0) {
        uint32_t status = ((binary_fn)r_ip_funcs_p[1644 / 4])(link_id, 5);
        if (status != 0)
            return status;
    }

    uint32_t task = (link_id << 8) | 1u;
    uint8_t *proc = ((alloc_fn)r_modules_funcs_p[200 / 4])(267, task, task, 48);
    proc[4] = 5;
    ((init_fn)r_ip_funcs_p[1668 / 4])(proc, link_id, 7);

    void **ip = r_ip_funcs_p;
    *(alias_ptr *)proc = ip[1540 / 4];
    store_u16(proc + 8, load_u16(req + 2));
    store_u16(proc + 10, load_u16(req + 4));
    store_u16(proc + 12, load_u16(req + 6));
    store_u16(proc + 14, load_u16(req + 8));
    proc[39] = req[10];

    uint16_t reference = load_u16(req + 12);
    register_fn register_proc = (register_fn)ip[1660 / 4];
    store_u16(proc + 20, reference);
    store_u16(proc + 22, load_u16(req + 14));
    store_u16(proc + 24, load_u16(req + 16));
    store_u16(proc + 26, load_u16(req + 18));
    store_u16(proc + 28, load_u16(req + 20));
    store_u16(proc + 30, load_u16(req + 22));
    uint16_t last_offset = load_u16(req + 24);
    proc[45] = 0;
    proc[46] = 0;
    store_u16(proc + 32, last_offset);

    register_proc(link_id, 1, proc);
    ((continue_fn)r_ip_funcs_p[1536 / 4])(link_id, 7, 0);
    return 0;
}
