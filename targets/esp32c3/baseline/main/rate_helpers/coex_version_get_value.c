/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

int coex_version_get_value(struct coex_version *version)
{
    if (version == NULL)
        return ESP_ERR_INVALID_ARG;

    version->major = 2;
    version->minor = 0;
    version->patch = 0;
    return ESP_OK;
}
