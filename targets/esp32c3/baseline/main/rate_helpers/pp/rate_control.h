/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a(rate_control.o): the per-rate control table our_controls_ptr
 * points at, one 8-byte entry per PHY rate code. The rate_control.o
 * accessors are the only readers, and each field is named after the one
 * that returns it; reserved_<offset> is unread.
 */
#ifndef PP_RATE_CONTROL_H
#define PP_RATE_CONTROL_H

#include <stddef.h>
#include <stdint.h>

struct rc_rate_control {
    /* RC_GetDuration(): microseconds per bit, as an 18-bit binary
       fraction (duration = bits * factor >> 18, rounded up). */
    uint32_t duration_factor;
    /* RC_GetAckTime() returns this from the ctrl_rate entry: the time of
       an ACK at this rate. */
    uint16_t ack_time;
    /* Rate code of the control response to a frame at this rate:
       RC_GetAckRate(), RC_GetRtsRate(), RC_GetBlockAckTime(). */
    uint8_t ctrl_rate;
    uint8_t reserved_7;
};

_Static_assert(sizeof(struct rc_rate_control) == 8, "rate entry stride");
_Static_assert(offsetof(struct rc_rate_control, ack_time) == 4, "ack_time");
_Static_assert(offsetof(struct rc_rate_control, ctrl_rate) == 6, "ctrl_rate");

extern struct rc_rate_control *our_controls_ptr;

#endif
