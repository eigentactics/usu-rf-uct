/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

/* Retail .data pointer to the library's git revision string. */
extern const char *libcoexist_reversion_git;

int coex_pre_init(void)
{
    coexist_printf("coex firmware version: %s\n", libcoexist_reversion_git);
    return coex_core_pre_init();
}
