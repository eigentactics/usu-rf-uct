/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*clock_fn)(void);
typedef uint32_t (*clock_handler_fn)(uint32_t);
typedef void (*remove_fn)(uint8_t *, uint32_t);
typedef const uint8_t *(*config_fn)(void);
typedef void (*scan_handler_fn)(uint32_t);
typedef uint32_t (*insert_fn)(uint8_t *);
typedef uint32_t (*restart_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

static inline uint32_t load_word(const void *address)
{
    return *(const volatile alias_u32 *)address;
}

static inline uint32_t scan_assert(uint32_t line)
{
    /* The object does not provide the .LC0 string in the supplied listing. */
    return ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_scan.c", line);
}

uint32_t r_lld_scan_frm_skip_isr(uint32_t index)
{
    uint32_t env = load_word(lld_scan_env);
    if (env == 0)
        return scan_assert(0xA61);

    uint8_t *event = (uint8_t *)(uintptr_t)
        load_word((const void *)(uintptr_t)(env + (index << 2)));
    if (event == 0)
        return scan_assert(0xA61);

    volatile uint8_t *state = event;
    uint32_t now = ((clock_fn)r_ip_funcs_p[612 / 4])();
    uint8_t previous_state = state[60];
    state[60] = 0;

    if (previous_state == 2)
        return ((clock_handler_fn)r_ip_funcs_p[996 / 4])(now);

    ((remove_fn)r_ip_funcs_p[1720 / 4])(event, 1);

    if (state[61] == 3) {
        const uint8_t *config = ((config_fn)r_plf_funcs_p[240 / 4])();
        if (((const volatile uint8_t *)config)[24] == 0)
            (void)scan_assert(0xA3C);

        ((scan_handler_fn)r_ip_funcs_p[1096 / 4])(index);
        state[61] = 0;
    }

    uint32_t previous_time = load_word(event + 40);
    uint32_t interval = *(const volatile alias_u16 *)(event + 48);
    if (((now - previous_time) & UINT32_C(0x0FFFFFFF)) >= (interval << 1)) {
        uint32_t increment = ((const volatile uint8_t *)rwip_priority)[1];
        if ((uint32_t)state[22] + increment > 255)
            (void)scan_assert(0xA47);

        uint32_t priority = state[22];
        *(volatile alias_u32 *)(event + 40) = now;
        state[22] = (uint8_t)(priority + increment);
    }

    uint8_t restart = state[62];
    void **ip = r_ip_funcs_p;
    if (restart == 1) {
        state[62] = 0;
        return ((restart_fn)ip[1072 / 4])(index, now, 1);
    }

    uint32_t result = ((insert_fn)ip[1712 / 4])(event);
    if (result != 0)
        return scan_assert(0xA53);
    return result;
}
