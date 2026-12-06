/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

void mt_recv_cb(const void *recv_info, const uint8_t *data, int data_len)
{
    mt_recv_cb_t handler = g_mt.recv_cb;

    if (handler != NULL)
        handler(recv_info, data, data_len);
}
