/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(int, int, int, const char *, ...);

typedef void *appie_pointer_t __attribute__((__may_alias__));
typedef uint16_t appie_length_t __attribute__((__may_alias__));

/*
 * An application IE buffer starts with its 16-bit length, followed by the
 * element. With use_direct the caller's buffer is kept instead of a copy.
 */
int ieee80211_set_appie(uint8_t type, void *data, uint16_t length,
                        uint8_t use_direct)
{
    volatile appie_pointer_t *slot;
    volatile uint8_t *direct_flag;
    const char *alloc_error;
    if (type <= 10) {
        slot = (volatile appie_pointer_t *)&g_ic.appie[type];
        direct_flag = &g_ic.appie_direct[type];
        alloc_error = "appie a f\n";
    } else if (type <= 14) {
        unsigned int index = type - 11u;
        if (index == 0)
            g_ic.beacon_update_pending = 1;
        slot = (volatile appie_pointer_t *)&g_ic.appie_ext[index];
        direct_flag = &g_ic.appie_ext_direct[index];
        alloc_error = "appie a f\n";
    } else {
        return 1;
    }
    if (*direct_flag == 0) {
        void *old = *slot;
        if (old != NULL) {
            g_osi_funcs_p->_free(old);
            *slot = NULL;
        }
    }
    if (data == NULL && length == 0) {
        *slot = NULL;
        return 0;
    }
    *direct_flag = use_direct;
    if (use_direct != 0) {
        *slot = data;
        *(appie_length_t *)data = length;
        return 0;
    }
    void *buffer = g_osi_funcs_p->_wifi_malloc((size_t)length + 2u);
    *slot = buffer;
    if (buffer == NULL) {
        wifi_log(1, 2, 2, alloc_error);
        return 1;
    }
    memcpy((uint8_t *)buffer + 2, data, length);
    *(appie_length_t *)*slot = length;
    return 0;
}
