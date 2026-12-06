/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind .LANCHOR1 to the original task descriptor address when linking.
 * The object-local anchor must be exposed to this translation unit.
 */
extern const unsigned char misc_task_desc[] __asm__("w59_misc_LANCHOR1");

extern uint32_t r_ke_task_create(uint32_t task_id, const void *task_desc);

uint32_t r_misc_init(uint32_t init_type)
{
    if (init_type != 0)
        return init_type;

    return r_ke_task_create(4, misc_task_desc);
}
