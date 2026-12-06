/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* If .LANCHOR0 is local in llc_task.o, expose it to the linker at
   its original address so this translation unit can reference it. */
extern const unsigned char llc_msg_handler_anchor[] __asm__("w59_llc_task_LANCHOR0");

const void *r_llc_msg_handler_tab_p_get(void)
{
    return llc_msg_handler_anchor;
}
