/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern void ic_del_key(uint8_t key_idx);
extern void ieee80211_mt_key_clear_mask(uint8_t ifidx, uint8_t key_idx);

void mt_clear_lmk(struct mt_peer *peer)
{
    ic_del_key(peer->key->hw_key_index);
    ieee80211_mt_key_clear_mask(peer->ifidx, peer->key->hw_key_index);
}
