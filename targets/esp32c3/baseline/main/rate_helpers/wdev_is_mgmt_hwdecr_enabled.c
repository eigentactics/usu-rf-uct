/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int hal_crypto_mgmt_rx_enabled(void);

int wdev_is_mgmt_hwdecr_enabled(void)
{
    return hal_crypto_mgmt_rx_enabled();
}
