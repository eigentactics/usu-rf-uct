/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t *g_osi_funcs_p;
extern uint8_t g_espnow_user_oui[];
extern uint8_t avs_rx_content[4];
extern void (*avs_cb)(void *, uint8_t *, uint16_t);

/* Use aliases so the compiler preserves the external calls. */
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");

struct esp_now_rx_info {
    uint8_t *src_addr;
    uint8_t *dst_addr;
    uint8_t *rx_ctrl;
};

int ieee80211_recv_action_vendor_esp_now(void *unused, uint8_t *hdr,
                                        uint8_t *body, uint8_t *end)
{
    static const uint8_t retail_oui[3] = {0x18, 0xfe, 0x34};
    const int reject = 0x306a;
    uintptr_t limit = (uintptr_t)end;
    uint8_t *first;
    uint8_t *ie;
    uint8_t count = 0;
    uint16_t total = 0;
    void *(*alloc_fn)(size_t);
    void (*free_fn)(void *);
    uint8_t *out;
    struct esp_now_rx_info info;
    void (*cb)(void *, uint8_t *, uint16_t);

    (void)unused;

    if (limit - (uintptr_t)body <= 14u)
        return reject;
    if (call_memcmp(body + 1, retail_oui, 3) != 0)
        return reject;
    if ((hdr[1] & 8u) != 0 &&
        call_memcmp(avs_rx_content, body + 4, 4) == 0)
        return reject;

    call_memcpy(avs_rx_content, body + 4, 4);

    first = body + 8;
    ie = first;
    do {
        uint8_t len;

        if (ie[0] != 221)
            return reject;
        len = ie[1];
        if ((int32_t)(limit - (uintptr_t)ie) <= (int32_t)len + 1 ||
            len <= 4)
            return reject;
        if (call_memcmp(ie + 2, g_espnow_user_oui, 3) != 0)
            return reject;
        if (ie[5] != 4)
            return reject;

        total = (uint16_t)(total + len - 5);
        count = (uint8_t)(count + 1);
        ie += (unsigned)len + 2;
    } while ((int32_t)(limit - (uintptr_t)ie) > 0);

    ie = (uint8_t *)(limit - (uint16_t)(limit - (uintptr_t)first));
    __builtin_memcpy(&alloc_fn, g_osi_funcs_p + 360, sizeof alloc_fn);
    out = alloc_fn(total);
    if (out == NULL)
        return reject;

    do {
        uint8_t len;

        out = call_memcpy(out, ie + 7, (size_t)((int)ie[1] - 5));
        len = ie[1];
        count = (uint8_t)(count - 1);
        out = (uint8_t *)((uintptr_t)out + len - 5u);
        ie = (uint8_t *)((uintptr_t)ie + len + 2u);
    } while (count != 0);

    out = (uint8_t *)((uintptr_t)out - total);
    info.src_addr = hdr + 10;
    info.dst_addr = hdr + 4;
    info.rx_ctrl = (uint8_t *)((uintptr_t)hdr - 48u);

    cb = avs_cb;
    if (cb != NULL)
        cb(&info, out, total);

    __builtin_memcpy(&free_fn, g_osi_funcs_p + 176, sizeof free_fn);
    free_fn(out);
    return 0;
}
