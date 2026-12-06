/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/nvs.h"

extern int wifi_softap_max_support_num(void);
extern void ic_del_key(int);

void hostap_delete_ptk(void)
{
    int count = ((const uint8_t *)g_wifi_nvs)
        [offsetof(struct wifi_nvs, ap_max_conn)];

    if (wifi_softap_max_support_num() < count)
        count = wifi_softap_max_support_num();

    for (int i = 0; i < count; ++i)
        ic_del_key((int)((unsigned int)i + 8u));
}
