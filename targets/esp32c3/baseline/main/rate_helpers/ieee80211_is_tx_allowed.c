/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/node.h"

/* `state` is the node; `allowed` says the frame is EAPOL or WAI. */
int ieee80211_is_tx_allowed(uint8_t *state, int allowed)
{
    uint8_t mode = state[offsetof(struct net80211_node, security_protocol)];

    /* No key exchange in progress: anything goes; during WPA or WAPI key
       setup only the handshake frames. */
    if (mode == 0)
        return 1;
    if (mode <= NET80211_SECURITY_PROTOCOL_WAPI)
        return allowed;
    return 0;
}
