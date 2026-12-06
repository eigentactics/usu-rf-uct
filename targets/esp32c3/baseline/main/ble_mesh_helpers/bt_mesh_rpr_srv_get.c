/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *rpr_srv;

void *bt_mesh_rpr_srv_get(void)
{
    return rpr_srv;
}
