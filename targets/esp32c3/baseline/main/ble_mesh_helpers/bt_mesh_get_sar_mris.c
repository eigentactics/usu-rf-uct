/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char sar_tx[];

uint8_t bt_mesh_get_sar_mris(void)
{
    return (uint8_t)(sar_tx[3] & 0x0fu);
}
