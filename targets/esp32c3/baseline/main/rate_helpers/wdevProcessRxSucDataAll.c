/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/wdev.h"

extern uint8_t *g_wdev_last_desc_reset_ptr;
extern void *g_intr_lock_mux;

extern void *hal_mac_rx_get_last_dscr(void);
extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void wDev_ProcessRxSucData(void *, uint32_t);

typedef uint32_t rx_word_t __attribute__((__may_alias__));

static uint32_t rx_load_word(const void *address)
{
    return *(const volatile rx_word_t *)address;
}

static uint32_t rx_lock(void)
{
    return g_osi_funcs_p->_wifi_int_disable(g_intr_lock_mux);
}

static void rx_unlock(uint32_t state)
{
    g_osi_funcs_p->_wifi_int_restore(g_intr_lock_mux, state);
}

void wdevProcessRxSucDataAll(void)
{
    void *last = hal_mac_rx_get_last_dscr();
    void *desc = (void *)(uintptr_t)rx_load_word(&wDevCtrl.rx_head);
    volatile uint8_t *reset = g_wdev_last_desc_reset_ptr;

    if (*reset == 0) {
        wifi_assert(last != 0, "wdev.c", "wdevProcessRxSucDataAll", 0x971u);
    } else if (last != 0) {
        *reset = 0;
    }

    uint32_t state = rx_lock();
    uint16_t count = 0;

    while (desc != 0) {
        uint32_t flags = rx_load_word((const uint8_t *)desc + offsetof(struct pp_lldesc, ctrl));
        count = (uint16_t)(count + 1u);
        void *next = (void *)(uintptr_t)
            rx_load_word((const uint8_t *)desc + offsetof(struct pp_lldesc, next));

        /* The descriptor that ends a received frame. */
        if ((flags & PP_LLDESC_EOF_MASK) != 0) {
            rx_unlock(state);
            wDev_ProcessRxSucData(desc, count);
            count = 0;
            state = rx_lock();
        }

        if (desc == last)
            break;

        last = hal_mac_rx_get_last_dscr();
        reset = g_wdev_last_desc_reset_ptr;
        if (*reset == 0)
            wifi_assert(last != 0, "wdev.c", "wdevProcessRxSucDataAll", 0x994u);

        desc = next;
    }

    rx_unlock(state);
}
