/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "pp/esf_buf.h"
#include "pp/trc.h"

extern uint8_t g_mesh_is_started;
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_assert(int, const char *, const char *, uint32_t);

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

/* Read through a byte view with the pinned struct esf_txdesc offsets; the
   memcpy loads keep this body's byte-wise access shape. */
#define D(field) offsetof(struct esf_txdesc, field)
int rcReachRetryLimit(const struct esf_txdesc *txdesc)
{
    const uint8_t *desc = (const uint8_t *)txdesc;

    if (desc == NULL) {
        wifi_log(6, 512, 1, "desc is null");
        wifi_assert(0, "trc.c", "rcReachRetryLimit", 0xacd);
        return 0;
    }

    /* A probe response gives up after five attempts. */
    if (desc[D(rate_attempts)] > 4 && (load_u32(desc + D(word0)) & ESF_TXDESC_PROBE_RESP) != 0)
        return 1;

    const struct rc_sched *sched =
        (const struct rc_sched *)(uintptr_t)load_u32(desc + D(sched));
    if (sched == NULL) {
        uint32_t flag = (load_u32(desc + D(word4)) >> 19) & UINT32_C(1);
        uint32_t tid = load_u32(desc + D(word1)) & UINT32_C(15);
        uint32_t word = load_u32(desc + D(word0));
        wifi_log(6, 512, 1,
                 "sched is null, if=%d tid=%d flags=%x",
                 (unsigned)flag, (unsigned)tid, (unsigned)word);
        wifi_assert(0, "trc.c", "rcReachRetryLimit", 0xad8);
        return 0;
    }

    uint8_t mesh_started = g_mesh_is_started;
    unsigned count = desc[D(rate_attempts)];
    unsigned limit = sched->retry_limit;
    if (mesh_started != 0 && limit > 11)
        limit = 11;

    return count >= limit;
}
