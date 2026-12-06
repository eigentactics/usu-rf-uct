/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * SoftAP station MAC lists (ieee80211_hostap.o).
 *
 * hostap_add_in_mac_list() allocates a 12-byte entry with the OSI
 * _wifi_zalloc hook, copies the address to +4 and appends it at the tail;
 * hostap_query_mac_in_list() walks the entries from the head under
 * mac_list_lock; hostap_del_mac_info_from_list() unlinks one, updating the
 * tail link, and decrements the count. The four list heads are 12-byte
 * retail .bss objects, selected by enum hostap_mac_list_type.
 */
#ifndef NET80211_HOSTAP_H
#define NET80211_HOSTAP_H

#include <stddef.h>
#include <stdint.h>

/* Index into the four lists, in the order the retail code tables them. */
enum hostap_mac_list_type {
    HOSTAP_MAC_LIST_DEAUTH = 0,      /* at most 32 entries (hostap_add_in_mac_list) */
    HOSTAP_MAC_LIST_SA_QUERY = 1,    /* stations whose SA Query is outstanding (ap_sa_query_timeout_process) */
    HOSTAP_MAC_LIST_AUTH = 2,
    HOSTAP_MAC_LIST_ASSOC = 3,
};

struct hostap_mac_info {
    struct hostap_mac_info *next;    /* +0x0 */
    uint8_t mac[6];                  /* +0x4 */
    uint8_t reserved_0a[2];
};

/* Singly linked tail queue with a count (STAILQ head + count). */
struct hostap_mac_list {
    struct hostap_mac_info *first;   /* +0x0 */
    struct hostap_mac_info **last;   /* +0x4: &first when empty, else &tail->next */
    uint32_t count;                  /* +0x8 */
};

_Static_assert(offsetof(struct hostap_mac_info, mac) == 4, "mac");
_Static_assert(sizeof(struct hostap_mac_info) == 12, "12-byte zalloc");
_Static_assert(offsetof(struct hostap_mac_list, count) == 8, "count");
_Static_assert(sizeof(struct hostap_mac_list) == 12, "retail list head size");

extern void *mac_list_lock;
extern struct hostap_mac_list g_deauth_mac_list;
extern struct hostap_mac_list g_sa_query_mac_list;
extern struct hostap_mac_list g_auth_mac_list;
extern struct hostap_mac_list g_assoc_mac_list;

#endif
