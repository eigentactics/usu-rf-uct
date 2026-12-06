/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "pp/wdev.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static void *load_pointer(const void *field)
{
    void *value;
    memcpy(&value, field, sizeof value);
    return value;
}

static void clear_pointer(void *field)
{
    void *value = NULL;
    memcpy(field, &value, sizeof value);
}

static void release_buffer(void *buffer)
{
    g_osi_funcs_p->_free(buffer);
}

void wDev_Rxbuf_Deinit(void)
{
    uint8_t *head = load_pointer(&wDevCtrl.rx_head);
    uint8_t *desc = head;
    int count = 0;

    while (desc != NULL) {
        void *buffer = load_pointer(desc + offsetof(struct pp_lldesc, buf));
        uint8_t *next = load_pointer(desc + offsetof(struct pp_lldesc, next));

        if (buffer != NULL) {
            release_buffer(buffer);
            clear_pointer(desc + offsetof(struct pp_lldesc, buf));
        }

        count++;
        if (next == head)
            break;

        desc = next;
    }

    clear_pointer(&wDevCtrl.rx_head);
    wifi_log(6, 1, 3, "Deinit lldesc rx mblock:%d", count);

    void *buffer = load_pointer(&wDevCtrl.rx_desc_space);
    if (buffer != NULL) {
        release_buffer(buffer);
        clear_pointer(&wDevCtrl.rx_desc_space);
    }
}
