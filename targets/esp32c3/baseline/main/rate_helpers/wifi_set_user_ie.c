/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/ic.h"

extern void **g_osi_funcs_p;

struct user_ie {
    uint8_t type;
    uint8_t oui[3];
    void *payload;
    uint8_t length;
};

typedef struct user_ie *user_ie_slot_t __attribute__((__may_alias__));
typedef void *(*osi_malloc_t)(size_t);
typedef void (*osi_free_t)(void *);

_Static_assert(offsetof(struct user_ie, payload) == 4, "payload offset");
_Static_assert(offsetof(struct user_ie, length) == 8, "length offset");
_Static_assert(sizeof(struct user_ie) == 12, "user IE size");

int wifi_set_user_ie(uint8_t enable, const uint8_t *oui, uint8_t type,
                     const void *payload, uint8_t length)
{
    if (type > 4)
        return 0;

    if (enable && (oui == NULL || payload == NULL ||
                   length == 0 || length > 247))
        return 0;

    volatile user_ie_slot_t *slot =
        (volatile user_ie_slot_t *)((uint8_t *)&g_ic +
            offsetof(struct ieee80211com, user_ie) + sizeof(void *) * type);
    struct user_ie *entry = *slot;

    if (enable) {
        if (entry != NULL)
            return 0;

        entry = ((osi_malloc_t)g_osi_funcs_p[90])(sizeof(*entry));
        *slot = entry;
        if (entry == NULL)
            return 0;

        entry->type = type;
        entry->payload = ((osi_malloc_t)g_osi_funcs_p[90])(length);

        entry = *slot;
        if (entry->payload == NULL) {
            /* The original frees the entry without clearing the slot. */
            ((osi_free_t)g_osi_funcs_p[44])(entry);
            return 0;
        }

        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(entry->oui, oui, 3);
        entry = *slot;
        copy(entry->payload, payload, length);
        entry = *slot;
        entry->length = length;
    } else if (entry != NULL) {
        void *old_payload = entry->payload;
        if (old_payload != NULL)
            ((osi_free_t)g_osi_funcs_p[44])(old_payload);

        ((osi_free_t)g_osi_funcs_p[44])(*slot);
        *slot = NULL;
    }

    if (type == 0 && g_ic.init_state > 1)
        g_ic.beacon_update_pending = 1;

    return 1;
}
