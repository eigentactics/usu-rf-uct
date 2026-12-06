/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern int ieee80211_output(int interface, void *buffer, uint16_t length);

/* Use a non-builtin C name to preserve the external memcpy calls. */
extern void *wapi_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void *(*wapi_alloc_fn)(size_t);
typedef void (*wapi_free_fn)(void *);

int wapi_sm_ether_send(uint8_t *sm, uint8_t *dst, uint32_t ether_type,
                       uint8_t *payload, uint32_t payload_length)
{
    enum {
        ETHER_HEADER_SIZE = 14,
        SOURCE_ADDRESS_OFFSET = 204,
        OSI_ALLOC_SLOT = 360 / 4,
        OSI_FREE_SLOT = 176 / 4
    };

    uint32_t frame_length = (uint32_t)(uint16_t)payload_length
                          + ETHER_HEADER_SIZE;
    wapi_alloc_fn alloc = (wapi_alloc_fn)g_osi_funcs_p[OSI_ALLOC_SLOT];
    uint8_t *frame = alloc(frame_length);

    if (frame == NULL)
        return -2;

    wapi_memcpy(frame, dst, 6);
    wapi_memcpy(frame + 6, sm + SOURCE_ADDRESS_OFFSET, 6);

    uint16_t wire_type = (uint16_t)(((ether_type << 8) & UINT32_C(0xffff))
                                   | (ether_type >> 8));
    frame[12] = (uint8_t)wire_type;
    frame[13] = (uint8_t)(wire_type >> 8);

    wapi_memcpy(frame + ETHER_HEADER_SIZE, payload, payload_length);
    (void)ieee80211_output(0, frame, (uint16_t)frame_length);

    wapi_free_fn release = (wapi_free_fn)g_osi_funcs_p[OSI_FREE_SLOT];
    release(frame);
    return 0;
}
