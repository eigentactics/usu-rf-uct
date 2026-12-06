/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind this reference to task.o's original .LANCHOR0 storage.
 * If the anchor is local, expose it when integrating this replacement;
 * a separate array would not preserve the original memory effects.
 */
extern volatile uint32_t offload_slots[2] __asm__("w59_task_LANCHOR0");

/* callback is the raw RV32 callback pointer passed in a1. */
int btdm_vnd_offload_task_register(uint32_t task, uintptr_t callback)
{
    if (task > 1u || callback == 0u)
        return -1;

    offload_slots[task] = (uint32_t)callback;
    return 0;
}
