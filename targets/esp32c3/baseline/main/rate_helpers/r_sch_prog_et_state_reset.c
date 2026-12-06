/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t sch_prog_env[];
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint16_t et_halfword_t __attribute__((__may_alias__));
typedef int32_t log_word_t __attribute__((__may_alias__));

typedef uintptr_t (*state_get_fn)(void);
typedef uintptr_t (*et_base_fn)(uint32_t);
typedef uint32_t (*reset_fn)(uint32_t);
typedef uint32_t (*diagnostic_fn)(uint32_t, uint32_t, const char *, uint32_t);

static inline et_base_fn get_et_base(void)
{
    void *volatile *table = r_plf_funcs_p;
    return (et_base_fn)table[188 / 4];
}

static inline volatile et_halfword_t *et_word(uintptr_t base, uint32_t offset)
{
    return (volatile et_halfword_t *)(base + offset);
}

uint32_t r_sch_prog_et_state_reset(void)
{
    void *volatile *ip_table = r_ip_funcs_p;
    uintptr_t state_addr = ((state_get_fn)ip_table[2336 / 4])();
    volatile uint8_t *state = (volatile uint8_t *)state_addr;
    uint32_t result = (uint32_t)state_addr;
    volatile uint8_t *env = sch_prog_env;

    if (*state == 0)
        return result;

    while (env[258] != 0) {
        uint32_t index = env[256];
        uint32_t offset = index << 4;
        uintptr_t base = get_et_base()(0);
        uint32_t type = (*et_word(base, offset) >> 3) & 7u;

        if (*(const volatile log_word_t *)g_bt_plf_log_level > 1) {
            base = get_et_base()(0);
            uint32_t logged_type = (*et_word(base, offset) >> 3) & 7u;
            ets_printf("et:%d,st:%x\n", index, logged_type);
        }

        if (type == 7) {
            /* The contents of the original .LC0 are not supplied. */
            static const char diagnostic_source[] = "sch_prog.c";
            void *volatile *plf_table = r_plf_funcs_p;
            result = ((diagnostic_fn)plf_table[12 / 4])(
                index, 7u, diagnostic_source, 308u);
            continue;
        }

        if (type <= 2) {
            base = get_et_base()(0);
            void *volatile *plf_table = r_plf_funcs_p;
            uint16_t word = *et_word(base, offset);
            base = ((et_base_fn)plf_table[188 / 4])(0);
            *et_word(base, offset) =
                (uint16_t)((word & 0xffc7u) | (type == 2 ? 0x20u : 0x30u));
        }

        ip_table = r_ip_funcs_p;
        result = ((reset_fn)ip_table[(type <= 1 || type == 6)
                                        ? 1744 / 4
                                        : 2308 / 4])(255u);
    }

    *state = 0;
    return result;
}
