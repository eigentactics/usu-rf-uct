/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void ic_deinit(void);

int wifi_lmac_deinit(void)
{
    ic_deinit();
    return 0;
}
