/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "smartconfig/ap_list.h"

extern void **g_osi_funcs_p;
extern void *SC_TAG;
extern uint32_t g_SC_Select;
extern uint8_t SnifGlob[32];

extern void sc_smartconfig_restart(uint32_t);
extern uint8_t sc_ciper_type_transfer(uint8_t);

/* Keep both copies as external calls, even when their sizes are constant. */
extern void *sc_bss_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t sc_u16_alias __attribute__((__may_alias__));
typedef uint32_t sc_u32_alias __attribute__((__may_alias__));

typedef void *(*sc_alloc_fn)(size_t, size_t);
typedef void (*sc_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*sc_timestamp_fn)(void);

uint32_t sc_add_bss(uint32_t input)
{
    if (input == 0)
        return UINT32_MAX;

    const uint8_t *src = (const uint8_t *)(uintptr_t)input;
    sc_alloc_fn allocate = (sc_alloc_fn)g_osi_funcs_p[368 / 4];
    uint8_t *node = allocate(92, 1);

    if (node == NULL) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            sc_log_fn log_write = (sc_log_fn)osi[332 / 4];
            if (log_write != NULL) {
                const char *tag = SC_TAG;
                sc_timestamp_fn timestamp = (sc_timestamp_fn)osi[340 / 4];
                uint32_t now = timestamp();
                const char *message_tag = SC_TAG;
                log_write(1, tag, "E (%d) %s: malloc err %s %d\n",
                          (int32_t)now, message_tag, "sc_add_bss", 326);
            }
        }
        sc_smartconfig_restart(0);
        return UINT32_MAX;
    }

    struct sc_ap_node *ap = (struct sc_ap_node *)node;
    sc_bss_memcpy(ap->bssid, src + 4, sizeof(ap->bssid));
    sc_bss_memcpy(ap->ssid, src + 10, 32);
    ap->channel = src[43];
    node[46] = src[44];

    if (g_SC_Select == 3) {
        uint8_t type = src[46];
        node[47] = type;
        node[50] = src[45];
        if (type == 1) {
            *(sc_u16_alias *)(node + 48) = UINT16_C(0x0101);
        } else {
            node[48] = sc_ciper_type_transfer(src[68]);
            node[49] = sc_ciper_type_transfer(src[64]);
        }
    }

    struct sc_ap_node *old_tail = pAPListTral;
    ap->next = NULL;
    pAPListTral = ap;
    old_tail->next = ap;

    /* RV32 SLL masks the count to five bits; SRAI then extends the sign. */
    uint32_t bit = UINT32_C(1) << (src[43] & 31u);
    uint32_t high = UINT32_C(0) - (bit >> 31);
    sc_u32_alias *mask_low = (sc_u32_alias *)(SnifGlob + 8);
    sc_u32_alias *mask_high = (sc_u32_alias *)(SnifGlob + 12);
    uint32_t low_word = *mask_low;
    uint32_t high_word = *mask_high;
    *mask_low = low_word | bit;
    *mask_high = high_word | high;

    return 0;
}
