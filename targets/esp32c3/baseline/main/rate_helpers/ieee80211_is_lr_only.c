/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/node.h"

/* A peer is LR-only once ieee80211_setup_lr_rates() has stored its LR element. */
int ieee80211_is_lr_only(const struct net80211_node *node)
{
    return node != NULL && node->lr_rates_id != 0;
}
