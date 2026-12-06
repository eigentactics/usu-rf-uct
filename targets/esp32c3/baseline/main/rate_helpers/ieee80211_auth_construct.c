/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/output.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"
#include "pp/pp.h"

/* g_ic.appie_ext[2]: ieee80211_set_appie() type 13 (ESP-IDF
   WIFI_APPIE_RAM_STA_AUTH), a length-prefixed body the STA appends to
   its Authentication frame (FT). */
#define IC_STA_AUTH_APPIE \
    (offsetof(struct ieee80211com, appie_ext) + 2 * sizeof(void *))

extern uint8_t g_mesh_is_root;
extern void **esp_mesh_quick_funcs;

extern int sta_is_wpa3_enabled(void);
extern void ieee80211_sta_new_state(void *, int, int);
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t,
                                                   uint32_t);
extern void *ieee80211_crypto_encap(struct net80211_node *,
                                    struct net80211_ebuf *);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void wifi_log(int, int, int, const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef const uint8_t *(*auth_payload_fn)(uint8_t *, uint32_t, int *);
typedef void (*mesh_auth_ie_fn)(uint8_t *, const uint8_t *);

static uint16_t load16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static uint32_t load32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static void store16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static void store32(uint8_t *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static int mesh_auth_ie_enabled(void)
{
    return load32((const uint8_t *)&g_ic +
                  offsetof(struct ieee80211com, mesh_enabled)) != 0 &&
           g_mesh_is_root == 0;
}

struct net80211_ebuf *ieee80211_auth_construct(
    struct net80211_node *ctx, int arg)
{
    uint8_t *ctx_bytes = (uint8_t *)ctx;
    struct net80211_vap *node = (struct net80211_vap *)load_ptr(
        ctx_bytes + offsetof(struct net80211_node, vap));
    uint16_t transaction = (uint16_t)arg;
    uint16_t status = (uint16_t)((uint32_t)arg >> 16);
    uint16_t algorithm = 0;
    uint32_t headroom = sizeof(struct net80211_frame);
    uint32_t body_size = sizeof(struct net80211_auth_body);
    int payload_len = -1;
    const uint8_t *payload = NULL;
    int append_cached = 0;
    int encrypt_challenge = 0;
    uint8_t *body;
    struct net80211_ebuf *eb;
    uint8_t *p;
    uint16_t wire_status;

    if (load32((const uint8_t *)node +
               offsetof(struct net80211_vap, iface)) == NET80211_IFACE_STA) {
        if (sta_is_wpa3_enabled() &&
            g_ic.sta_security.dot11_authmode == NET80211_DOT11_AUTH_SAE) {
            const uint8_t *cached = load_ptr((const uint8_t *)&g_ic + IC_STA_AUTH_APPIE);

            if (cached != NULL) {
                body_size += load16(cached);
                ((uint8_t *)&g_ic)[offsetof(struct ieee80211com, send_reassoc)] = 1;
                algorithm = IEEE80211_AUTH_ALG_FT;
                append_cached = 1;
            } else if (status != 0) {
                algorithm = IEEE80211_AUTH_ALG_SAE;
            } else {
                const uint8_t *ops = load_ptr(
                    (const uint8_t *)&g_ic +
                    offsetof(struct ieee80211com, wpa_cb));
                auth_payload_fn make_payload =
                    (auth_payload_fn)(uintptr_t)load32(
                        ops + offsetof(struct wpa_funcs, wpa3_build_sae_msg));

                payload = make_payload(
                    ctx_bytes + offsetof(struct net80211_node, macaddr),
                    transaction, &payload_len);
                if (payload != NULL) {
                    algorithm = IEEE80211_AUTH_ALG_SAE;
                    body_size += (uint32_t)payload_len;
                } else if (payload_len == -1) {
                    ieee80211_sta_new_state(&g_ic, 0, 256);
                    return NULL;
                }
            }
            goto allocate;
        }

        if (load32((const uint8_t *)node +
                   offsetof(struct net80211_vap, iface)) ==
                NET80211_IFACE_STA &&
            g_ic.sta_security.dot11_authmode == 8) {   /* FT: only the cached body */
            const uint8_t *cached = load_ptr((const uint8_t *)&g_ic + IC_STA_AUTH_APPIE);

            if (cached != NULL) {
                body_size += load16(cached);
                ((uint8_t *)&g_ic)[offsetof(struct ieee80211com, send_reassoc)] = 1;
                algorithm = IEEE80211_AUTH_ALG_FT;
                append_cached = 1;
            }
            goto allocate;
        }
    }

    if (transaction == 2 || transaction == 3) {
        if (load_ptr((const uint8_t *)node +
                     offsetof(struct net80211_vap, challenge)) != NULL) {
            algorithm = IEEE80211_AUTH_ALG_SHARED;
            if (status == 0) {
                /* room for the WEP IV ahead of the header, and the
                   Challenge Text element after the fixed body */
                headroom = sizeof(struct net80211_frame) + 4;
                body_size = sizeof(struct net80211_auth_body) + 2 + IEEE80211_CHALLENGE_LEN;
                encrypt_challenge = 1;
            }
        } else if (transaction == 3) {
            algorithm = IEEE80211_AUTH_ALG_SHARED;
        }
    } else if (transaction > 3 ||
               (transaction == 1 &&
                g_ic.sta_security.dot11_authmode == NET80211_DOT11_AUTH_SHARED)) {
        algorithm = IEEE80211_AUTH_ALG_SHARED;
    }

allocate:
    if (mesh_auth_ie_enabled())
        body_size += 71;   /* the mesh vendor IE */

    eb = ieee80211_getmgtframe(&body, headroom, body_size);
    if (eb == NULL) {
        wifi_log(1, 64, 2, "m f auth\n");
        return NULL;
    }

    store16((uint8_t *)eb + offsetof(struct net80211_ebuf, hdr_len),
            sizeof(struct net80211_frame));
    p = body;
    store16(ctx_bytes + offsetof(struct net80211_node, auth_algorithm),
            algorithm);
    store16(p + offsetof(struct net80211_auth_body, algorithm), algorithm);
    store16(p + offsetof(struct net80211_auth_body, sequence), transaction);

    wire_status = status;
    /* an H2E (or SAE-PK) commit carries the matching status code */
    if (algorithm == IEEE80211_AUTH_ALG_SAE && g_ic.sae_h2e != 0 && transaction == 1)
        wire_status = (uint16_t)(IEEE80211_STATUS_SAE_HASH_TO_ELEMENT + (g_ic.sae_pk != 0));
    store16(p + offsetof(struct net80211_auth_body, status), wire_status);

    if (encrypt_challenge) {
        const uint8_t *challenge = load_ptr(
            (const uint8_t *)node +
            offsetof(struct net80211_vap, challenge));
        uint8_t *data;
        uint8_t *key;
        uint8_t *desc;

        /* Challenge Text element: ID 16, length 128 (little-endian 0x8010) */
        store16(p + sizeof(struct net80211_auth_body),
                (uint16_t)(IEEE80211_ELEMID_CHALLENGE | (IEEE80211_CHALLENGE_LEN << 8)));
        memcpy(p + sizeof(struct net80211_auth_body) + 2, challenge, IEEE80211_CHALLENGE_LEN);

        data = load_ptr((const uint8_t *)eb +
                        offsetof(struct net80211_ebuf, desc));
        store16((uint8_t *)eb + offsetof(struct net80211_ebuf, len),
                sizeof(struct net80211_auth_body) + 2 + IEEE80211_CHALLENGE_LEN);
        store32(data + offsetof(struct net80211_lldesc, buf),
                load32(data + offsetof(struct net80211_lldesc, buf)) +
                    sizeof(struct net80211_frame) + 4);
        key = ieee80211_crypto_encap(ctx, eb);
        data = load_ptr((const uint8_t *)eb +
                        offsetof(struct net80211_ebuf, desc));
        store32(data + offsetof(struct net80211_lldesc, buf),
                load32(data + offsetof(struct net80211_lldesc, buf)) -
                    sizeof(struct net80211_frame));

        desc = load_ptr((const uint8_t *)eb +
                        offsetof(struct net80211_ebuf, txdesc));
        if (key != NULL) {
            uint32_t flags = load32(
                desc + offsetof(struct net80211_txdesc, flags));
            uint8_t *ap_vif = load_ptr(
                (const uint8_t *)&g_ic +
                offsetof(struct ieee80211com, ap_vif));
            uint8_t key_flags;
            uint32_t key_index;

            store32(desc + offsetof(struct net80211_txdesc, flags),
                    flags | NET80211_TXDESC_ENCRYPT);
            key_flags = key[0];
            if (ap_vif == (uint8_t *)node)
                key_flags |= 64u;   /* SoftAP key */
            desc[offsetof(struct net80211_txdesc, control)] = key_flags;

            key_index = load32(load_ptr(key + offsetof(struct net80211_key, cipher)) +
                               offsetof(struct net80211_cipher, id)) & 15u;
            store32(desc + offsetof(struct net80211_txdesc, control),
                    (load32(desc +
                            offsetof(struct net80211_txdesc, control)) &
                     ~PP_TXDESC_CIPHER_MASK) |
                    PP_TXDESC_CIPHER(key_index));
        } else {
            store32(desc + offsetof(struct net80211_txdesc, control),
                    load32(desc +
                           offsetof(struct net80211_txdesc, control)) &
                        ~PP_TXDESC_CIPHER_MASK);
        }
    } else {
        store16((uint8_t *)eb + offsetof(struct net80211_ebuf, len),
                sizeof(struct net80211_auth_body));
    }

    if (payload != NULL) {
        int len = payload_len;
        memcpy(body + sizeof(struct net80211_auth_body), payload, (size_t)len);
        store16((uint8_t *)eb + offsetof(struct net80211_ebuf, len),
                (uint16_t)(load16((const uint8_t *)eb +
                                  offsetof(struct net80211_ebuf, len)) +
                           (uint32_t)len));
    }

    if (append_cached) {
        const uint8_t *cached = load_ptr((const uint8_t *)&g_ic + IC_STA_AUTH_APPIE);
        uint16_t len = load16(cached);

        memcpy(body + sizeof(struct net80211_auth_body), cached + 2, len);
        cached = load_ptr((const uint8_t *)&g_ic + IC_STA_AUTH_APPIE);
        store16((uint8_t *)eb + offsetof(struct net80211_ebuf, len),
                (uint16_t)(load16((const uint8_t *)eb +
                                  offsetof(struct net80211_ebuf, len)) +
                           load16(cached)));
    }

    if (mesh_auth_ie_enabled()) {
        _Alignas(uint32_t) uint8_t mac[6] = {0};
        mesh_auth_ie_fn append_mesh_ie;

        body += load16((const uint8_t *)eb +
                       offsetof(struct net80211_ebuf, len));
        wifi_get_macaddr(0, mac);

        /* The symbol address is the base of the quick-function table. */
        append_mesh_ie = (mesh_auth_ie_fn)(uintptr_t)
            load32((const uint8_t *)((uintptr_t)&esp_mesh_quick_funcs + 60u));
        append_mesh_ie(body, mac);
        store16((uint8_t *)eb + offsetof(struct net80211_ebuf, len),
                (uint16_t)(load16((const uint8_t *)eb +
                                  offsetof(struct net80211_ebuf, len)) +
                           71u));
    }

    return eb;
}
