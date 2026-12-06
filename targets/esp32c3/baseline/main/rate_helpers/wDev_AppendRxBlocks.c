/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/wdev.h"

extern void *g_intr_lock_mux;

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void wdev_record_rx_linked_list(uint32_t);
extern void wdev_dump_rx_linked_list(uint32_t, uint32_t);
extern void hal_mac_rx_set_dscr_reload(void);
extern int hal_mac_rx_is_dscr_reload(void);
extern void *hal_mac_rx_read_rxdscrnext(void);
extern void *hal_mac_rx_get_last_dscr(void);
extern void hal_mac_rx_set_base(void *);

typedef uint32_t rx_word_t __attribute__((__may_alias__));

static inline uint32_t rx_read_word(uintptr_t addr)
{
    return *(volatile rx_word_t *)addr;
}

static inline void rx_write_word(uintptr_t addr, uint32_t value)
{
    *(volatile rx_word_t *)addr = value;
}

void wDev_AppendRxBlocks(void *first, void *last, void *unused,
                         uint32_t unused_count)
{
    const uintptr_t head = (uintptr_t)&wDevCtrl.rx_head;
    const uintptr_t tail_link = (uintptr_t)&wDevCtrl.rx_tail;

    (void)unused;
    (void)unused_count;
    wifi_assert(first != 0, "wdev.c", "wDev_AppendRxBlocks", 0xD23u);

    for (uintptr_t desc = (uintptr_t)first; desc != 0;
         desc = rx_read_word(desc + 8u)) {
        rx_write_word(desc, rx_read_word(desc) | 0x80000000u);
        rx_write_word(desc, rx_read_word(desc) & 0xBFFFFFFFu);
        rx_write_word(desc, rx_read_word(desc) & 0xDFFFFFFFu);

        uint32_t size = rx_read_word(desc) & 0xFFFu;
        uint32_t control = rx_read_word(desc) & 0xFF000FFFu;
        uintptr_t buffer = rx_read_word(desc + 4u);
        rx_write_word(desc, control | (size << 12));

        rx_write_word(buffer, 0xDEADBEEFu);
        size = rx_read_word(desc) & 0xFFFu;
        rx_write_word(buffer + size, 0xDEADBEEFu);
    }

    if (rx_read_word(head) == 0) {
        rx_write_word(head, (uint32_t)(uintptr_t)first);
        hal_mac_rx_set_base(first);
    } else {
        uint32_t state = g_osi_funcs_p->_wifi_int_disable(g_intr_lock_mux);

        wdev_record_rx_linked_list(0);
        uintptr_t tail = rx_read_word(tail_link);
        rx_write_word(tail + 8u, (uint32_t)(uintptr_t)first);
        hal_mac_rx_set_dscr_reload();
        wdev_record_rx_linked_list(1);

        g_osi_funcs_p->_wifi_int_restore(g_intr_lock_mux, state);

        uint32_t remaining = 100001u;
        while (hal_mac_rx_is_dscr_reload() != 0) {
            if (--remaining == 0) {
                wdev_dump_rx_linked_list((uint32_t)(uintptr_t)first,
                                         (uint32_t)(uintptr_t)last);
                break;
            }
        }

        if (hal_mac_rx_read_rxdscrnext() == 0) {
            void *hw_last = hal_mac_rx_get_last_dscr();
            if (hw_last != last) {
                uintptr_t next = rx_read_word((uintptr_t)hw_last + 8u);
                if (next != 0)
                    hal_mac_rx_set_base((void *)next);
            }
        }
    }

    rx_write_word(tail_link, (uint32_t)(uintptr_t)last);
}
