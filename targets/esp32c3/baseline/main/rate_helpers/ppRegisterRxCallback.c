/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

uint32_t ppRegisterRxCallback(uint32_t callback, uint32_t index)
{
    if (index >= PP_RX_CB_NUM)
        return 1u;

    pTxRx->rx_cb[index] = callback;
    return 0u;
}
