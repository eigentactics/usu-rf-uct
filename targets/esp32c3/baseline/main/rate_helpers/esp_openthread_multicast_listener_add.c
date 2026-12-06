/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct ListenerSource ListenerSource;
typedef struct MulticastListener MulticastListener;
typedef struct NetifListenerList NetifListenerList;

struct ListenerSource {
    uint8_t address[20];
    ListenerSource *next;
};

struct MulticastListener {
    uint8_t address[20];
    ListenerSource *sources;
    MulticastListener *next;
};

struct NetifListenerList {
    uint32_t reserved;
    MulticastListener *listeners;
};

_Static_assert(sizeof(ListenerSource) == 24, "RV32 source layout");
_Static_assert(offsetof(MulticastListener, sources) == 20, "RV32 source offset");
_Static_assert(offsetof(MulticastListener, next) == 24, "RV32 listener link offset");
_Static_assert(sizeof(MulticastListener) == 28, "RV32 listener layout");
_Static_assert(offsetof(NetifListenerList, listeners) == 4, "RV32 list head offset");

extern void *esp_openthread_get_backbone_netif(void);
extern void *esp_openthread_get_lwip_backbone_netif(void);
extern void *esp_netif_get_handle_from_ifkey(const char *);
extern void *to_underlying_lwip_netif(void *);
extern uint32_t esp_log_timestamp(void);
extern char *ip6addr_ntoa(const void *);
extern void esp_log(int, const char *, const char *, ...);
extern NetifListenerList *find_or_create_netif_listener_list(void *);
extern int send_mldv2_joinleave_netif(void *, const void *, int);
extern void free_multicast_listener(MulticastListener *);

/* Keep these as external calls even when compiler builtins are enabled. */
extern void *listener_copy(void *, const void *, size_t) __asm__("memcpy");
extern int listener_compare(const void *, const void *, size_t) __asm__("memcmp");

uint32_t esp_openthread_multicast_listener_add(uint32_t group_arg,
                                             uint32_t source_arg,
                                             uint32_t netif_arg)
{
    const void *group = (const void *)(uintptr_t)group_arg;
    const void *source = (const void *)(uintptr_t)source_arg;
    void *netif = (void *)(uintptr_t)netif_arg;
    uint32_t first_word = *(const uint32_t *)group;

    if ((first_word & UINT32_C(0xff)) != UINT32_C(0xff))
        return 258;

    if ((((first_word & UINT32_C(0x8fff)) - UINT32_C(511))
         & ~UINT32_C(0x100)) == 0)
        return 0;

    if (to_underlying_lwip_netif(esp_openthread_get_backbone_netif()) != netif &&
        to_underlying_lwip_netif(esp_netif_get_handle_from_ifkey("OT_DEF")) != netif)
        return 0;

    uint32_t timestamp = esp_log_timestamp();
    char *group_text = ip6addr_ntoa(group);
    /* Retail: esp_log(3, .LC0 "OPENTHREAD", fmt, timestamp, .LC0, ip6addr_ntoa(group)). */
    esp_log(3, "OPENTHREAD", "I (%lu) %s: Multicast listener add: %s\n", timestamp, "OPENTHREAD", group_text);

    NetifListenerList *list = find_or_create_netif_listener_list(netif);
    if (list == NULL)
        return 257;

    MulticastListener *listener = list->listeners;
    while (listener != NULL) {
        if (listener_compare(listener, group, 16) == 0) {
            ListenerSource *entry = listener->sources;
            while (entry != NULL) {
                if (listener_compare(entry, source, 16) == 0)
                    return 0;
                entry = entry->next;
            }

            entry = malloc(sizeof *entry);
            if (entry == NULL)
                return 257;

            listener_copy(entry, source, 20);
            entry->next = listener->sources;
            listener->sources = entry;
            return 0;
        }
        listener = listener->next;
    }

    listener = malloc(sizeof *listener);
    if (listener == NULL)
        return 257;

    listener_copy(listener, group, 20);
    listener->next = NULL;

    ListenerSource *entry = malloc(sizeof *entry);
    if (entry == NULL) {
        free(listener);
        return 257;
    }

    listener_copy(entry, source, 20);
    entry->next = NULL;
    listener->sources = entry;

    if (esp_openthread_get_lwip_backbone_netif() != netif) {
        void *backbone = esp_openthread_get_lwip_backbone_netif();
        if (send_mldv2_joinleave_netif(backbone, group, 1) != 0) {
            free_multicast_listener(listener);
            return UINT32_MAX;
        }
    }

    listener->next = list->listeners;
    list->listeners = listener;
    return 0;
}
