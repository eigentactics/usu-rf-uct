/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_modules_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*word_fn)(uint32_t);
typedef void (*timer_program_fn)(uint32_t);
typedef uint8_t *(*queue_pop_fn)(void *);
typedef void (*message_send_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*timer_free_fn)(void *);

static inline uint32_t read_word(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline uint16_t read_halfword(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

uint32_t r_ke_timer_schedule(void)
{
    uint8_t *const queue = ke_env + 16;

    for (;;) {
        uint32_t result = ((word_fn)r_modules_funcs_p[59])(4u);
        uint32_t head = read_word(queue);

        if (head == 0u)
            return result;

        const uint8_t *timer = (const uint8_t *)(uintptr_t)head;
        uint32_t deadline = read_word(timer + 8);

        if (((word_fn)r_modules_funcs_p[43])(deadline - 1u) == 0u) {
            deadline = read_word(timer + 8);
            ((timer_program_fn)r_modules_funcs_p[179])(deadline);

            deadline = read_word(timer + 8);
            result = ((word_fn)r_modules_funcs_p[43])(deadline);
            if (result == 0u)
                return result;

            ((timer_program_fn)r_modules_funcs_p[179])(UINT32_MAX);
        }

        uint8_t *expired = ((queue_pop_fn)r_modules_funcs_p[16])(queue);
        uint32_t destination = read_halfword(expired + 6);
        uint32_t message = read_halfword(expired + 4);
        ((message_send_fn)r_modules_funcs_p[57])(message, destination, 255u);
        ((timer_free_fn)r_modules_funcs_p[68])(expired);
    }
}
