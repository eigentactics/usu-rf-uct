/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

uint32_t ppRegisterPromisRxCallback(uint32_t callback)
{
    pTxRx->promis_rx_cb = callback;
    return 0;
}
