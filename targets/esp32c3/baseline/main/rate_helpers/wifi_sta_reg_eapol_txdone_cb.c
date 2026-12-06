/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *s_eapol_txdone_cb;
extern void sta_eapol_txdone_cb(void *);
extern void ic_register_tx_cb(void *, uint32_t, uint32_t);

void wifi_sta_reg_eapol_txdone_cb(void *cb)
{
    s_eapol_txdone_cb = cb;
    ic_register_tx_cb((void *)sta_eapol_txdone_cb, 3u, 1u);
}
