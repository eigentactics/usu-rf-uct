/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void *bt_rf_coex_cfg_p;

extern void llc_ll_length_req_pdu_send(uint32_t, uint32_t, uint32_t,
                                        uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void *(*proc_get_fn)(uint32_t, uint32_t);
typedef uint32_t (*state_get_fn)(void *);
typedef void (*state_set_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*timer_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*unregister_fn)(uint32_t, uint32_t);
typedef uint32_t (*coex_check_fn)(void);
typedef const uint8_t *(*config_get_fn)(void);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*length_check_fn)(uint32_t, uint32_t, uint32_t,
                                    uint32_t, uint32_t);
typedef void (*length_notify_fn)(uint32_t, uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t);

#define SLOT(table, offset, type) \
    ((type)((void *volatile *)(table))[(offset) / 4u])

static uint8_t load8(const uint8_t *p, unsigned offset)
{
    return ((const volatile uint8_t *)p)[offset];
}

static uint16_t load16(const uint8_t *p, unsigned offset)
{
    return *(const volatile alias_u16 *)(p + offset);
}

static void store16(uint8_t *p, unsigned offset, uint16_t value)
{
    *(volatile alias_u16 *)(p + offset) = value;
}

static uint8_t *load_ptr(const uint8_t *p, unsigned offset)
{
    return (uint8_t *)(uintptr_t)
        *(const volatile alias_u32 *)(p + offset);
}

static uint16_t max16(uint16_t a, uint16_t b)
{
    return a > b ? a : b;
}

static uint16_t min16(uint16_t a, uint16_t b)
{
    return a < b ? a : b;
}

static void adjust_coded_time(uint8_t *proc, unsigned time_offset,
                              unsigned config_offset)
{
    const uint16_t minimum = 0x0a90;
    uint16_t time = load16(proc, time_offset);
    coex_check_fn check = SLOT(r_modules_funcs_p, 392, coex_check_fn);

    store16(proc, time_offset, max16(time, minimum));
    if (check() != 0) {
        uint16_t limit = minimum;

        if (SLOT(r_modules_funcs_p, 392, coex_check_fn)() != 0) {
            const uint8_t *limits = load_ptr(bt_rf_coex_cfg_p, 68);
            limit = max16(load16(limits, config_offset), minimum);
        }
        store16(proc, time_offset, min16(load16(proc, time_offset), limit));
    }
}

uint32_t r_llc_loc_dl_upd_proc_continue(uint32_t link_id, uint32_t status)
{
    const uint8_t *env_slot = llc_env + (link_id << 2);
    proc_get_fn get_proc = SLOT(r_ip_funcs_p, 1652, proc_get_fn);
    uint8_t *env = load_ptr(env_slot, 0);
    uint8_t *proc = get_proc(link_id, 0);
    uint32_t state = SLOT(r_ip_funcs_p, 1664, state_get_fn)(proc);

    if (state == 0) {
        SLOT(r_ip_funcs_p, 1668, state_set_fn)(proc, link_id, 1);

        if (load8(env, 28) == 3) {
            adjust_coded_time(proc, 10, 2);
            if (load8(env, 29) == 3)
                adjust_coded_time(proc, 14, 0);
        } else if (load8(env, 29) == 3) {
            adjust_coded_time(proc, 14, 0);
        } else {
            int clamp = 1;

            if ((load16(env, 66) & 0x80u) != 0) {
                const uint8_t *config =
                    SLOT(r_plf_funcs_p, 56, config_get_fn)();
                if (link_id < load8(config, 13)) {
                    const uint8_t *current_env = load_ptr(env_slot, 0);
                    if (current_env != 0 && (load8(current_env, 49) & 8u))
                        clamp = 0;
                }
            }
            if (clamp) {
                uint16_t time10 = load16(proc, 10);
                uint16_t time14 = load16(proc, 14);
                store16(proc, 10, min16(time10, 0x0848));
                store16(proc, 14, min16(time14, 0x0848));
            }
        }

        uint32_t p8 = load16(proc, 8);
        uint32_t p10 = load16(proc, 10);
        uint32_t p12 = load16(proc, 12);
        uint32_t p14 = load16(proc, 14);
        llc_ll_length_req_pdu_send(link_id, p10, p8, p14, p12);
        return SLOT(r_ip_funcs_p, 1676, timer_fn)(link_id, 0, 1);
    }

    if (state == 1) {
        SLOT(r_ip_funcs_p, 1676, timer_fn)(link_id, 0, 0);
        if (status == 0) {
            if (load8(env, 28) == 3)
                store16(proc, 10, max16(load16(proc, 10), 0x0a90));
            if (load8(env, 29) == 3)
                store16(proc, 14, max16(load16(proc, 14), 0x0a90));

            uint32_t p12 = load16(proc, 12);
            uint32_t old12 = load16(env, 22);
            uint32_t p8 = load16(proc, 8);
            uint32_t p14 = load16(proc, 14);
            uint32_t p10 = load16(proc, 10);

            if (old12 != p12 || load16(env, 20) != p8 ||
                load16(env, 26) != p14 || load16(env, 24) != p10) {
                if (SLOT(r_ip_funcs_p, 812, length_check_fn)(
                        link_id, p10, p8, p14, p12) == 0) {
                    p12 = load16(proc, 12);
                    p8 = load16(proc, 8);
                    p14 = load16(proc, 14);
                    p10 = load16(proc, 10);
                    length_notify_fn notify =
                        SLOT(r_ip_funcs_p, 1488, length_notify_fn);

                    store16(env, 22, (uint16_t)p12);
                    store16(env, 20, (uint16_t)p8);
                    store16(env, 26, (uint16_t)p14);
                    store16(env, 24, (uint16_t)p10);
                    notify(link_id, 0, p10, p8, p14, p12);
                }
            }
        }
    } else {
        report_fn report = SLOT(r_plf_funcs_p, 12, report_fn);
        uint32_t current_state = SLOT(r_ip_funcs_p, 1664, state_get_fn)(proc);
        report(link_id, current_state, "llc_dl_upd.c", 356);
    }

    if (load8(proc, 16) != 0)
        ((volatile uint8_t *)env)[69] = (uint8_t)(load8(env, 69) & 0xdfu);

    return SLOT(r_ip_funcs_p, 1680, unregister_fn)(link_id, 0);
}
