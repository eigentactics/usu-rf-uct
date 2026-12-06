/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int send_inval(uint8_t *, int, int, void *);
extern int recv_inval(uint8_t *, const uint8_t *, const uint8_t *, const uint8_t *);

void *ba_send_action[3] = { send_inval, send_inval, send_inval };
void *ht_send_action[1] = { send_inval };
void *vendor_send_action[1] = { send_inval };
void *sa_query_send_action[2] = { send_inval, send_inval };
void *public_send_action[34] = {
    send_inval, send_inval, send_inval, send_inval, send_inval, send_inval,
    send_inval, send_inval, send_inval, send_inval, send_inval, send_inval,
    send_inval, send_inval, send_inval, send_inval, send_inval, send_inval,
    send_inval, send_inval, send_inval, send_inval, send_inval, send_inval,
    send_inval, send_inval, send_inval, send_inval, send_inval, send_inval,
    send_inval, send_inval, send_inval, send_inval,
};

void *ba_recv_action[3] = { recv_inval, recv_inval, recv_inval };
void *ht_recv_action[1] = { recv_inval };
void *sa_query_recv_action[2] = { recv_inval, recv_inval };
void *vendor_recv_action[1] = { recv_inval };
void *public_recv_action[34] = {
    recv_inval, recv_inval, recv_inval, recv_inval, recv_inval, recv_inval,
    recv_inval, recv_inval, recv_inval, recv_inval, recv_inval, recv_inval,
    recv_inval, recv_inval, recv_inval, recv_inval, recv_inval, recv_inval,
    recv_inval, recv_inval, recv_inval, recv_inval, recv_inval, recv_inval,
    recv_inval, recv_inval, recv_inval, recv_inval, recv_inval, recv_inval,
    recv_inval, recv_inval, recv_inval, recv_inval,
};
