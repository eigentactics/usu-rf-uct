/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

/*
 * hostap_input/sta_input call this with (frame, length - 4, rssi), and retail
 * forwards all three registers to the handler. A one-argument prototype only
 * worked while the compiler emitted a bare tail call; with the diagnostic's
 * -finstrument-functions the handler got clobbered a1/a2 (fixtures/ftm-fix-01
 * arity sweep).
 */
typedef void (*locp_handler_t)(const uint8_t *, uint32_t, int);

/* Group-addressed frames (address 1 bit 0) go to the registered LOCP handler. */
void ieee80211_rfid_locp_recv(const uint8_t *frame, uint32_t len, int rssi)
{
    if ((frame[4] & 1u) == 0)
        return;

    locp_handler_t handler = (locp_handler_t)g_ic.locp_recv_cb;

    if (handler != 0)
        handler(frame, len, rssi);
}
