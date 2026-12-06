/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t cmd_queue[512];

typedef uint32_t queue_word_t __attribute__((__may_alias__));

/* Forward a0 to the queued callback and leave its resulting a0 intact. */
__attribute__((naked, noipa))
static uint32_t invoke_queued_command(uint32_t arg __attribute__((unused)),
                                      uint32_t target __attribute__((unused)))
{
    __asm__("mv a5, a1\n\t"
            "jr a5");
}

__attribute__((used, noipa))
static uint32_t cmd_polling_handler_impl(uint32_t result)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6001f000u;
    volatile uint32_t *const poll_enable =
        (volatile uint32_t *)(uintptr_t)0x6001f07cu;

    *control = *control | 0x400u;
    *poll_enable = *poll_enable | 1u;

    for (unsigned offset = 0; offset < sizeof cmd_queue; offset += 16u) {
        const volatile uint8_t *slot = cmd_queue + offset;

        if (slot[0] != 0) {
            uint32_t target = *(const volatile queue_word_t *)(slot + 8);
            uint32_t arg = *(const volatile queue_word_t *)(slot + 12);
            result = invoke_queued_command(arg, target);
        }
    }

    return result;
}

/* If no slot is active, the original returns the entry value of a0. */
__attribute__((naked))
uint32_t cmd_polling_handler(void)
{
    __asm__("tail cmd_polling_handler_impl");
}
