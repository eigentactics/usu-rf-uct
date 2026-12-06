/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/cnx.h"

/* Keep the unsized byte views used by the retail-like -Os schedule. */
extern uint8_t cnx_connect_op_ic_bytes[] __asm__("g_ic");
extern uint8_t cnx_connect_op_cnx_bytes[] __asm__("g_cnxMgr");
#undef NET80211_IC_BYTES
#define NET80211_IC_BYTES cnx_connect_op_ic_bytes
#undef NET80211_CNX_BYTES
#define NET80211_CNX_BYTES cnx_connect_op_cnx_bytes

extern void chm_release_lock(void);
extern const char *ieee80211_cipher_name(uint8_t);
extern void wifi_log(int, int, int, const char *, ...);
extern void ic_del_key(uint8_t);
extern void ic_del_ptk_and_gtk_alg(uint32_t);
extern void clear_ic_key(uint8_t);
extern void ppInstallKey(uint32_t, void *, uint32_t, uint32_t, void *,
                         uint32_t, void *, uint32_t, uint32_t);
extern int scan_get_type(void);
extern void ieee80211_mlme_connect_bss(void *, uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*key_reset_fn)(uint8_t *);

void cnx_connect_op(uint8_t *bss, int status)
{
    uint32_t key_seq[2] = {0, 0};

    chm_release_lock();

    uint8_t authmode = NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.authmode)];
    const char *cipher = ieee80211_cipher_name(
        NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.pairwise_cipher)]);
    wifi_log(1, 4, 4, "connect_op: status=%d, auth=%d, cipher=%s ",
             status, (int)authmode, cipher);

    if (status != 0)
        return;

    ic_del_key(0);
    ic_del_key(1);
    ic_del_key(4);
    ic_del_key(5);
    ic_del_ptk_and_gtk_alg(0);
    clear_ic_key(bss[offsetof(struct net80211_node, key_index)]);
    clear_ic_key(0);
    clear_ic_key(1);
    clear_ic_key(5);

    authmode = NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.authmode)];
    if (authmode == NET80211_AUTH_NONE) {
        uint8_t cipher_id =
            NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.pairwise_cipher)];

        if (cipher_id == NET80211_CIPHER_WEP40 ||
            cipher_id == NET80211_CIPHER_WEP104) {
            uint32_t algorithm = cipher_id == NET80211_CIPHER_WEP40 ? 1u : 5u;
            uint32_t key_len = cipher_id == NET80211_CIPHER_WEP40 ? 5u : 13u;

            ppInstallKey(
                algorithm, bss + offsetof(struct net80211_node, macaddr),
                0, 1, key_seq, 8,
                NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_wep_key), key_len,
                4);
            ppInstallKey(
                algorithm, bss + offsetof(struct net80211_node, macaddr),
                1, 1, key_seq, 8,
                NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_wep_key), key_len,
                5);
            bss[offsetof(struct net80211_node, gtk_index)] = 4;
        }
    } else {
        wifi_log(1, 4, 4, "auth mode is not none");

        uintptr_t ops_addr =
            *(const alias_u32 *)(NET80211_IC_BYTES +
                                 NET80211_IC_OFFSET(wapi_cb));
        if (ops_addr != 0) {
            const uint8_t *ops = (const uint8_t *)ops_addr;
            uintptr_t reset_addr = *(const alias_u32 *)(ops + 16);
            if (reset_addr != 0)
                ((key_reset_fn)reset_addr)(
                    bss + offsetof(struct net80211_node, macaddr));
        }

        bss[offsetof(struct net80211_node, gtk_index)] = UINT8_MAX;
        bss[offsetof(struct net80211_node, rx_key_index)] = UINT8_MAX;
        *(alias_u16 *)(bss +
                       offsetof(struct net80211_node, rx_key_index) + 1) =
            UINT16_MAX;
        bss[offsetof(struct net80211_node, rx_key_index) + 3] = UINT8_MAX;
    }

    (void)scan_get_type();

    const uint8_t *entry =
        (const uint8_t *)(uintptr_t)*(const alias_u32 *)(
            NET80211_CNX_BYTES + NET80211_CNX_OFFSET(connect_entry));
    uint32_t has_entry =
        entry != 0 && (*(const alias_u32 *)(entry + 4) != 0 ||
                       *(const alias_u16 *)(entry + 8) != 0);
    uint32_t connect_flag = !has_entry ||
        NET80211_CNX_BYTES[NET80211_CNX_OFFSET(reserved_0ff0)] == 0;

    ieee80211_mlme_connect_bss(bss, has_entry, connect_flag);
}
