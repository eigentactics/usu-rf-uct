/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t u16_mem __attribute__((__may_alias__));
typedef uint32_t u32_mem __attribute__((__may_alias__));

static inline uint8_t load8(const void *p, unsigned offset)
{
    return *(const volatile uint8_t *)((const uint8_t *)p + offset);
}

static inline uint16_t load16(const void *p, unsigned offset)
{
    return *(const volatile u16_mem *)((const uint8_t *)p + offset);
}

static inline void store8(void *p, unsigned offset, uint8_t value)
{
    *(volatile uint8_t *)((uint8_t *)p + offset) = value;
}

static inline void store16(void *p, unsigned offset, uint16_t value)
{
    *(volatile u16_mem *)((uint8_t *)p + offset) = value;
}

static inline void store32(void *p, unsigned offset, uint32_t value)
{
    *(volatile u32_mem *)((uint8_t *)p + offset) = value;
}

static inline uint8_t *load_env(const uint8_t *slot)
{
    return (uint8_t *)(uintptr_t)*(const volatile u32_mem *)slot;
}

typedef uint32_t (*link_query_fn)(uint32_t);
typedef const void *(*config_fn)(void);
typedef uint32_t (*param_check_fn)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t);
typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*proc_init_fn)(void *, uint32_t, uint32_t);
typedef void (*send_fn)(void *);
typedef void (*status_fn)(uint32_t, uint32_t, uint32_t);

static inline uint32_t link_limit(void)
{
    const void *config = ((config_fn)r_plf_funcs_p[56 / 4])();
    return load8(config, 13);
}

uint32_t hci_le_con_upd_cmd_handler(uint32_t link_id, void *command,
                                   uint32_t opcode)
{
    const uint8_t *slot = llc_env + (link_id << 2);
    uint8_t *env = load_env(slot);
    uint8_t *current;
    uint32_t status;

    if (env != 0 && load16(command, 2) <= 10) {
        uint32_t result = ((link_query_fn)r_ip_funcs_p[1992 / 4])(link_id);
        if (result > 1 || load8(env, 28) == 3 || load8(env, 29) == 3) {
            status = 18;
            goto reply;
        }
    }

    status = 12;
    if (link_id >= link_limit())
        goto reply;
    current = load_env(slot);
    if (current == 0 || (load8(current, 68) & 3u) == 3u)
        goto reply;

    if (link_id >= link_limit() ||
        (current = load_env(slot)) == 0 ||
        (load8(current, 48) & 2u) == 0) {
        if ((load16(env, 66) & 1u) == 0) {
            status = 26;
            goto reply;
        }
    }

    if ((load8(env, 69) & 16u) != 0) {
        status = 58;
        goto reply;
    }

    status = 0;
    {
        uint32_t timeout = load16(command, 8);
        uint32_t latency = load16(command, 6);
        param_check_fn check = (param_check_fn)r_ip_funcs_p[1512 / 4];
        uint32_t interval_min = load16(command, 2);
        uint32_t interval_max = load16(command, 4);

        if (check(link_id, interval_max, interval_min, latency, timeout) == 0) {
            status = 18;
            goto reply;
        }
    }

    {
        uint32_t task = (link_id << 8) | 1u;
        void *msg = ((alloc_fn)r_modules_funcs_p[200 / 4])(267, task, task, 48);
        uint32_t interval_max, interval_min, event_max, event_min, latency;
        uint32_t callback;
        uint8_t flag = 1;

        store8(msg, 4, 5);
        ((proc_init_fn)r_ip_funcs_p[1668 / 4])(msg, link_id, 0);

        interval_max = load16(command, 4);
        callback = (uint32_t)(uintptr_t)r_ip_funcs_p[1528 / 4];
        store32(msg, 0, callback);

        /* Retail clamps the CE lengths to twice the intervals from above
           (llc_con_upd.o +0x15e..+0x17e: bgeu 2*interval, ce keeps ce). */
        event_max = load16(command, 12);
        if (event_max > 2u * interval_max)
            event_max = 2u * interval_max;
        interval_min = load16(command, 2);
        store16(msg, 18, (uint16_t)event_max);

        event_min = load16(command, 10);
        if (event_min > 2u * interval_min)
            event_min = 2u * interval_min;
        store16(msg, 16, (uint16_t)event_min);

        latency = load16(command, 6);
        store16(msg, 8, (uint16_t)interval_min);
        store16(msg, 10, (uint16_t)interval_max);
        store16(msg, 12, (uint16_t)latency);
        store16(msg, 14, load16(command, 8));

        if (link_id < link_limit() && (current = load_env(slot)) != 0)
            flag = (uint8_t)(((load8(current, 48) >> 1) & 1u) ^ 1u);

        store8(msg, 44, flag);
        store8(msg, 45, 1);
        store8(msg, 46, 1);
        ((send_fn)r_modules_funcs_p[224 / 4])(msg);

        store8(env, 69, (uint8_t)(load8(env, 69) | 16u));
    }

reply:
    ((status_fn)r_ip_funcs_p[1588 / 4])(link_id, opcode, status);
    return 0;
}
