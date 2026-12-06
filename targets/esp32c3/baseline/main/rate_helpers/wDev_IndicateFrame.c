/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/wdev.h"

extern void *pTxRx;

extern void *esf_buf_alloc(uint32_t, uint32_t, uint32_t);
extern void wifi_gpio_debug(uint32_t, uint32_t);
extern uint32_t wdev_csi_len_align(void *);
extern void wdev_csi_rx_process(void *, uint32_t, uint32_t,
                                uint32_t, uint32_t, uint32_t);
extern void wDev_DiscardFrame(void *, uint32_t);
extern void lmacRxDone(void *);

/* Keep these as external memcpy calls, including the 44-byte copies. */
extern void *frame_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t frame_word __attribute__((__may_alias__));

static inline uint32_t load_word(const void *base, uint32_t offset)
{
    return *(const volatile frame_word *)((uintptr_t)base + offset);
}

static inline void store_word(void *base, uint32_t offset, uint32_t value)
{
    *(volatile frame_word *)((uintptr_t)base + offset) = value;
}

static inline void *load_ptr(const void *base, uint32_t offset)
{
    return (void *)(uintptr_t)load_word(base, offset);
}

static inline uint8_t load_byte(const void *base, uint32_t offset)
{
    return *(const volatile uint8_t *)((uintptr_t)base + offset);
}

static inline void store_byte(void *base, uint32_t offset, uint8_t value)
{
    *(volatile uint8_t *)((uintptr_t)base + offset) = value;
}

static inline void *advance(const void *base, uint32_t offset)
{
    return (void *)((uintptr_t)base + offset);
}

static inline void *txrx(void)
{
    return *(void *volatile *)&pTxRx;
}

static inline uint32_t descriptor_length(const void *desc)
{
    return (load_word(desc, 0) >> 12) & 0xfffu;
}

void wDev_IndicateFrame(void *arg0, uint32_t flag, uint32_t last_address,
                        uint32_t count, uint32_t tag)
{
    void *last = (void *)(uintptr_t)last_address;
    void *buf = NULL;

    if (arg0 != NULL) {
        void *head = load_ptr(&wDevCtrl.rx_head, 0);
        if (descriptor_length(head) <= 500u)
            buf = esf_buf_alloc(0, 8, descriptor_length(head));
    }
    if (buf == NULL)
        buf = esf_buf_alloc(0, 7, count * load_word(txrx(), 952));

    uint32_t debug_arg = (uint32_t)(uintptr_t)arg0 + 2u;
    wifi_gpio_debug(11, debug_arg);
    if (buf == NULL) {
        wifi_gpio_debug(12, debug_arg);
        wDev_DiscardFrame(last, count);
        return;
    }

    void *head = load_ptr(&wDevCtrl.rx_head, 0);
    void *first_data = load_ptr(head, 4);
    uint32_t csi_len = (uint16_t)wdev_csi_len_align(first_data);
    void *dst = load_ptr(load_ptr(buf, 4), 4);
    uint32_t length;
    void *out_desc;

    if (head == last) {
        dst = frame_memcpy(dst, first_data, 44);
        uint32_t n = descriptor_length(last);
        void *src = load_ptr(last, 4);
        frame_memcpy(advance(dst, 44), advance(src, 44u + csi_len),
                     n - 44u - csi_len);

        (void)load_word(last, 0);
        length = descriptor_length(last);
        out_desc = load_ptr(buf, 4);
        length -= csi_len;
    } else {
        uint32_t skip = (uint16_t)(44u + csi_len);
        void *desc = head;
        void *src = load_ptr(desc, 4);
        dst = frame_memcpy(dst, src, 44);

        void *txrx_first = txrx();
        first_data = load_ptr(desc, 4);
        uint32_t stride = load_word(txrx_first, 952);
        dst = frame_memcpy(advance(dst, 44), advance(first_data, skip),
                           stride - skip);
        stride = load_word(txrx_first, 952) - skip;
        desc = load_ptr(desc, 8);
        dst = advance(dst, stride);

        while (desc != last) {
            src = load_ptr(desc, 4);
            stride = load_word(txrx(), 952);
            dst = frame_memcpy(dst, src, stride);
            stride = load_word(txrx(), 952);
            desc = load_ptr(desc, 8);
            dst = advance(dst, stride);
        }

        uint32_t n = descriptor_length(last);
        src = load_ptr(last, 4);
        frame_memcpy(dst, src, n);

        void *txrx_last = txrx();
        n = descriptor_length(last);
        stride = load_word(txrx_last, 952);
        out_desc = load_ptr(buf, 4);
        length = n + stride * (count - 1u) - csi_len;
    }

    uint32_t desc_word = load_word(out_desc, 0);
    store_word(out_desc, 0,
               (desc_word & 0xff000fffu) | ((length & 0xfffu) << 12));

    if (!(load_byte(&wDevCtrl.promis, 0) == 1u &&
          (load_word(first_data, 0) & 0x80000000u) != 0u) &&
        csi_len != 0u) {
        void *info = load_ptr(buf, 16);
        void *csi_desc = load_ptr(&wDevCtrl.rx_head, 0);
        uint32_t info_length = load_word(info, 44) & 0xfffu;
        void *csi_data = load_ptr(csi_desc, 4);
        wdev_csi_rx_process(advance(csi_data, 44), csi_len,
                            (uint32_t)(uintptr_t)info,
                            (uint32_t)(uintptr_t)advance(info, 48),
                            info_length, 0);
    }

    wDev_DiscardFrame(last, count);

    void *meta = load_ptr(buf, 44);
    store_word(meta, 4, tag);
    store_byte(meta, 8, load_byte(&wDevCtrl.channel, 0));
    store_byte(meta, 9, load_byte(&wDevCtrl.second_channel, 0));

    uint32_t flags = load_word(meta, 0) & 0xfffu;
    flags |= count == 1u ? 0x100u : 0x80u;
    uint32_t meta_word = load_word(meta, 0);
    if (flag != 0u)
        flags |= 0x10u;
    store_word(meta, 0, (meta_word & 0xfffff000u) | flags);

    lmacRxDone(buf);
}
