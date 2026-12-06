/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/osi_funcs.h"
#include "pp/pp.h"
#include "pp/wdev.h"
#include "core/wifi_menuconfig.h"

/* pTxRx under a local name, keeping this body's untyped view. */
extern void *rx_txrx __asm__("pTxRx");

#define LLD_BUF  offsetof(struct pp_lldesc, buf)
#define LLD_NEXT offsetof(struct pp_lldesc, next)
#define RX_BLOCK_SIZE offsetof(struct pp_txrx, rx_block_size)
/* The canary rx buffers carry at both ends. */
#define RX_BUF_CANARY UINT32_C(0xdeadbeef)

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wDev_Rxbuf_Deinit(void);

typedef uint32_t rx_word __attribute__((__may_alias__));

static inline uint32_t rx_load_word(uintptr_t address)
{
    return *(const volatile rx_word *)address;
}

static inline void rx_store_word(uintptr_t address, uint32_t value)
{
    *(volatile rx_word *)address = value;
}

int wDev_Rxbuf_Init(uint32_t count)
{
    const uintptr_t ctrl = (uintptr_t)&wDevCtrl;
    const uintptr_t head_link = ctrl + offsetof(struct wdev_ctrl, rx_head);
    const uintptr_t tail_link = ctrl + offsetof(struct wdev_ctrl, rx_tail);
    const uintptr_t desc_space = ctrl + offsetof(struct wdev_ctrl, rx_desc_space);
    uint32_t sentinel[sizeof(struct pp_lldesc) / 4];
    const uintptr_t dummy = (uintptr_t)sentinel;
    uintptr_t tail = dummy;
    uint32_t allocated = 0;

    uintptr_t desc_array = (uintptr_t)g_osi_funcs_p->_zalloc_internal(
        (uint16_t)(count * sizeof(struct pp_lldesc)));
    rx_store_word(desc_space, (uint32_t)desc_array);

    if (desc_array == 0) {
        wifi_log(6, 1, 1, "Failed to init rx desc space, buffer number=%d", count);
        return 257;
    }

    /* CSI needs the larger static rx buffers. */
    uint32_t csi_enabled = (uint32_t)g_wifi_menuconfig.csi_enable;
    uintptr_t txrx = (uintptr_t)rx_txrx;
    if (csi_enabled != 0)
        rx_store_word(txrx + RX_BLOCK_SIZE, UINT32_C(0x8a4));

    wifi_log(6, 1, 3, "Init static rx buffer size: %d", rx_load_word(txrx + RX_BLOCK_SIZE));

    /* Each buffer has room for the trailing canary word. */
    txrx = (uintptr_t)rx_txrx;
    uintptr_t desc = rx_load_word(desc_space);
    uint32_t buffer_size = (uint16_t)(rx_load_word(txrx + RX_BLOCK_SIZE) + 4u);
    uint32_t size_field = buffer_size & PP_LLDESC_SIZE_MASK;
    uint32_t limit = (uint16_t)count;

    for (; allocated < limit; ++allocated) {
        void *buffer = g_osi_funcs_p->_malloc_internal(buffer_size);
        if (buffer == NULL) {
            wifi_log(6, 1, 2, "malloc buffer fail");
            goto report;
        }

        memset(buffer, 0, buffer_size);
        /* Owned by the hardware, length = size, no EOF or SOSF. */
        rx_store_word(desc + LLD_BUF, (uint32_t)(uintptr_t)buffer);
        rx_store_word(desc, (rx_load_word(desc) & ~PP_LLDESC_SIZE_MASK)
                           | size_field);
        rx_store_word(desc, rx_load_word(desc) | PP_LLDESC_OWNER_MASK);

        uint32_t length = rx_load_word(desc) & PP_LLDESC_SIZE_MASK;
        uint32_t flags = rx_load_word(desc) & ~PP_LLDESC_LENGTH_MASK;
        rx_store_word(desc, flags | (length << PP_LLDESC_LENGTH_SHIFT));
        rx_store_word(desc, rx_load_word(desc) & ~PP_LLDESC_EOF_MASK);
        rx_store_word(desc, rx_load_word(desc) & ~PP_LLDESC_SOSF_MASK);

        rx_store_word(tail + LLD_NEXT, (uint32_t)desc);
        tail = desc;
        desc += sizeof(struct pp_lldesc);
    }

    rx_store_word(tail + LLD_NEXT, 0);
    uint32_t first = rx_load_word(dummy + LLD_NEXT);
    rx_store_word(tail_link, (uint32_t)tail);
    rx_store_word(head_link, first);

report:
    wifi_log(6, 1, 3, "Init static rx buffer num: %d", allocated);
    wifi_log(6, 1, 3, "Init dynamic rx buffer num: %d", g_wifi_menuconfig.dynamic_rx_buf_num);

    if (allocated < count) {
        wifi_log(6, 1, 1, "Expected to init %d rx buffer, actual is %d", count, allocated);
        wDev_Rxbuf_Deinit();
        return 257;
    }

    /* Shrink each block by the canary word and plant the canaries. */
    for (desc = rx_load_word(head_link); desc != 0; desc = rx_load_word(desc + LLD_NEXT)) {
        uint32_t length = rx_load_word(desc) & PP_LLDESC_SIZE_MASK;
        uint32_t flags = rx_load_word(desc) & ~PP_LLDESC_SIZE_MASK;
        length = (length - 4u) & PP_LLDESC_SIZE_MASK;
        rx_store_word(desc, flags | length);

        length = rx_load_word(desc) & PP_LLDESC_SIZE_MASK;
        flags = rx_load_word(desc) & ~PP_LLDESC_LENGTH_MASK;
        uintptr_t buffer = rx_load_word(desc + LLD_BUF);
        rx_store_word(desc, flags | (length << PP_LLDESC_LENGTH_SHIFT));

        rx_store_word(buffer, RX_BUF_CANARY);
        length = rx_load_word(desc) & PP_LLDESC_SIZE_MASK;
        rx_store_word(buffer + length, RX_BUF_CANARY);
    }

    *(volatile uint8_t *)(ctrl + offsetof(struct wdev_ctrl, promis)) = 0;
    return 0;
}
