/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

void scan_reset_cipher_and_akm(void)
{
#ifdef __riscv
    const unsigned int initial = 257u;

    __asm__ volatile (
        "sh zero, %c2(%0)\n\t"
        "sh %1, %c3(%0)\n\t"
        "sb zero, %c4(%0)\n\t"
        "sb zero, %c5(%0)\n\t"
        "sh zero, %c6(%0)\n\t"
        "sb zero, %c7(%0)"
        :
        : "r" (&g_ic), "r" (initial),
          "i" (offsetof(struct ieee80211com, sae_pwe_flags)),
          "i" (offsetof(struct ieee80211com, sta_security.auth_word)),
          "i" (offsetof(struct ieee80211com, sta_security.pairwise_cipher)),
          "i" (offsetof(struct ieee80211com, sta_security.group_cipher)),
          "i" (offsetof(struct ieee80211com, sta_security.pmf_config)),
          "i" (offsetof(struct ieee80211com, sta_security.mgmt_group_cipher))
        : "memory"
    );
#else
    g_ic.sae_pwe_flags = 0;
    g_ic.sta_security.auth_word = 257u;
    g_ic.sta_security.pairwise_cipher = 0;
    g_ic.sta_security.group_cipher = 0;
    g_ic.sta_security.pmf_config = 0;
    g_ic.sta_security.mgmt_group_cipher = 0;
#endif
}
