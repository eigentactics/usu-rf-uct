/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* SmartConfig scan-result list (pAPListHead / pAPListTral), libsmartconfig.a.
 *
 * Evidence (retail sc_sniffer.o / sc_ieee80211.o, local/structmap/libsmartconfig.json):
 * - size 92: sc_add_bss and sc_init_sniffer_glob allocate (92, 1) per node.
 * - next @88: every walker loads +88 until NULL; sc_add_bss appends by
 *   writing the old tail's +88 and clears the new node's +88.
 * - bssid @0: sc_get_apinfo memcmp()s 6 bytes at +0 with its lookup key;
 *   sc_add_bss copies 6 bytes there from the record's BSSID.
 * - ssid @51: sc_get_apinfo_by_ssid strcmp()s +51 with its ssid argument;
 *   sc_add_bss copies 32 bytes there.
 * - channel @84: sc_add_bss stores the record's primary channel there and
 *   sets bit (1 << channel) in the SnifGlob channel mask.
 * pAPListHead is a sentinel node: lookups start at pAPListHead->next.
 * Other offsets are read by the frame decoders but not yet identified.
 */
#ifndef SMARTCONFIG_AP_LIST_H
#define SMARTCONFIG_AP_LIST_H

#include <stddef.h>
#include <stdint.h>

struct sc_ap_node {
    uint8_t bssid[6];
    uint8_t reserved_6[51 - 6];
    char ssid[33];
    uint8_t channel;
    uint8_t reserved_85[3];
    struct sc_ap_node *next;
};

_Static_assert(offsetof(struct sc_ap_node, bssid) == 0, "bssid");
_Static_assert(offsetof(struct sc_ap_node, ssid) == 51, "ssid");
_Static_assert(offsetof(struct sc_ap_node, channel) == 84, "channel");
_Static_assert(offsetof(struct sc_ap_node, next) == 88, "next");
_Static_assert(sizeof(struct sc_ap_node) == 92, "sc_ap_node size");

extern struct sc_ap_node *pAPListHead;
extern struct sc_ap_node *pAPListTral;

#endif
