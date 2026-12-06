/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_tx_done_cb_func;

uint32_t ppRegisterTxDoneUserActionCallback(uint32_t callback)
{
    g_tx_done_cb_func = (void *)(uintptr_t)callback;
    return 0;
}
