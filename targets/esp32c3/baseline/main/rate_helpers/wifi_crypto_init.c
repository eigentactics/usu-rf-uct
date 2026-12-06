/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int wpa_crypto_funcs_init(void *);

int wifi_crypto_init(void *arg)
{
    return wpa_crypto_funcs_init((void *)((uintptr_t)arg + 4u));
}
