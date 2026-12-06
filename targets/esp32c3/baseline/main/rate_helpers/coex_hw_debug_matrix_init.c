/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_hw_debug_matrix_init(void)
{
    coex_hw_debug_matrix_config(1);
    coex_hw_debug_matrix_config(0);
    return ESP_OK;
}
