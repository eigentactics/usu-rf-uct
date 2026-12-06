/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int mac_tx_set_plcp0(void *);
extern int mac_tx_set_plcp1(void *);
extern int mac_tx_set_plcp2(void *);
extern int mac_tx_set_duration(void *);
extern int mac_tx_set_htsig(void *, void *);
extern int mac_tx_set_txop_q(void *);
extern int mac_tx_set_pti(void *);

int hal_mac_tx_set_ppdu(void *ppdu, void *htsig_arg)
{
    (void)mac_tx_set_plcp0(ppdu);
    (void)mac_tx_set_plcp1(ppdu);
    (void)mac_tx_set_plcp2(ppdu);
    (void)mac_tx_set_duration(ppdu);
    (void)mac_tx_set_htsig(ppdu, htsig_arg);
    (void)mac_tx_set_txop_q(ppdu);
    (void)mac_tx_set_pti(ppdu);
    return 0;
}
