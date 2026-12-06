/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"

extern uint8_t g_ic[];
extern uint8_t offchan_tx_progress_in;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int pm_offchan_is_waiting(void);
extern void pm_offchan_execute_ready_cb(uint32_t);
extern uint8_t *chm_get_home_channel(void);
extern void chm_return_home_channel(void);
extern void chm_release_lock(void);
extern void pm_on_channel(void);
extern void pm_wake_done(void);
extern void sta_reset_beacon_timeout(void);
extern void offchan_send_action_tx_status(uint32_t, uint32_t);
extern void ic_ebuf_recycle_tx(void *);

typedef uint8_t *byte_ptr __attribute__((__may_alias__));
typedef uint32_t word32 __attribute__((__may_alias__));

struct offchan_time {
    int64_t seconds;
    int32_t microseconds;
};

_Static_assert(sizeof(void *) == 4 && sizeof(long) == 4, "requires ILP32");
_Static_assert(offsetof(struct offchan_time, microseconds) == 8,
               "unexpected OSI time layout");

static inline byte_ptr *link_at(uint8_t *base, size_t offset)
{
    return (byte_ptr *)(base + offset);
}

void offchan_txop_end(void *arg, uint32_t reason)
{
    if (pm_offchan_is_waiting() != 0)
        pm_offchan_execute_ready_cb(4);

    const uint8_t *home = chm_get_home_channel();
    struct offchan_time now;
    g_osi_funcs_p->_get_time(&now);

    wifi_log(1, 2, 4, "OFFCHAN-Tx: Ending op at %llu.%llu, returning to Channel %u",
             (long long)now.seconds, (long long)now.microseconds,
             (unsigned)home[0]);

    byte_ptr *head = link_at(g_ic, 420);
    byte_ptr *tail_link = link_at(g_ic, 424);
    uint8_t *node = *head;

    while (node != NULL) {
        uint8_t *descriptor = *link_at(node, 44);
        if ((*(const word32 *)descriptor & UINT32_C(0x10000)) != 0) {
            uint8_t *first = *head;
            uint8_t *next;

            if (node == first) {
                next = *link_at(first, 40);
                *head = next;
                if (next == NULL)
                    *tail_link = (uint8_t *)head;
            } else {
                uint8_t *prev = first;
                while (*link_at(prev, 40) != node)
                    prev = *link_at(prev, 40);

                byte_ptr *prev_link = link_at(prev, 40);
                next = *link_at(node, 40);
                *prev_link = next;
                if (next == NULL)
                    *tail_link = (uint8_t *)prev_link;
            }

            ic_ebuf_recycle_tx(node);
        }

        /* The original reads this link after any recycle call. */
        node = *link_at(node, 40);
    }

    offchan_tx_progress_in = 0;
    chm_return_home_channel();
    if (g_offchan_ctx.on_channel == 0)
        pm_on_channel();
    pm_wake_done();
    sta_reset_beacon_timeout();

    if (reason == 4)
        offchan_send_action_tx_status((uint8_t)g_offchan_ctx.ifx, OFFCHAN_TX_STATUS_OP_CANCELLED);
    else if (reason == 0)
        offchan_send_action_tx_status((uint8_t)g_offchan_ctx.ifx, OFFCHAN_TX_STATUS_DURATION_COMPLETED);

    chm_release_lock();
    if (arg != NULL)
        g_osi_funcs_p->_free(arg);

    /* Keep the external memset call rather than lowering it to stores. */
    void *(*volatile clear_ctx)(void *, int, size_t) = memset;
    clear_ctx(&g_offchan_ctx, 0, sizeof g_offchan_ctx);
    g_offchan_packet_lifetime = 0;
}
