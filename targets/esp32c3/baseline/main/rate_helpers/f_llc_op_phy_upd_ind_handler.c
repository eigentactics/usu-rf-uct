/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uint16_t env_half_t __attribute__((__may_alias__));

typedef const uint8_t *(*config_fn)(void *, void *, uint32_t);
typedef void (*complete_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*busy_fn)(uint32_t, uint32_t);
typedef uint32_t (*state_fn)(void *);
typedef void (*register_fn)(uint32_t, uint32_t, void *);
typedef void (*continue_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

static void *const volatile *load_table(void **const volatile *source)
{
    return *source;
}

uint32_t f_llc_op_phy_upd_ind_handler(void *arg0, void *param, uint32_t dest)
{
    const uint32_t link = dest >> 8;
    const volatile env_word_t *const slot =
        (const volatile env_word_t *)(llc_env + 4u * link);
    const volatile uint8_t *const msg = param;

    config_fn config = (config_fn)load_table(&r_plf_funcs_p)[56 / 4];
    const volatile uint8_t *const env =
        (const volatile uint8_t *)(uintptr_t)*slot;
    const volatile uint8_t *const cfg = config(arg0, param, dest);

    const volatile uint8_t *current;
    if (link >= cfg[13] ||
        (current = (const volatile uint8_t *)(uintptr_t)*slot) == 0 ||
        (current[68] & 3u) == 3u) {
        if (msg[14] != 0) {
            void *const volatile *ip = load_table(&r_ip_funcs_p);
            uint32_t rx = env[29];
            uint32_t tx = env[28];
            complete_fn complete = (complete_fn)ip[1604 / 4];
            uint32_t status = env[70];

            complete(link, status, tx, rx);
        }
        return 0;
    }

    busy_fn busy = (busy_fn)load_table(&r_ip_funcs_p)[1656 / 4];
    if (busy(link, 0) != 0)
        return 2;

    state_fn state = (state_fn)load_table(&r_ip_funcs_p)[1664 / 4];
    if ((*(const volatile env_half_t *)(env + 66) & 16u) != 0 &&
        state(param) == 0)
        return 2;

    state = (state_fn)load_table(&r_ip_funcs_p)[1664 / 4];
    if (state(param) != 0) {
        state = (state_fn)load_table(&r_ip_funcs_p)[1664 / 4];
        if (state(param) != 1) {
            assert_fn report = (assert_fn)load_table(&r_plf_funcs_p)[12 / 4];

            state = (state_fn)load_table(&r_ip_funcs_p)[1664 / 4];
            uint32_t observed = state(param);
            report(link, observed, "llc_phy_upd.c", 1518);
        }
    }

    register_fn register_proc =
        (register_fn)load_table(&r_ip_funcs_p)[1660 / 4];
    register_proc(link, 0, param);

    void *const volatile *ip = load_table(&r_ip_funcs_p);
    continue_fn continue_proc = (continue_fn)ip[1608 / 4];
    state = (state_fn)ip[1664 / 4];
    uint32_t next = state(param);
    continue_proc(link, next, 0);

    return 1;
}
