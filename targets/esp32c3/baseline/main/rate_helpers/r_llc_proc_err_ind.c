/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;

typedef uint32_t alias_word __attribute__((__may_alias__));
typedef uint32_t (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*proc_error_fn)(uint32_t, uint32_t, uint32_t);

static inline uint32_t load_word(uintptr_t address)
{
    return *(const volatile alias_word *)address;
}

uint32_t r_llc_proc_err_ind(uint32_t link_id, uint32_t proc_id,
                            uint32_t error, uint32_t param)
{
    const uintptr_t env =
        load_word((uintptr_t)llc_env + ((uintptr_t)link_id << 2));
    uint32_t result = link_id;

    if (proc_id > 1) {
        assert_fn report = (assert_fn)r_plf_funcs_p[3];
        result = report(link_id, proc_id, "llc.c", 553);
    }

    if (env != 0) {
        const uintptr_t proc = load_word(env + ((uintptr_t)proc_id << 2));
        if (proc != 0) {
            const uintptr_t callback = load_word(proc);
            if (callback != 0)
                return ((proc_error_fn)callback)(link_id, error, param);
        }
    }

    return result;
}
