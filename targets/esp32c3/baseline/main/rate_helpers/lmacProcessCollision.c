/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "pp/lmac.h"

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern int lmacIsLongFrame(void *);
extern void lmacProcessLongRetryFail(void *, uint8_t, uint8_t);
extern void lmacProcessShortRetryFail(void *, uint8_t, uint8_t, uint8_t);

static uint32_t collision_load_u32(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

void lmacProcessCollision(uint8_t ac_index, uint32_t unused)
{
    (void)unused;

    wifi_assert(ac_index < LMAC_AC_NUM, "lmac.c", "lmacProcessCollision", 1327);
    struct lmac_ac *ac = (struct lmac_ac *)(our_instances_ptr +
                         (size_t)ac_index * sizeof(struct lmac_ac));

    /* ac->frame, read byte-wise as this body has always done. */
    wifi_assert(collision_load_u32(&ac->frame) != 0, "lmac.c", "lmacProcessCollision", 1329);
    wifi_assert(ac->state == LMAC_AC_STATE_TRANSMITTING,
                "lmac.c", "lmacProcessCollision", 1330);

    uint8_t *frame = (uint8_t *)(uintptr_t)collision_load_u32(&ac->frame);
    const void *descriptor = (const void *)(uintptr_t)
        collision_load_u32(frame + offsetof(struct esf_buf, txdesc));

    if ((collision_load_u32(descriptor) & LMAC_TXDESC_RETRY_CLASS_MASK) == 0 &&
        lmacIsLongFrame(frame) != 0) {
        lmacProcessLongRetryFail(ac, 1, 0);
    } else {
        lmacProcessShortRetryFail(ac, 1, 1, 0);
    }
}
