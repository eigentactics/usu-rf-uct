/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

/* Byte/slot views of g_ic and *g_osi_funcs_p under local names. */
extern uint8_t raw_ic[] __asm__("g_ic");
extern void **raw_osi_funcs __asm__("g_osi_funcs_p");
#define OSI_SLOT(f) (offsetof(struct wifi_osi_funcs, f) / sizeof(void *))
#define WH(f) offsetof(struct net80211_frame, f)
extern void *g_wifi_global_lock;

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void *cnx_node_search(const uint8_t *);

/* Keep the calls to memcmp external rather than using a compiler builtin. */
extern int raw_frame_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef const uint8_t *raw_frame_ptr __attribute__((__may_alias__));
typedef void (*raw_frame_lock_fn)(void *);

int ieee80211_raw_frame_sanity_check(uint32_t ifx, const uint8_t *frame,
                                    int len, int en_sys_seq)
{
    const uint8_t *iface;
    uint8_t mac[6];
    unsigned fc0, fc1, type, subtype;
    int source_diff;
    int rc = 0;

    if (frame == NULL) {
        wifi_log(1, 64, 1, "invalid buffer");
        return ESP_ERR_INVALID_ARG;
    }
    if (len < (int)sizeof(struct net80211_frame) || len > 1500) {
        wifi_log(1, 64, 1, "invalid buffer length: %d", (int)len);
        return ESP_ERR_INVALID_ARG;
    }

    ((raw_frame_lock_fn)raw_osi_funcs[OSI_SLOT(_mutex_lock)])(g_wifi_global_lock);

    iface = NULL;
    if (ifx <= NET80211_IFACE_AP)  /* sta_vif, then ap_vif */
        iface = *(const raw_frame_ptr *)(raw_ic + offsetof(struct ieee80211com, sta_vif) + 4 * ifx);
    if (iface == NULL) {
        wifi_log(1, 64, 1, "invalid interface %d", (unsigned)ifx);
        rc = ESP_ERR_WIFI_IF;
        goto unlock;
    }

    fc1 = frame[WH(fc1)];
    fc0 = frame[WH(fc0)];
    type = fc0 & IEEE80211_FC0_TYPE_MASK;
    subtype = fc0 & IEEE80211_FC0_SUBTYPE_MASK;

    if (fc1 & IEEE80211_FC1_PROTECTED) {
        wifi_log(1, 64, 1, "invalid frame control, unsupport crypto frame");
        goto invalid;
    }
    if (type == IEEE80211_FC0_TYPE_DATA) {
        if (subtype & IEEE80211_FC0_SUBTYPE_QOS_DATA) {
            wifi_log(1, 64, 1, "unsupport QoS frame type: %x%x", (unsigned)type, (unsigned)subtype);
            goto invalid;
        }
    } else if (type != IEEE80211_FC0_TYPE_MGT ||
               (subtype != IEEE80211_FC0_SUBTYPE_BEACON &&
                (fc0 & 0xe0) != IEEE80211_FC0_SUBTYPE_PROBE_REQ /* probe request or response */ &&
                subtype != IEEE80211_FC0_SUBTYPE_ACTION)) {
        wifi_log(1, 64, 1, "unsupport frame type: %x%x", (unsigned)type, (unsigned)subtype);
        goto invalid;
    }

    wifi_get_macaddr((uint8_t)ifx, mac);
    source_diff = raw_frame_memcmp(mac, frame + WH(addr2), 6);

    if (ifx == NET80211_IFACE_STA) {
        const uint8_t *peer = *(const raw_frame_ptr *)(iface + offsetof(struct net80211_vap, bss));
        if (peer == NULL ||
            raw_frame_memcmp(peer + offsetof(struct net80211_node, macaddr), frame + WH(addr1), 6) != 0)
            goto unlock;
    } else {
        if (cnx_node_search(frame + WH(addr1)) == NULL)
            goto unlock;
    }

    if (source_diff != 0)
        goto unlock;

    if (!en_sys_seq) {
        wifi_log(1, 64, 1, "en_sys_seq should be true to avoid side-effect to WiFi connection");
        goto invalid;
    }

    fc1 = frame[WH(fc1)];
    if (fc1 & (IEEE80211_FC1_MORE_FRAG | IEEE80211_FC1_RETRY |
               IEEE80211_FC1_PWR_MGT | IEEE80211_FC1_MORE_DATA)) {
        wifi_log(1, 64, 1, "invalid frame control, retry/power/frag/more data bit should not set");
        goto invalid;
    }

    if ((frame[WH(fc0)] & IEEE80211_FC0_TYPE_MASK) == IEEE80211_FC0_TYPE_DATA) {
        if (ifx == NET80211_IFACE_STA && (fc1 & IEEE80211_FC1_DIR_MASK) != IEEE80211_FC1_DIR_TODS) {
            wifi_log(1, 64, 1, "invalid frame control, sta->ap ToDS should be 1, FromDS should be 0");
            goto invalid;
        }
        if (ifx == NET80211_IFACE_AP && (fc1 & IEEE80211_FC1_DIR_MASK) != IEEE80211_FC1_DIR_FROMDS) {
            wifi_log(1, 64, 1, "invalid frame control, ap->sta ToDS should be 0, FromDS should be 1");
            goto invalid;
        }
    }
    goto unlock;

invalid:
    rc = ESP_ERR_INVALID_ARG;
unlock:
    ((raw_frame_lock_fn)raw_osi_funcs[OSI_SLOT(_mutex_unlock)])(g_wifi_global_lock);
    return rc;
}
