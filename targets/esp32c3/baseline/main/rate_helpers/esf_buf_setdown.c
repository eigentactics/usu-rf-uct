/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void esf_buf_free_static(int);

void esf_buf_setdown(void)
{
    for (int i = 1; i <= 10; ++i) {
        esf_buf_free_static(i);
    }
}
