/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "coexist/coexist.h"

/*
 * The scheme pointer, the Wi-Fi phase callback and the scheme table are read
 * through may_alias word and byte views at their pinned struct offsets:
 * typed loads of those change GCC's -Os code for this body.
 */
typedef uint32_t env_word_t __attribute__((__may_alias__));

#define SCHM_ENV_BYTES ((uint8_t *)&coex_schm_env)
#define SCHM_ENV(field) offsetof(struct coex_schm_env, field)
#define SCHEME(field) offsetof(struct coex_schm_scheme, field)
#define PHASE(field) offsetof(struct coex_schm_phase, field)

/*
 * coex_schm_lock() is the header's int function; this body tests its result
 * as an unsigned word, and the int view changes its -Os code.
 */
extern uint32_t coex_schm_lock_word(void) __asm__("coex_schm_lock");

static inline uint32_t env_word(unsigned offset)
{
    return *(const env_word_t *)(SCHM_ENV_BYTES + offset);
}

static inline const uint8_t *scheme_base(void)
{
    return (const uint8_t *)(uintptr_t)env_word(SCHM_ENV(scheme));
}

static inline int mode_allows_loop_check(uint16_t mode)
{
    return mode == COEX_SCHM_WIFI_ST_LOOP || (uint16_t)(mode - 1) <= 1;
}

static uint32_t __attribute__((__used__, __noinline__, __noclone__))
change_phase_impl(uint32_t restart) __asm__("coex_schm_change_phase_impl");

static uint32_t change_phase_impl(uint32_t restart)
{
    const uint8_t *scheme;
    const uint8_t *phase;
    uint8_t index;
    uint32_t result = UINT32_MAX;
    coex_schm_phase_cb_t wifi_cb = 0;
    coex_schm_phase_cb_t bt_cb = 0;
    void *timer = coex_schm_env.timer;

    if (coex_schm_lock_word() != 0)
        return UINT32_MAX;

    scheme = scheme_base();
    if (scheme == 0)
        goto unlock;

    if (restart == 0 &&
        (int)coex_schm_env.phase_idx >= (int)scheme[SCHEME(phase_num)] - 1) {
        if (!mode_allows_loop_check(coex_schm_env.wifi_status))
            goto unlock;

        restart = coex_schm_is_loop_allowed();
        if (restart == 0)
            goto unlock;
    }

    g_coa_funcs_p->_timer_disarm(timer);

    index = restart ? 0 : (uint8_t)(coex_schm_env.phase_idx + 1);
    coex_schm_env.phase_idx = index;

    if ((int)index != (int)scheme[SCHEME(phase_num)] - 1 ||
        (mode_allows_loop_check(coex_schm_env.wifi_status) &&
         coex_schm_is_loop_allowed() != 0)) {
        uint32_t duration = (uint32_t)scheme[SCHEME(period)] * coex_schm_env.interval;
        duration *= scheme[SCHEME(phase) + sizeof(struct coex_schm_phase) * index +
                           PHASE(duration_ratio)];
        g_coa_funcs_p->_timer_arm_us(timer, duration, false);
    }

    /* phase points phase[idx] back by SCHEME(phase), as the retail address does. */
    phase = scheme_base() + sizeof(struct coex_schm_phase) * coex_schm_env.phase_idx;
    if (phase[SCHEME(phase) + PHASE(wifi)] != 0)
        wifi_cb = (coex_schm_phase_cb_t)(uintptr_t)env_word(SCHM_ENV(wifi_cb));
    if (phase[SCHEME(phase) + PHASE(bt)] != 0 || phase[SCHEME(phase) + PHASE(bt) + 1] != 0)
        bt_cb = coex_schm_env.bt_cb;
    result = 0;

unlock:
    coex_schm_unlock();
    coex_dbg_output(4, 2);
    if (wifi_cb != 0)
        wifi_cb(0);
    if (bt_cb != 0)
        bt_cb(0);
    return result;
}

/*
 * Forward the incoming a0 (restart) unchanged to the body, as the retail
 * symbol does with a single tail call.
 */
int __attribute__((__naked__)) coex_schm_change_phase(uint32_t restart)
{
    (void)restart;
    __asm__("tail coex_schm_change_phase_impl");
}
