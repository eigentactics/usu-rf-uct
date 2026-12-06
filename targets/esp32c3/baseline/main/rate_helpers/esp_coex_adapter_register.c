/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

#include <stdio.h>

int esp_coex_adapter_register(struct coex_adapter_funcs *funcs)
{
    if (g_coa_funcs_p != NULL)
        return ESP_OK;

    if (funcs == NULL) {
        puts("coexist adapter function is NULL");
        return ESP_ERR_INVALID_ARG;
    }

    if (funcs->_version != COEX_ADAPTER_VERSION) {
        coexist_printf("coexist adapter function version error! Version %x is expected, but it is %x\n",
                       COEX_ADAPTER_VERSION, funcs->_version);
        return ESP_ERR_INVALID_ARG;
    }

    if ((uint32_t)funcs->_magic != COEX_ADAPTER_MAGIC) {
        coexist_printf("coexist adapter function magic error! Magic %x is expected, but it is %x\n",
                       COEX_ADAPTER_MAGIC, funcs->_magic);
        return ESP_ERR_INVALID_ARG;
    }

    g_coa_funcs_p = funcs;
    return ESP_OK;
}
