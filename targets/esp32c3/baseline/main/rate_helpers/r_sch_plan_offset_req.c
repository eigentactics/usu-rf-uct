/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t g_time_msb[];
extern uint8_t g_conflict_elt[];
extern uint8_t sch_plan_env[];

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline uint32_t load32(const void *base, unsigned offset)
{
    return *(const alias_u32 *)((const uint8_t *)base + offset);
}

static inline uint16_t load16(const void *base, unsigned offset)
{
    return *(const alias_u16 *)((const uint8_t *)base + offset);
}

static inline void store32(void *base, unsigned offset, uint32_t value)
{
    *(alias_u32 *)((uint8_t *)base + offset) = value;
}

typedef uint32_t (*offset_hook_fn)(uint32_t, uint8_t *, uint32_t,
                                   uint32_t, uint32_t, void *);
typedef uint64_t (*clock_fn)(void);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*wrap_update_fn)(void);
typedef uint32_t (*offset_max_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t r_sch_plan_offset_req(uint32_t mode, uint32_t alternate,
                               uint32_t request_addr, void *params)
{
    uint8_t status = 0;
    offset_hook_fn hook = (offset_hook_fn)r_ip_funcs_p[2148 / 4];

    if (hook(1, &status, mode, alternate, request_addr, params) != 0)
        return status;

    uint8_t *request = (uint8_t *)(uintptr_t)request_addr;
    const int use_alternate = mode == 0 && alternate != 0;
    uint32_t width;
    uint32_t handle;
    uint32_t parity;

    if (mode == 1) {
        width = load32(params, 4);
        handle = load16(params, 12);
        parity = 0;
    } else {
        width = load32(request, use_alternate ? 12 : 8);
        handle = load16(request, 16);
        parity = request[19];
    }

    uint64_t clock = ((clock_fn)r_modules_funcs_p[708 / 4])();
    uint8_t time_msb = (uint8_t)((clock >> 27) & 1u);

    if (width == 0)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0, "sch_plan.c", 204);

    uint8_t old_time_msb = g_time_msb[0];
    store32(g_conflict_elt, 0, 0);
    if (old_time_msb != 0 && time_msb == 0)
        ((wrap_update_fn)r_ip_funcs_p[1756 / 4])();
    g_time_msb[0] = time_msb;

    uint32_t interval = mode == 1 ? load32(params, 0) : load32(request, 20);
    if (interval == 0 || width == 0)
        return 1;

    uint32_t candidate = mode == 1 ? load32(params, 8) : parity;
    uint32_t head = load32(sch_plan_env, 0);
    uint32_t node_addr = head;
    uint32_t conflict = 0;

    while (node_addr != 0 && candidate < interval) {
        const uint8_t *node = (const uint8_t *)(uintptr_t)node_addr;
        uint32_t length = load32(node, use_alternate ? 16 : 12);
        uint32_t node_interval = load32(node, 4);
        uint32_t period;
        uint32_t start, end, node_start, node_end, node_next;

        if (node_interval == 0 || length == 0 || load16(node, 20) == handle)
            goto next_node;

        period = interval < node_interval ? interval : node_interval;
        if (period < length + width) {
            if (conflict != 0)
                store32(g_conflict_elt, 0, conflict);
            return 3;
        }

        if (interval % period != 0 || node_interval % period != 0)
            goto next_node;

        node_start = load32(node, 8) % period;
        start = candidate % period;
        end = (width - 1u) + start;
        node_next = length + node_start;
        node_end = node_next - 1u;

        if (start < node_start) {
            if (end >= node_start || end >= node_end)
                goto overlap;
        } else {
            if (node_end >= start)
                goto overlap;
            if (end < node_start) {
                if (node_start == start && end >= node_end)
                    goto overlap;
            } else {
                if (node_end >= end || node_start == start)
                    goto overlap;
            }
        }

        if (node_end >= period && node_end % period >= start)
            goto overlap;
        if (end < period || end % period < node_start)
            goto next_node;

    overlap:
        if (mode == 1) {
            conflict = node_addr;
            candidate = interval;
        } else {
            uint32_t next = node_next % period;
            while (candidate >= next)
                next += period;
            if ((next & 1u) != (uint32_t)(parity != 0))
                ++next;
            candidate = next;
        }
        node_addr = head;
        continue;

    next_node:
        node_addr = load32(node, 0);
    }

    if (conflict != 0)
        store32(g_conflict_elt, 0, conflict);

    if (candidate >= interval) {
        status = 3;
    } else if (mode == 0) {
        offset_max_fn calc = (offset_max_fn)r_ip_funcs_p[1768 / 4];
        uint32_t current_handle = load16(request, 16);
        uint32_t current_interval = load32(request, 20);
        store32(request, 24, candidate);
        uint32_t maximum = calc(current_interval, width, candidate,
                                current_handle);
        store32(request, 28, maximum);
    }

    hook = (offset_hook_fn)r_ip_funcs_p[2148 / 4];
    hook(0, &status, mode, alternate, request_addr, params);
    return status;
}
