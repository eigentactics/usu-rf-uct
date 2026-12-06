/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "scan_queue_abi.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

_Static_assert(sizeof(void *) == 4, "free_bss_info requires 32-bit pointers");
_Static_assert(offsetof(wifi_osi_funcs_t, _free) == 176,
               "unexpected OSI _free slot offset");

void free_bss_info(void *entry)
{
    if (entry == NULL) {
        wifi_log(1u, 8u, 4u, "bss is NULL");
        return;
    }

    const unsigned char *bytes = entry;
    void *owned;

    memcpy(&owned, bytes + 52, sizeof owned);
    if (owned != NULL) {
        g_osi_funcs_p->_free(owned);
    }

    memcpy(&owned, bytes + 56, sizeof owned);
    if (owned != NULL) {
        g_osi_funcs_p->_free(owned);
    }

    g_osi_funcs_p->_free(entry);
}
