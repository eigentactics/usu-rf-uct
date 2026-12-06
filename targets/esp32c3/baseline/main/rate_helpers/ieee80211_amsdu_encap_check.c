/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "pp/pp.h"

#define EB(f)  offsetof(struct net80211_ebuf, f)
#define LLD(f) offsetof(struct net80211_lldesc, f)
#define TXD(f) offsetof(struct net80211_txdesc, f)

extern void *ieee80211_search_node(uint32_t, const uint8_t *, uint32_t *);
extern uint32_t ieee80211_classify(void *, void *);

static inline __attribute__((always_inline)) uint8_t *load_pointer(const uint8_t *src)
{
    uint8_t *value;
    __builtin_memcpy(&value, __builtin_assume_aligned(src, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) uint32_t load_word(const uint8_t *src)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(src, sizeof(value)), sizeof(value));
    return value;
}

int ieee80211_amsdu_encap_check(uint8_t *first, uint8_t *second)
{
    const uint8_t *first_addr = load_pointer(load_pointer(first + EB(desc)) + LLD(buf));
    const uint8_t *second_addr = load_pointer(load_pointer(second + EB(desc)) + LLD(buf));
    uint32_t second_if = PP_TXDESC_IFX(load_word(load_pointer(second + EB(txdesc)) + TXD(control)));
    uint32_t first_if = PP_TXDESC_IFX(load_word(load_pointer(first + EB(txdesc)) + TXD(control)));

    if (second_if != first_if)
        return 0;

    uint32_t search_result;
    void *node = ieee80211_search_node(second_if, second_addr, &search_result);
    if (node == NULL)
        return 0;

    if (second_if != 0) {
        int (*volatile compare)(const void *, const void *, size_t) = memcmp;
        if (compare(first_addr, second_addr, 6) != 0)
            return 0;
    }

    uint32_t classification = ieee80211_classify(node, second);
    /* classification low nibble: the TID ieee80211_classify() returns */
    uint32_t first_class = load_word(load_pointer(first + EB(txdesc)) + TXD(classification)) & 15u;
    return first_class == classification;
}
