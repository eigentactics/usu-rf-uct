/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern int offchan_action_tx_req(void *, uint8_t);

int wifi_action_tx_process(void *arg)
{
    const uint8_t *bytes = arg;
    uint8_t selector = bytes[8];
    void *request;

    memcpy(&request, bytes + 20, sizeof request);
    return offchan_action_tx_req(request, selector);
}
