/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *chm_get_home_channel(void);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static uint8_t *load_context(const uint8_t *arg)
{
    return (uint8_t *)(uintptr_t)load_le32(arg);
}

uint8_t *ieee80211_add_htinfo_body(uint8_t *out, uint8_t *arg)
{
    uint8_t *initial_ctx;

    if (arg == NULL || (initial_ctx = load_context(arg)) == NULL) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_ht.c", 2863);
        for (;;) {
        }
    }

    /* Preserve the external memset call even when built with optimization. */
    void *(*volatile clear_body)(void *, int, size_t) = memset;
    clear_body(out, 0, 22);

    out[0] = chm_get_home_channel()[0];

    uint8_t *ctx = load_context(arg);
    uint8_t flags = (uint8_t)((load_le32(ctx + 324) >> 26) & 8u);
    out[1] = flags;

    uint8_t side = initial_ctx[323];
    if (side == 1 && (uint8_t)(initial_ctx[322] - 1) <= 8u) {
        out[1] = (uint8_t)(flags | 1u);
    } else if (side == 2 && (uint8_t)(initial_ctx[322] - 5) <= 8u) {
        out[1] = (uint8_t)(flags | 3u);
    }

    side = initial_ctx[323];
    if ((side == 1 && (uint8_t)(initial_ctx[322] - 1) <= 8u) ||
        (side == 2 && (uint8_t)(initial_ctx[322] - 5) <= 8u)) {
        out[1] |= 4u;
    }

    ctx = load_context(arg);
    out[2] = ctx[420];
    ctx = load_context(arg);

    for (unsigned i = 0; i < ctx[421]; ++i) {
        unsigned entry = ctx[422 + i];
        unsigned index = entry & 127u;

        if ((entry & 128u) != 0 && index != 127u) {
            out[6 + (index >> 3)] |= (uint8_t)(1u << (index & 7u));
        }
    }

    return out + 22;
}
