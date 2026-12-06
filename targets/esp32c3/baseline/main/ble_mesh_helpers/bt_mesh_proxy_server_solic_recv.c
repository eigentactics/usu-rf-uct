/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Linkage requirements: bind solic_recv_LC5 through solic_recv_LC23
 * to the corresponding original .LC5 through .LC23 strings. Their
 * contents are not present in the supplied disassembly. If the strings
 * or referenced helpers and state are object-local, expose aliases when
 * relinking the member. The state symbols must refer to the existing
 * storage, not replacement copies.
 *
 * The receive entry point is modeled as void: the disassembly does not
 * establish a return value on any exit.
 */

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct mesh_config_layout {
    uint8_t reserved0[4];
    uint32_t features;
    uint8_t reserved8[8];
    uint16_t rpl_count;
    uint8_t reserved18[21];
    uint8_t rx_size;
};

struct solic_rpl_entry {
    uint16_t src;
    uint16_t reserved;
    uint32_t seq;
};

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "buffer layout");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "buffer layout");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "buffer layout");
_Static_assert(sizeof(struct net_buf_simple) == 12, "buffer layout");
_Static_assert(offsetof(struct mesh_config_layout, features) == 4, "config layout");
_Static_assert(offsetof(struct mesh_config_layout, rpl_count) == 16, "config layout");
_Static_assert(offsetof(struct mesh_config_layout, rx_size) == 39, "config layout");
_Static_assert(offsetof(struct solic_rpl_entry, seq) == 4, "RPL layout");
_Static_assert(sizeof(struct solic_rpl_entry) == 8, "RPL layout");

extern struct solic_rpl_entry *solic_rx_rpl;
extern uint16_t solic_adv_net_idx;
extern void *solic_timer;

#undef DECLARE_LOG_STRING

extern void bt_mesh_lib_log_debug(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);
extern const char *bt_hex(const void *, size_t);

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *);
extern const struct mesh_config_layout *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_free(void *);

extern uint32_t bt_mesh_ext_rx_netkey_size(void);
extern void *bt_mesh_ext_rx_netkey_get(uint32_t);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *);
extern uint8_t bt_mesh_ext_sub_get_kr_phase(void *);
extern uint8_t bt_mesh_ext_sub_get_keys_nid(void *, unsigned int);
extern const void *bt_mesh_ext_sub_get_keys_enc(void *, unsigned int);
extern const void *bt_mesh_ext_sub_get_keys_privacy(void *, unsigned int);
extern int solic_net_decrypt(void *, const void *, const void *,
                            const uint8_t *, uint16_t, void *,
                            struct net_buf_simple *);

extern void bt_mesh_ext_net_rx_set_recv_rssi(void *, int8_t);
extern void bt_mesh_ext_net_rx_set_net_if(void *, unsigned int);
extern void bt_mesh_ext_net_rx_set_new_key(void *, unsigned int);
extern void bt_mesh_ext_net_rx_set_recv_cred(void *, unsigned int);
extern void bt_mesh_ext_net_rx_set_net_idx(void *, uint16_t);
extern void bt_mesh_ext_net_rx_set_sub(void *, void *);
extern void bt_mesh_ext_net_rx_set_app_idx(void *, uint16_t);
extern void bt_mesh_ext_net_rx_set_recv_ttl(void *, uint8_t);
extern uint8_t bt_mesh_ext_net_rx_get_recv_ttl(void *);
extern void bt_mesh_ext_net_rx_set_ctl(void *, unsigned int);
extern unsigned int bt_mesh_ext_net_rx_get_ctl(void *);
extern void bt_mesh_ext_net_rx_set_seq(void *, uint32_t);
extern void bt_mesh_ext_net_rx_set_recv_dst(void *, uint16_t);
extern uint16_t bt_mesh_ext_net_rx_get_addr(void *);
extern uint16_t bt_mesh_ext_net_rx_get_recv_dst(void *);
extern uint32_t bt_mesh_ext_net_rx_get_seq(void *);
extern uint16_t bt_mesh_ext_net_rx_get_net_idx(void *);

extern uint32_t bt_mesh_ext_get_be24(const uint8_t *);
extern uint16_t bt_mesh_ext_get_be16(const uint8_t *);
extern unsigned int bt_mesh_ext_gatt_proxy_get(void);
extern unsigned int bt_mesh_private_gatt_proxy_state_get(void);
extern unsigned int bt_mesh_on_demand_private_gatt_proxy_get(void);
extern void bt_mesh_timer_submit(void *, uint32_t);
extern void bt_mesh_ext_adv_update(void);

static int try_solic_key(void *sub, unsigned int key,
                         const uint8_t *data, uint16_t len, void *rx,
                         struct net_buf_simple *plain)
{
    const unsigned int nid = data[0] & 0x7fu;
    if (nid != bt_mesh_ext_sub_get_keys_nid(sub, key))
        return 0;

    const void *enc = bt_mesh_ext_sub_get_keys_enc(sub, key);
    const void *privacy = bt_mesh_ext_sub_get_keys_privacy(sub, key);
    return solic_net_decrypt(sub, enc, privacy, data, len, rx, plain) == 0;
}

void bt_mesh_proxy_server_solic_recv(struct net_buf_simple *buf,
                                   uint8_t adv_type, int8_t rssi)
{
    _Alignas(4) uint8_t storage[17];
    struct net_buf_simple plain = { storage, 0, sizeof(storage), storage };

    (void)adv_type;
    bt_mesh_lib_log_debug("ProxyServerSolicRecv, Rssi %d", (int)rssi);

    uint8_t type = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (type != 0) {
        bt_mesh_lib_log_warn("Invalid Proxy Identification type 0x%02x", (unsigned int)type);
        return;
    }

    void *rx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()->rx_size);
    if (rx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return;
    }

    bt_mesh_ext_net_rx_set_recv_rssi(rx, rssi);
    bt_mesh_lib_log_debug("ProxyServerSolicPDUDecode");
    uint16_t log_len = buf->len;
    bt_mesh_lib_log_debug("Len %u: %s", (unsigned int)log_len, bt_hex(buf->data, log_len));
    bt_mesh_ext_net_rx_set_net_if(rx, 0);

    const uint8_t *data = buf->data;
    uint16_t len = buf->len;
    uint32_t key_count = bt_mesh_ext_rx_netkey_size();
    bt_mesh_lib_log_debug("SolicNetFindAndDecrypt");

    void *sub;
    for (uint32_t i = 0; i != key_count; ++i) {
        sub = bt_mesh_ext_rx_netkey_get(i);
        if (sub == NULL || bt_mesh_ext_sub_get_net_idx(sub) == UINT16_MAX)
            continue;

        if (try_solic_key(sub, 0, data, len, rx, &plain)) {
            bt_mesh_lib_log_debug("UseOldKey");
            goto decrypted;
        }
        if (bt_mesh_ext_sub_get_kr_phase(sub) != 0 &&
            try_solic_key(sub, 1, data, len, rx, &plain)) {
            bt_mesh_lib_log_debug("UseNewKey");
            bt_mesh_ext_net_rx_set_new_key(rx, 1);
            goto decrypted;
        }
    }
    bt_mesh_lib_log_warn("Unable to find matching net for Solic PDU");
    goto out;

decrypted:
    bt_mesh_ext_net_rx_set_recv_cred(rx, 0);
    bt_mesh_ext_net_rx_set_net_idx(rx, bt_mesh_ext_sub_get_net_idx(sub));
    bt_mesh_ext_net_rx_set_sub(rx, sub);
    bt_mesh_ext_net_rx_set_app_idx(rx, UINT16_MAX);
    bt_mesh_ext_net_rx_set_recv_ttl(rx, plain.data[1] & 0x7fu);

    uint8_t ttl = bt_mesh_ext_net_rx_get_recv_ttl(rx);
    if (ttl != 0) {
        bt_mesh_lib_log_warn("Invalid TTL %d in Solic PDU", (unsigned int)ttl);
        goto out;
    }

    bt_mesh_ext_net_rx_set_ctl(rx, plain.data[1] >> 7);
    if (bt_mesh_ext_net_rx_get_ctl(rx) == 0) {
        bt_mesh_lib_log_warn("Invalid CTL 0 in Solic PDU");
        goto out;
    }

    bt_mesh_ext_net_rx_set_seq(rx, bt_mesh_ext_get_be24(plain.data + 2));
    bt_mesh_ext_net_rx_set_recv_dst(rx, bt_mesh_ext_get_be16(plain.data + 7));
    bt_mesh_lib_log_debug("Decrypt Solic PDU successfully");

    uint16_t addr = bt_mesh_ext_net_rx_get_addr(rx);
    uint16_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
    bt_mesh_lib_log_info("Solic PDU, from SRC 0x%04x, DST 0x%04x", (unsigned int)addr, (unsigned int)dst);

    uint16_t src = bt_mesh_ext_net_rx_get_addr(rx);
    uint32_t seq = bt_mesh_ext_net_rx_get_seq(rx);
    bt_mesh_lib_log_debug("FindProxyServerSolicRPL, Ssrc 0x%04x Sseq 0x%08lx", (unsigned int)src, seq);

    for (uint32_t i = 0; i < bt_mesh_ext_config_get()->rpl_count; ++i) {
        struct solic_rpl_entry *entry = &solic_rx_rpl[i];
        if (entry->src != src)
            continue;
        if (entry->seq >= seq) {
            bt_mesh_lib_log_warn("Too small SSEQ 0x%08lx, SSRC 0x%04x", seq, (unsigned int)src);
            goto out;
        }
        bt_mesh_lib_log_debug("SolicRPLFound, Sseq 0x%08lx", entry->seq);
        solic_rx_rpl[i].seq = seq;
        goto accepted;
    }

    for (uint32_t i = 0; i < bt_mesh_ext_config_get()->rpl_count; ++i) {
        if (solic_rx_rpl[i].src != 0)
            continue;

        bt_mesh_lib_log_debug("SolicRPLAllocated");
        struct solic_rpl_entry *entry = &solic_rx_rpl[i];
        entry->src = src;
        entry->seq = seq;

        (void)bt_mesh_ext_config_get();
        if ((uintptr_t)solic_rx_rpl + i * sizeof(*entry) == 0)
            goto out;
        goto accepted;
    }

    bt_mesh_lib_log_error("Server Solic RPL is full!");
    goto out;

accepted:
    if (bt_mesh_ext_gatt_proxy_get() != 0)
        goto out;
    if ((bt_mesh_ext_config_get()->features & 4u) == 0)
        goto out;
    if (bt_mesh_private_gatt_proxy_state_get() != 0)
        goto out;
    if ((bt_mesh_ext_config_get()->features & 1u) == 0)
        goto out;
    if (bt_mesh_on_demand_private_gatt_proxy_get() == 0)
        goto out;

    bt_mesh_lib_log_info("Solicitation, adv with Private Net ID");
    solic_adv_net_idx = bt_mesh_ext_net_rx_get_net_idx(rx);
    void *timer = solic_timer;
    uint32_t seconds = bt_mesh_on_demand_private_gatt_proxy_get();
    bt_mesh_timer_submit(timer, seconds * UINT32_C(1000));
    bt_mesh_ext_adv_update();

out:
    bt_mesh_ext_free(rx);
}
