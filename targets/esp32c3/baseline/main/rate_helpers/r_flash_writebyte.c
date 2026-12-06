/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t flash_env[];
extern void **r_plf_funcs_p;

typedef uint32_t flash_word_t __attribute__((__may_alias__));
typedef uint32_t (*flash_writebyte_fn)(uint32_t, uint32_t);

uint32_t r_flash_writebyte(uint32_t offset, uint32_t value)
{
    uint32_t base = *(const flash_word_t *)(const void *)flash_env;
    flash_writebyte_fn writebyte = (flash_writebyte_fn)r_plf_funcs_p[29];

    return writebyte(offset + base, value);
}
