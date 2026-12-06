/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * The original function returns the address of .LANCHOR0 without reading
 * memory or making any calls. If .LANCHOR0 is local to llm_task.o, a
 * separately compiled replacement needs a link-visible alias at that
 * exact address; use the alias's name in the asm label below.
 */
extern const unsigned char llm_msg_handler_tab_anchor[]
    __asm__("w59_llm_task_LANCHOR0");

const void *r_llm_msg_handler_tab_p_get(void)
{
    return llm_msg_handler_tab_anchor;
}
