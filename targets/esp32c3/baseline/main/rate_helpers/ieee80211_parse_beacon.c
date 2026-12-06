/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/input.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

/*
 * Target: ESP32-C3, RV32IMC, little-endian ILP32.
 *
 * The listing does not include the contents of jump tables .L161 and .L167
 * or the three logging strings. The switch entries below are inferred from
 * the handlers and the 802.11 element IDs. The diagnostic text is a
 * substitute; exact log text cannot be recovered from the listing.
 */

extern uint8_t *parse_beacon_nvs __asm__("g_wifi_nvs");
extern uint8_t esp_mesh_quick_funcs[];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ieee80211_regdomain_chan_in_range(uint8_t);
extern int is_rsne_override_oui(const uint8_t *);

static uint16_t load16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t load32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void store16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static void store32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

static uint8_t *loadptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static void storeptr(uint8_t *p, const uint8_t *v)
{
    store32(p, (uint32_t)(uintptr_t)v);
}

typedef int (*mesh_match_fn)(const uint8_t *, const uint8_t *);
typedef int (*mesh_test_fn)(const uint8_t *);
typedef void (*vendor_fn)(void *, uint32_t, const uint8_t *,
                          const uint8_t *, int);
typedef void (*vendor_dd_fn)(uint8_t, const uint8_t *, const uint8_t *,
                             const uint8_t *, uint8_t, int);

#define PROFILE_ADDR(profile, member) \
    ((profile) + NET80211_PROFILE_OFFSET(member))
#define EBUF(field) offsetof(struct net80211_ebuf, field)
#define LLDESC(field) offsetof(struct net80211_lldesc, field)
#define FRAME(field) offsetof(struct net80211_frame, field)
#define BEACON(field) offsetof(struct net80211_beacon_body, field)
#define RX_METADATA(field) offsetof(struct net80211_rx_metadata, field)
#define NODE(field) offsetof(struct net80211_node, field)
#define VAP(field) offsetof(struct net80211_vap, field)
#define NVS(field) offsetof(struct wifi_nvs, field)

static int override_enabled(void)
{
    const uint8_t *nvs = parse_beacon_nvs;
    return nvs[NVS(sta_wpa3_com_d)] == 0 && nvs[NVS(sta_pmf_e)] != 0;
}

static void parse_vendor(uint8_t *ctx, uint8_t *out, uint8_t *ie,
                         const uint8_t *sender, uint32_t doubled, int arg)
{
    unsigned len = ie[1];

    if (len > 3 && load32(ie + 2) == UINT32_C(0x01f25000)) {
        storeptr(PROFILE_ADDR(out, wpa_ie), ie);
        return;
    }

    if (is_rsne_override_oui(ie) && override_enabled()) {
        storeptr(PROFILE_ADDR(out, rsn_override_ie), ie);
        return;
    }

    if (len > 3) {
        uint32_t type = load32(ie + 2);

        if (type == UINT32_C(0x2b9a6f50) && override_enabled()) {
            storeptr(PROFILE_ADDR(out, rsn_override_2_ie), ie);
            return;
        }
        if (len > 5 && type == UINT32_C(0x02f25000) && ie[6] <= 1) {
            storeptr(PROFILE_ADDR(out, wme_ie), ie);
            return;
        }
        if (type == UINT32_C(0x04f25000)) {
            storeptr(PROFILE_ADDR(out, wps_ie), ie);
            return;
        }
        if (type == UINT32_C(0x1c9a6f50)) {
            storeptr(PROFILE_ADDR(out, owe_transition_ie), ie);
            return;
        }
    }

    if (load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(vnd_lora_ie)) != 0 &&
        len > 3 &&
        load32(ie + 2) == UINT32_C(0x0734fe18)) {
        void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

        out[NET80211_PROFILE_OFFSET(vendor_0734fe18)] = 1;
        copy_bytes(PROFILE_ADDR(out, lr_info), ie + 7, 4);
        return;
    }

    if (load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0) {
        mesh_match_fn match =
            (mesh_match_fn)(uintptr_t)load32(esp_mesh_quick_funcs + 8);

        if (match(ie, sender) == 0) {
            static const uint8_t slots[] = {76, 84, 88, 92, 96, 100, 80, 104};
            static const uint8_t offsets[] = {
                NET80211_PROFILE_OFFSET(mesh_ie),
                NET80211_PROFILE_OFFSET(ssid_ie),
                NET80211_PROFILE_OFFSET(mesh_ie_088),
                NET80211_PROFILE_OFFSET(mesh_ie_092),
                NET80211_PROFILE_OFFSET(mesh_ie_096),
                NET80211_PROFILE_OFFSET(mesh_ie_100),
                NET80211_PROFILE_OFFSET(mesh_ie_104),
                NET80211_PROFILE_OFFSET(mesh_ie_108),
            };

            for (size_t i = 0; i < sizeof slots; ++i) {
                mesh_test_fn test = (mesh_test_fn)(uintptr_t)
                    load32(esp_mesh_quick_funcs + slots[i]);

                if (test(ie) != 0) {
                    storeptr(out + offsets[i], i == 1 ? ie + 7 : ie);
                    break;
                }
            }
            return;
        }
    }

    len = ie[1];
    if (len > 3) {
        uint32_t type = load32(ie + 2);

        if (type == UINT32_C(0x0334fe18))
            return;

        if (type == UINT32_C(0xdd34fe18)) {
            vendor_dd_fn cb = (vendor_dd_fn)(uintptr_t)load32(
                NET80211_IC_BYTES + NET80211_IC_OFFSET(user_ie_mfr_recv_cb));

            if (cb != NULL)
                cb((uint8_t)doubled, sender, ie + 7, ie + 10,
                   (uint8_t)(len - 8), arg);
            return;
        }
    }

    if ((load32(loadptr(ctx + NODE(vap)) + VAP(flags_ht)) &
         IEEE80211_FHT_VENDOR_HT) == 0) {
        if (len > 3 &&
            (load32(ie + 2) & UINT32_C(0x00ffffff)) != UINT32_C(0x0034fe18)) {
            vendor_fn cb = (vendor_fn)(uintptr_t)load32(
                NET80211_IC_BYTES + NET80211_IC_OFFSET(vnd_ie_cb));

            if (cb != NULL)
                cb(loadptr(NET80211_IC_BYTES +
                           NET80211_IC_OFFSET(vnd_ie_cb_ctx)),
                   doubled, sender, ie, arg);
        }
    } else if (len > 3) {
        uint32_t type = load32(ie + 2);

        if ((type == UINT32_C(0x334c9000) &&
             loadptr(PROFILE_ADDR(out, htcap_ie)) == NULL) ||
            (type == UINT32_C(0x344c9000) &&
             loadptr(PROFILE_ADDR(out, htinfo_ie)) == NULL)) {
            /* Both branches in the listing write offset 68. */
            storeptr(PROFILE_ADDR(out, htcap_ie), ie);
        }
    }
}

int ieee80211_parse_beacon(uint8_t *ctx, uint8_t *rx, uint8_t *out,
                           uint32_t selector, int arg)
{
    uint8_t *frame;
    uint8_t *ie;
    uint8_t *sender;
    uint8_t *p;
    unsigned body_len;
    unsigned channel;
    uint32_t doubled = selector << 1;
    int remaining;
    int seen_ssid = 0;
    int seen_ds = 0;
    int result;

    if (ctx == NULL || load32(ctx + NODE(vap)) == 0) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_input.c", 663);
        for (;;)
            ;
    }

    body_len = load16(rx + EBUF(len));
    frame = loadptr(loadptr(rx + EBUF(desc)) + LLDESC(buf));
    if (body_len <= 11)
        return 1;

    {
        void *(*volatile clear_bytes)(void *, int, size_t) = memset;
        clear_bytes(PROFILE_ADDR(out, channel), 0,
                    sizeof(struct net80211_scan_profile) -
                        NET80211_PROFILE_OFFSET(channel));
    }

    sender = frame + FRAME(addr2);
    ie = frame + sizeof(struct net80211_frame) +
         sizeof(struct net80211_beacon_body);
    remaining = (int)body_len - 12;

    store32(PROFILE_ADDR(out, rssi), (uint32_t)arg);
    {
        uint16_t interval = load16(frame + sizeof(struct net80211_frame) +
                                  BEACON(beacon_interval));
        storeptr(PROFILE_ADDR(out, timestamp),
                 frame + sizeof(struct net80211_frame) + BEACON(timestamp));
        storeptr(PROFILE_ADDR(out, sender), sender);
        store16(PROFILE_ADDR(out, beacon_interval), interval);
    }
    store16(PROFILE_ADDR(out, capinfo),
            load16(frame + sizeof(struct net80211_frame) + BEACON(capinfo)));
    channel = loadptr(rx + EBUF(rx_metadata))[RX_METADATA(channel)];
    out[NET80211_PROFILE_OFFSET(rx_channel)] = (uint8_t)channel;
    out[NET80211_PROFILE_OFFSET(channel)] = (uint8_t)channel;
    store32(PROFILE_ADDR(out, ie_length), (uint32_t)remaining);
    storeptr(PROFILE_ADDR(out, ie_start), ie);

    while (remaining > 1) {
        unsigned len = ie[1];
        unsigned step;

        if (len + 1 >= (unsigned)remaining)
            return 1;

        switch (ie[0]) {
        case IEEE80211_ELEMID_SSID:
            if (!seen_ssid) {
                storeptr(PROFILE_ADDR(out, ssid_ie), ie);
                seen_ssid = 1;
            }
            break;
        case IEEE80211_ELEMID_RATES:
            storeptr(PROFILE_ADDR(out, rates_ie), ie);
            break;
        case IEEE80211_ELEMID_DSPARMS:
            out[NET80211_PROFILE_OFFSET(channel)] = ie[2];
            seen_ds = 1;
            break;
        case IEEE80211_ELEMID_TIM:
            storeptr(PROFILE_ADDR(out, tim_ie), ie);
            out[NET80211_PROFILE_OFFSET(tim_offset)] =
                (uint8_t)((uintptr_t)ie -
                          (uintptr_t)loadptr(loadptr(rx + EBUF(desc)) +
                                             LLDESC(buf)));
            break;
        case IEEE80211_ELEMID_COUNTRY:
            storeptr(PROFILE_ADDR(out, country_ie), ie);
            break;
        case IEEE80211_ELEMID_CSA:
            storeptr(PROFILE_ADDR(out, csa_ie), ie);
            break;
        case IEEE80211_ELEMID_ERP:
            if (len == 1)
                store16(PROFILE_ADDR(out, erp_info),
                        (uint16_t)(0x100u | ie[2]));
            break;
        case IEEE80211_ELEMID_HTCAP:
            storeptr(PROFILE_ADDR(out, htcap_ie), ie);
            break;
        case IEEE80211_ELEMID_RSN:
            storeptr(PROFILE_ADDR(out, rsn_ie), ie);
            break;
        case IEEE80211_ELEMID_XRATES:
            storeptr(PROFILE_ADDR(out, xrates_ie), ie);
            break;
        case IEEE80211_ELEMID_HTINFO:
            storeptr(PROFILE_ADDR(out, htinfo_ie), ie);
            break;
        case IEEE80211_ELEMID_WAPI:
            storeptr(PROFILE_ADDR(out, wapi_ie), ie);
            break;
        case IEEE80211_ELEMID_OBSS_SCAN:
            storeptr(PROFILE_ADDR(out, obss_scan_ie), ie);
            break;
        case IEEE80211_ELEMID_EXTCAP:
            storeptr(PROFILE_ADDR(out, ext_cap_ie), ie);
            break;
        case IEEE80211_ELEMID_VENDOR:
            parse_vendor(ctx, out, ie, sender, doubled, arg);
            break;
        case IEEE80211_ELEMID_RSNXE:
            storeptr(PROFILE_ADDR(out, rsnxe_ie), ie);
            break;
        default:
            break;
        }

        /* Vendor callbacks can modify the element, so reload its length. */
        step = (unsigned)ie[1] + 2;
        remaining -= (int)step;
        ie = (uint8_t *)((uintptr_t)ie + step);
    }

    p = loadptr(PROFILE_ADDR(out, rates_ie));
    if (p == NULL) {
        result = 2;
    } else {
        unsigned rates_len = p[1];
        uint8_t *extended = loadptr(PROFILE_ADDR(out, xrates_ie));

        result = rates_len >= 16 ? 2 : 0;
        if (extended != NULL && (int)extended[1] > 15 - (int)rates_len)
            result |= 4;
    }

    p = loadptr(PROFILE_ADDR(out, ssid_ie));
    if (p == NULL || p[1] > 32)
        result |= 8;

    p = loadptr(PROFILE_ADDR(out, country_ie));
    if (p != NULL && p[1] <= 2)
        store32(PROFILE_ADDR(out, country_ie), 0);

    if (load32(NET80211_IC_BYTES + NET80211_IC_OFFSET(mesh_enabled)) != 0) {
        p = loadptr(PROFILE_ADDR(out, csa_ie));
        if (p != NULL && p[1] <= 2)
            result |= 128;
    }

    p = loadptr(PROFILE_ADDR(out, htcap_ie));
    if (p != NULL && p[1] < (p[0] == 221 ? 30 : 26))
        store32(PROFILE_ADDR(out, htcap_ie), 0);

    p = loadptr(PROFILE_ADDR(out, htinfo_ie));
    if (p == NULL) {
        if (!seen_ds)
            out[NET80211_PROFILE_OFFSET(channel)] =
                loadptr(rx + EBUF(ctrl))[8];
    } else {
        if (p[1] < (p[0] == 221 ? 26 : 22))
            store32(PROFILE_ADDR(out, htinfo_ie), 0);

        if (!seen_ds) {
            p = loadptr(PROFILE_ADDR(out, htinfo_ie));
            if (p != NULL) {
                if (p[0] == 221)
                    p += 4;
                if (ieee80211_regdomain_chan_in_range(p[2]))
                    out[NET80211_PROFILE_OFFSET(channel)] = p[2];
            }
        }
    }

    if (ieee80211_regdomain_chan_in_range(
            out[NET80211_PROFILE_OFFSET(channel)]))
        return result;

    wifi_log(1, 8, 4, "illegal channel number in ap ds, drop it , dsss is %d",
             (unsigned)out[NET80211_PROFILE_OFFSET(channel)]);
    return -1;
}
