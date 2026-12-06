/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ets_backup_dma_copy(uint32_t, uint32_t, uint32_t, uint32_t);

void wdev_bank_load(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    ets_backup_dma_copy(arg0, arg1, arg2, 0u);
}
