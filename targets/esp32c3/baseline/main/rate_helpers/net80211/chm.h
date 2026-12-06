/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Layout of *g_chm, the channel manager state owned by wl_chm.o.
 *
 * Every field below is evidenced by wl_chm.o accessors and cross-checked
 * against retail RV32 loads/stores (tools/structmap.py). Offsets are
 * pinned by _Static_assert.
 */
#ifndef NET80211_CHM_H
#define NET80211_CHM_H

#include <stddef.h>
#include <stdint.h>

#define CHM_CHANNEL_MIN 1
#define CHM_CHANNEL_MAX 14

typedef void (*chm_op_cb_t)(void *arg, int status);

struct chm_chan {
    uint8_t primary;                 /* +0x0: channel number (1..14, or 0xff = idle) */
    uint8_t secondary;               /* +0x1: secondary channel offset (0=none, 1=above, 2=below) */
};

struct chm_op {
    struct chm_chan chan;            /* +0x00 (+0x04 in chm_state): target channel (0xff = idle) */
    uint8_t reserved_02[2];
    uint32_t min_duration;           /* +0x04 (+0x08): min stay duration (ms) */
    uint32_t max_duration;           /* +0x08 (+0x0c): max stay duration (ms) */
    void *cb_arg;                    /* +0x0c (+0x10): argument passed to start_cb / end_cb */
    chm_op_cb_t start_cb;            /* +0x10 (+0x14): invoked in chm_change_channel() */
    chm_op_cb_t end_cb;              /* +0x14 (+0x18): invoked in chm_end_op() */
};

struct chm_chan_info {
    uint8_t num;                     /* +0x0: IEEE channel number (1..14) */
    uint8_t reserved_01;
    uint16_t freq;                   /* +0x2: center frequency in MHz (2412..2484) */
    uint32_t reserved_04;
    uint32_t flags;                  /* +0x8: channel flags (initialized to 131 / 0x83) */
};

struct chm_state {
    void *ic;                        /* +0x00: saved argument passed to chm_init() */
    struct chm_op op;                /* +0x04: active channel operation (24 bytes) */
    chm_op_cb_t lock_cancel_cb;      /* +0x1c: chm_acquire_lock() / chm_cancel_op() */
    void *lock_cancel_ctx;           /* +0x20: context passed to lock_cancel_cb */
    uint8_t min_timer[20];           /* +0x24: ETSTimer for op.min_duration */
    uint8_t max_timer[20];           /* +0x38: ETSTimer for op.max_duration */
    union {
        uint16_t lock_word;          /* +0x4c: cleared as halfword by chm_release_lock() */
        struct {
            uint8_t locked;          /* +0x4c: non-zero while channel manager lock is held */
            uint8_t priority;        /* +0x4d: current lock priority */
        };
    };
    uint8_t reserved_4e;
    uint8_t num_channels;            /* +0x4f: initialized to 14 by chm_init() */
    uint8_t home_chan[2];            /* +0x50: chm_{get,set}_home_channel() */
    uint8_t cur_chan[2];             /* +0x52: chm_{get,set}_current_channel() */
    struct chm_chan_info channels[14]; /* +0x54: chm_get_chan_info(1..14) */
};

_Static_assert(sizeof(struct chm_op) == 24, "chm_op size");
_Static_assert(sizeof(struct chm_chan_info) == 12, "chm_chan_info size");
_Static_assert(offsetof(struct chm_state, op) == 0x04, "op");
_Static_assert(offsetof(struct chm_state, op.min_duration) == 0x08, "min_duration");
_Static_assert(offsetof(struct chm_state, op.max_duration) == 0x0c, "max_duration");
_Static_assert(offsetof(struct chm_state, op.cb_arg) == 0x10, "cb_arg");
_Static_assert(offsetof(struct chm_state, op.start_cb) == 0x14, "start_cb");
_Static_assert(offsetof(struct chm_state, op.end_cb) == 0x18, "end_cb");
_Static_assert(offsetof(struct chm_state, lock_cancel_cb) == 0x1c, "lock_cancel_cb");
_Static_assert(offsetof(struct chm_state, lock_cancel_ctx) == 0x20, "lock_cancel_ctx");
_Static_assert(offsetof(struct chm_state, min_timer) == 0x24, "min_timer");
_Static_assert(offsetof(struct chm_state, max_timer) == 0x38, "max_timer");
_Static_assert(offsetof(struct chm_state, locked) == 0x4c, "locked");
_Static_assert(offsetof(struct chm_state, priority) == 0x4d, "priority");
_Static_assert(offsetof(struct chm_state, num_channels) == 0x4f, "num_channels");
_Static_assert(offsetof(struct chm_state, home_chan) == 0x50, "home_chan");
_Static_assert(offsetof(struct chm_state, cur_chan) == 0x52, "cur_chan");
_Static_assert(offsetof(struct chm_state, channels) == 0x54, "channels");
_Static_assert(offsetof(struct chm_state, channels[13].freq) == 0xf2, "ch14 freq");

extern struct chm_state *g_chm;

#endif
