/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void r_rwble_isr_hack(void);
extern int r_btdm_task_post_from_isr_hack(int);

int r_rwbtdm_isr_wrapper_hack(void)
{
    r_rwble_isr_hack();
    return r_btdm_task_post_from_isr_hack(0);
}
