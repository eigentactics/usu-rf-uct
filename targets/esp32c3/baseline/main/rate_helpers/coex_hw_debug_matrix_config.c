/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* Signal index passed to _debug_matrix_init() for coexist debug events. */
#define COEX_DEBUG_MATRIX_SIGNAL 18

int coex_hw_debug_matrix_config(int event)
{
    int status = ESP_ERR_INVALID_ARG;

    if (event == 0 || event == 1) {
        status = g_coa_funcs_p->_debug_matrix_init(event, COEX_DEBUG_MATRIX_SIGNAL, event == 0);
        if (status == ESP_OK) {
            COEX_REG(COEX_HW_EXT_GPIO_REG) |= 7;
            return ESP_OK;
        }
    }

    coexist_printf("[%u] coex event %u invalid (0x%x)\n", COEX_LOG_TIME(), event, status);
    return status;
}
