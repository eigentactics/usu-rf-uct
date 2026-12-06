/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * These are object-local anchors in lld_init.o. The replacement build
 * must make both locations resolvable under these assembler names.
 */
extern const volatile uint8_t init_active __asm__("w59_lld_init_LANCHOR0");
extern const volatile uint8_t init_end_type __asm__("w59_lld_init_LANCHOR2");

uint8_t r_lld_init_evt_end_type_get(void)
{
    if (init_active == 0)
        return 0;

    return init_end_type;
}
