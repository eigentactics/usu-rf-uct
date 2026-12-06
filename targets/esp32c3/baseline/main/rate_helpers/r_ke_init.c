/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_modules_funcs_p;

typedef uint32_t ke_word_t __attribute__((__may_alias__));
typedef void (*ke_init_step_t)(void);
typedef uint32_t (*ke_init_final_t)(void);

static inline void ke_init_clear_word(unsigned offset)
{
    *(volatile ke_word_t *)(ke_env + offset) = 0;
}

uint32_t r_ke_init(void)
{
    ke_init_clear_word(24);
    ke_init_clear_word(28);
    ke_init_clear_word(32);
    ke_init_clear_word(36);
    ke_init_clear_word(40);
    ke_init_clear_word(44);

    ((ke_init_step_t)r_modules_funcs_p[63])();

    ke_init_clear_word(8);
    ke_init_clear_word(12);
    ke_init_clear_word(0);
    ke_init_clear_word(4);
    ke_init_clear_word(16);
    ke_init_clear_word(20);

    ((ke_init_step_t)r_modules_funcs_p[92])();

    return ((ke_init_final_t)r_modules_funcs_p[47])();
}
