/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Shared declarations for the libespnow.a reconstructions (espnow.o, the
 * public esp_now_* API, and manatick.o, the mt_* peer table behind it).
 *
 * Public types, limits and error codes are copied from ESP-IDF v6.1.1
 * components/esp_wifi/include/esp_now.h and esp_wifi_types_generic.h. The
 * internal layouts (struct mt_peer, struct mt_key, struct mt_state) are
 * recovered from the retail manatick.o loads and stores
 * (tools/structmap.py over the pinned libespnow.a); each named field
 * notes its evidence, unknown ranges stay reserved_<offset>, and every
 * offset is pinned by _Static_assert.
 */
#ifndef ESPNOW_ESPNOW_H
#define ESPNOW_ESPNOW_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "../net80211/nvs.h"
#include "../core/wifi_menuconfig.h"
#include "../net80211/osi_funcs.h"

/* esp_err.h / esp_wifi.h */
#define ESP_OK                      0
#define ESP_ERR_NO_MEM              0x101
#define ESP_ERR_INVALID_ARG         0x102
#define ESP_ERR_WIFI_BASE           0x3000
#define ESP_ERR_WIFI_NOT_INIT       (ESP_ERR_WIFI_BASE + 1)

/* esp_now.h */
#define ESP_ERR_ESPNOW_BASE         (ESP_ERR_WIFI_BASE + 100)
#define ESP_ERR_ESPNOW_NOT_INIT     (ESP_ERR_ESPNOW_BASE + 1)
#define ESP_ERR_ESPNOW_ARG          (ESP_ERR_ESPNOW_BASE + 2)
#define ESP_ERR_ESPNOW_NO_MEM       (ESP_ERR_ESPNOW_BASE + 3)
#define ESP_ERR_ESPNOW_FULL         (ESP_ERR_ESPNOW_BASE + 4)
#define ESP_ERR_ESPNOW_NOT_FOUND    (ESP_ERR_ESPNOW_BASE + 5)
#define ESP_ERR_ESPNOW_INTERNAL     (ESP_ERR_ESPNOW_BASE + 6)
#define ESP_ERR_ESPNOW_EXIST        (ESP_ERR_ESPNOW_BASE + 7)
#define ESP_ERR_ESPNOW_IF           (ESP_ERR_ESPNOW_BASE + 8)
#define ESP_ERR_ESPNOW_CHAN         (ESP_ERR_ESPNOW_BASE + 9)

#define ESP_NOW_ETH_ALEN            6
#define ESP_NOW_KEY_LEN             16
#define ESP_NOW_MAX_TOTAL_PEER_NUM  20
#define ESP_NOW_MAX_DATA_LEN_V2     1470

/* wifi_interface_t */
enum {
    WIFI_IF_STA = 0,
    WIFI_IF_AP = 1,
};

/* esp_now_peer_info_t */
struct esp_now_peer_info {
    uint8_t peer_addr[ESP_NOW_ETH_ALEN];
    uint8_t lmk[ESP_NOW_KEY_LEN];
    uint8_t channel;
    uint32_t ifidx;                  /* wifi_interface_t */
    bool encrypt;
    void *priv;
};

_Static_assert(offsetof(struct esp_now_peer_info, peer_addr) == 0, "peer_addr");
_Static_assert(offsetof(struct esp_now_peer_info, lmk) == 6, "lmk");
_Static_assert(offsetof(struct esp_now_peer_info, channel) == 22, "channel");
_Static_assert(offsetof(struct esp_now_peer_info, ifidx) == 24, "ifidx");
_Static_assert(offsetof(struct esp_now_peer_info, encrypt) == 28, "encrypt");
_Static_assert(offsetof(struct esp_now_peer_info, priv) == 32, "priv");
_Static_assert(sizeof(struct esp_now_peer_info) == 36, "esp_now_peer_info_t");

/* esp_now_peer_num_t */
struct esp_now_peer_num {
    int total_num;
    int encrypt_num;
};

_Static_assert(offsetof(struct esp_now_peer_num, encrypt_num) == 4, "encrypt_num");
_Static_assert(sizeof(struct esp_now_peer_num) == 8, "esp_now_peer_num_t");

/* esp_now_rate_config_t (wifi_tx_rate_config_t) */
struct esp_now_rate_config {
    uint32_t phymode;                /* wifi_phy_mode_t */
    uint32_t rate;                   /* wifi_phy_rate_t */
    bool ersu;
    bool dcm;
};

_Static_assert(offsetof(struct esp_now_rate_config, phymode) == 0, "phymode");
_Static_assert(offsetof(struct esp_now_rate_config, rate) == 4, "rate");
_Static_assert(offsetof(struct esp_now_rate_config, ersu) == 8, "ersu");
_Static_assert(offsetof(struct esp_now_rate_config, dcm) == 9, "dcm");
_Static_assert(sizeof(struct esp_now_rate_config) == 12, "esp_now_rate_config_t");

/*
 * Hardware key slot of an encrypted peer, 192 bytes from _wifi_malloc in
 * mt_add_peer()/mt_mod_peer(), filled by mt_set_lmk() and passed to
 * ic_set_key().
 */
struct mt_key {
    uint16_t key_index;              /* +0: mt_get_key_idx() result (mt_set_lmk) */
    uint8_t reserved_002[160 - 2];   /* cleared with the header by mt_set_lmk */
    const void *cipher;              /* +160: &ccmp (mt_set_lmk) */
    uint8_t reserved_164[4];
    uint8_t lmk[ESP_NOW_KEY_LEN];    /* +168: LMK, encrypted in place with the PMK */
    union {
        uint16_t len_flags;          /* +184: stored as one halfword, 0x0310 */
        struct {
            uint8_t key_len;         /* +184: 16; ic_set_key() argument 7 */
            uint8_t key_id;          /* +185: 3; ic_set_key() key_index argument */
        };
    };
    uint8_t hw_key_index;            /* +186: ic_set_key()/ic_del_key() key index */
    uint8_t reserved_187[192 - 187];
};

_Static_assert(offsetof(struct mt_key, key_index) == 0, "key_index");
_Static_assert(offsetof(struct mt_key, cipher) == 160, "cipher");
_Static_assert(offsetof(struct mt_key, lmk) == 168, "lmk");
_Static_assert(offsetof(struct mt_key, len_flags) == 184, "len_flags");
_Static_assert(offsetof(struct mt_key, key_len) == 184, "key_len");
_Static_assert(offsetof(struct mt_key, key_id) == 185, "key_id");
_Static_assert(offsetof(struct mt_key, hw_key_index) == 186, "hw_key_index");
_Static_assert(sizeof(struct mt_key) == 192, "mt_set_lmk key slot");

/* One entry of the doubly linked peer list (28 bytes, mt_add_peer). */
struct mt_peer {
    struct mt_peer *next;            /* +0: list walk in mt_send/mt_get_peer */
    struct mt_peer *prev;            /* +4: unlinked by mt_del_peer */
    uint8_t channel;                 /* +8: esp_now_peer_info.channel */
    uint8_t ifidx;                   /* +9: esp_now_peer_info.ifidx */
    uint8_t peer_addr[ESP_NOW_ETH_ALEN]; /* +10: compared by every lookup */
    void *priv;                      /* +16: esp_now_peer_info.priv (mt_copy_peer) */
    struct mt_key *key;              /* +20: NULL for unencrypted peers */
    struct esp_now_rate_config *rate_config; /* +24: mt_set_peer_rate_config, freed by mt_del_peer */
};

_Static_assert(offsetof(struct mt_peer, next) == 0, "next");
_Static_assert(offsetof(struct mt_peer, prev) == 4, "prev");
_Static_assert(offsetof(struct mt_peer, channel) == 8, "channel");
_Static_assert(offsetof(struct mt_peer, ifidx) == 9, "ifidx");
_Static_assert(offsetof(struct mt_peer, peer_addr) == 10, "peer_addr");
_Static_assert(offsetof(struct mt_peer, priv) == 16, "priv");
_Static_assert(offsetof(struct mt_peer, key) == 20, "key");
_Static_assert(offsetof(struct mt_peer, rate_config) == 24, "rate_config");
_Static_assert(sizeof(struct mt_peer) == 28, "mt_add_peer allocation");

/*
 * esp_now_send_info_t (wifi_tx_info_t, esp_wifi_types_generic.h): what
 * mt_send_cb() hands the send callback, filled by
 * ieee80211_get_tx_info_from_eb().
 */
struct esp_now_send_info {
    uint8_t *des_addr;
    uint8_t *src_addr;
    uint32_t ifidx;                  /* wifi_interface_t */
    uint8_t *data;
    uint8_t data_len;
    uint32_t rate;                   /* wifi_phy_rate_t */
    uint32_t tx_status;              /* wifi_tx_status_t, the callback's status */
};

_Static_assert(offsetof(struct esp_now_send_info, des_addr) == 0, "des_addr");
_Static_assert(offsetof(struct esp_now_send_info, src_addr) == 4, "src_addr");
_Static_assert(offsetof(struct esp_now_send_info, ifidx) == 8, "ifidx");
_Static_assert(offsetof(struct esp_now_send_info, data) == 12, "data");
_Static_assert(offsetof(struct esp_now_send_info, data_len) == 16, "data_len");
_Static_assert(offsetof(struct esp_now_send_info, rate) == 20, "rate");
_Static_assert(offsetof(struct esp_now_send_info, tx_status) == 24, "tx_status");
_Static_assert(sizeof(struct esp_now_send_info) == 28, "esp_now_send_info_t");

typedef void (*mt_recv_cb_t)(const void *recv_info, const uint8_t *data, int data_len);
typedef void (*mt_send_cb_t)(const void *tx_info, uint32_t status);

/* manatick.o .bss.g_mt (60 bytes). */
struct mt_state {
    uint8_t pmk[ESP_NOW_KEY_LEN];    /* +0: mt_set_pmk(); mt_init() default i*i */
    uint8_t reserved_10[28 - 16];
    struct mt_peer *head;            /* +28 */
    struct mt_peer *tail;            /* +32 */
    int32_t peer_num;                /* +36: esp_now_peer_num.total_num */
    int32_t encrypt_num;             /* +40: esp_now_peer_num.encrypt_num */
    struct mt_peer *fetch_cursor;    /* +44: mt_fetch_peer() */
    mt_recv_cb_t recv_cb;            /* +48: mt_{,un}register_recv_cb() */
    mt_send_cb_t send_cb;            /* +52: mt_{,un}register_send_cb() */
    uint16_t wake_window;            /* +56: mt_set_wake_window() */
    uint8_t reserved_3a[60 - 58];
};

_Static_assert(offsetof(struct mt_state, pmk) == 0, "pmk");
_Static_assert(offsetof(struct mt_state, head) == 28, "head");
_Static_assert(offsetof(struct mt_state, tail) == 32, "tail");
_Static_assert(offsetof(struct mt_state, peer_num) == 36, "peer_num");
_Static_assert(offsetof(struct mt_state, encrypt_num) == 40, "encrypt_num");
_Static_assert(offsetof(struct mt_state, fetch_cursor) == 44, "fetch_cursor");
_Static_assert(offsetof(struct mt_state, recv_cb) == 48, "recv_cb");
_Static_assert(offsetof(struct mt_state, send_cb) == 52, "send_cb");
_Static_assert(offsetof(struct mt_state, wake_window) == 56, "wake_window");
_Static_assert(sizeof(struct mt_state) == 60, "retail .bss.g_mt size");

extern struct mt_state g_mt;
extern void *g_espnow_lock;
extern uint8_t g_espnow_user_oui[3];
extern uint32_t g_mt_version;

/* esp_now_switch_channel_t */
struct esp_now_switch_channel {
    uint32_t type;                   /* wifi_action_tx_t */
    uint8_t channel;
    uint32_t sec_channel;            /* wifi_second_chan_t */
    uint32_t wait_time_ms;
    uint8_t op_id;                   /* written back from the request */
    uint8_t dest_mac[ESP_NOW_ETH_ALEN];
    uint16_t data_len;
    uint8_t data[];
};

_Static_assert(offsetof(struct esp_now_switch_channel, channel) == 4, "channel");
_Static_assert(offsetof(struct esp_now_switch_channel, sec_channel) == 8, "sec_channel");
_Static_assert(offsetof(struct esp_now_switch_channel, wait_time_ms) == 12, "wait_time_ms");
_Static_assert(offsetof(struct esp_now_switch_channel, op_id) == 16, "op_id");
_Static_assert(offsetof(struct esp_now_switch_channel, dest_mac) == 17, "dest_mac");
_Static_assert(offsetof(struct esp_now_switch_channel, data_len) == 24, "data_len");
_Static_assert(offsetof(struct esp_now_switch_channel, data) == 26, "data");

/* esp_now_remain_on_channel_t */
struct esp_now_remain_on_channel {
    uint32_t type;                   /* wifi_roc_t */
    uint8_t channel;
    uint32_t sec_channel;            /* wifi_second_chan_t */
    uint32_t wait_time_ms;
    uint8_t op_id;                   /* written back from the request */
};

_Static_assert(offsetof(struct esp_now_remain_on_channel, op_id) == 16, "op_id");

/* esp_wifi_types_generic.h wifi_action_tx_req_t */
struct wifi_action_tx_req {
    uint32_t ifx;                    /* wifi_interface_t */
    uint8_t dest_mac[6];
    uint32_t type;                   /* wifi_action_tx_t */
    uint8_t channel;
    uint32_t sec_channel;            /* wifi_second_chan_t */
    uint32_t wait_time_ms;
    bool no_ack;
    void *rx_cb;                     /* wifi_action_rx_cb_t */
    uint8_t op_id;
    uint8_t bssid[6];
    uint32_t data_len;
    uint8_t data[];
};

_Static_assert(offsetof(struct wifi_action_tx_req, dest_mac) == 4, "dest_mac");
_Static_assert(offsetof(struct wifi_action_tx_req, type) == 12, "type");
_Static_assert(offsetof(struct wifi_action_tx_req, channel) == 16, "channel");
_Static_assert(offsetof(struct wifi_action_tx_req, sec_channel) == 20, "sec_channel");
_Static_assert(offsetof(struct wifi_action_tx_req, wait_time_ms) == 24, "wait_time_ms");
_Static_assert(offsetof(struct wifi_action_tx_req, no_ack) == 28, "no_ack");
_Static_assert(offsetof(struct wifi_action_tx_req, rx_cb) == 32, "rx_cb");
_Static_assert(offsetof(struct wifi_action_tx_req, op_id) == 36, "op_id");
_Static_assert(offsetof(struct wifi_action_tx_req, data_len) == 44, "data_len");
_Static_assert(sizeof(struct wifi_action_tx_req) == 48, "wifi_action_tx_req_t");

/* esp_wifi_types_generic.h wifi_roc_req_t */
struct wifi_roc_req {
    uint32_t ifx;                    /* wifi_interface_t */
    uint32_t type;                   /* wifi_roc_t */
    uint8_t channel;
    uint32_t sec_channel;            /* wifi_second_chan_t */
    uint32_t wait_time_ms;
    void *rx_cb;                     /* wifi_action_rx_cb_t */
    uint8_t op_id;
    void *done_cb;                   /* wifi_action_roc_done_cb_t */
    bool allow_broadcast;
};

_Static_assert(offsetof(struct wifi_roc_req, channel) == 8, "channel");
_Static_assert(offsetof(struct wifi_roc_req, rx_cb) == 20, "rx_cb");
_Static_assert(offsetof(struct wifi_roc_req, op_id) == 24, "op_id");
_Static_assert(offsetof(struct wifi_roc_req, done_cb) == 28, "done_cb");
_Static_assert(sizeof(struct wifi_roc_req) == 36, "wifi_roc_req_t");

/*
 * The 24-byte command that ieee80211_ioctl() queues to the Wi-Fi task, as
 * built by esp_now_remain_on_channel() and esp_now_switch_channel_tx() (the
 * same layout as the local request structs in esp_wifi_get_channel.c and
 * friends). Only the fields these two callers write are named.
 */
struct wifi_ioctl_cmd {
    uint8_t cmd;                     /* +0: 85 action TX, 86 remain on channel */
    uint8_t reserved_01[3];
    void (*process)(void *req);      /* +4: handler run by the Wi-Fi task */
    uint16_t reserved_08;            /* +8: ESP-NOW writes 1 */
    uint8_t reserved_0a;             /* +10: ESP-NOW writes 0 */
    uint8_t reserved_0b;
    uint32_t reserved_0c;            /* +12: ESP-NOW writes 0 */
    uint8_t reserved_10[4];
    void *req;                       /* +20: wifi_action_tx_req / wifi_roc_req */
};

_Static_assert(offsetof(struct wifi_ioctl_cmd, process) == 4, "process");
_Static_assert(offsetof(struct wifi_ioctl_cmd, reserved_08) == 8, "reserved_08");
_Static_assert(offsetof(struct wifi_ioctl_cmd, reserved_0c) == 12, "reserved_0c");
_Static_assert(offsetof(struct wifi_ioctl_cmd, req) == 20, "req");
_Static_assert(sizeof(struct wifi_ioctl_cmd) == 24, "ieee80211_ioctl command");

#define WIFI_IOCTL_ACTION_TX        85
#define WIFI_IOCTL_REMAIN_ON_CHAN   86

extern int ieee80211_ioctl(struct wifi_ioctl_cmd *cmd);
extern void wifi_action_tx_process(void *req);
extern void wifi_roc_process(void *req);
extern int wifi_init_completed(void);

/* esp_private/wifi.h wifi_ipc_config_t, for esp_wifi_ipc_internal(). */
struct wifi_ipc_config {
    int (*fn)(void *arg);
    void *arg;
    uint32_t arg_size;
};

extern int esp_wifi_ipc_internal(struct wifi_ipc_config *cfg, bool sync);

/*
 * g_wifi_menuconfig (core/wifi_menuconfig.h): ESP-NOW reads
 * espnow_max_encrypt_num (+0x50, the limit mt_add_peer()/mt_mod_peer()
 * compare with g_mt.encrypt_num) and privacy_enhancements (+0x61,
 * esp_now_init()).
 */

/* net80211 */
extern void ieee80211_espnow_set_init_flag(bool initialized);
extern bool ieee80211_espnow_get_init_flag(void);

/* manatick.o */
extern int mt_init(void);
extern int mt_deinit(void);
extern int mt_add_peer(const struct esp_now_peer_info *peer);
extern int mt_del_peer(const uint8_t *peer_addr);
extern int mt_mod_peer(const struct esp_now_peer_info *peer);
extern int mt_get_peer(const uint8_t *peer_addr, struct esp_now_peer_info *peer);
extern int mt_fetch_peer(uint32_t from_head, struct esp_now_peer_info *peer);
extern uint32_t mt_is_peer_exist(const uint8_t *peer_addr);
extern int mt_get_peer_num(struct esp_now_peer_num *num);
extern int mt_set_pmk(const uint8_t *pmk);
extern int mt_set_wake_window(uint32_t window);
extern int mt_get_version(uint32_t *version);
extern int mt_set_user_oui(const uint8_t *oui);
extern int mt_get_user_oui(uint8_t *oui);
extern int mt_register_recv_cb(mt_recv_cb_t cb);
extern int mt_register_send_cb(mt_send_cb_t cb);
extern void mt_unregister_recv_cb(void);
extern void mt_unregister_send_cb(void);
extern int mt_send(const uint8_t *peer_addr, const uint8_t *data, uint32_t len);
extern int mt_set_peer_rate_config(const struct esp_now_peer_info *peer,
                                   const struct esp_now_rate_config *config);
extern struct mt_peer *mt_get_peer_info(const uint8_t *peer_addr);

/*
 * ESP_LOGx as the blob expands it: through the OS adapter's _log_write with
 * the "<L> (%d) %s: " prefix, the timestamp and the "ESPNOW" tag.
 */
#define ESPNOW_TAG "ESPNOW"
#define ESPNOW_LOG(level, letter, format, ...)                                  \
    do {                                                                        \
        struct wifi_osi_funcs *espnow_osi_ = g_osi_funcs_p;                     \
        if (espnow_osi_ != NULL && espnow_osi_->_log_write != NULL)             \
            espnow_osi_->_log_write((level), ESPNOW_TAG,                        \
                                    letter " (%d) %s: " format "\n",            \
                                    espnow_osi_->_log_timestamp(), ESPNOW_TAG,  \
                                    ##__VA_ARGS__);                             \
    } while (0)
#define ESPNOW_LOGE(format, ...) ESPNOW_LOG(1, "E", format, ##__VA_ARGS__)
#define ESPNOW_LOGW(format, ...) ESPNOW_LOG(2, "W", format, ##__VA_ARGS__)
#define ESPNOW_LOGI(format, ...) ESPNOW_LOG(3, "I", format, ##__VA_ARGS__)

/*
 * manatick.c's peer-list invariant check: logs "E (%d) ESPNOW: manatick.c
 * <line>" before the assert spins.
 */
#define MT_LOG_INVARIANT(line) ESPNOW_LOGE("%s %d", "manatick.c", (line))

/*
 * Every esp_now_* entry point creates the API mutex on first use and fails
 * with ESP_ERR_ESPNOW_NO_MEM if that is impossible.
 */
static inline bool espnow_lock_create(void)
{
    if (g_espnow_lock == NULL) {
        g_espnow_lock = g_osi_funcs_p->_recursive_mutex_create();
        if (g_espnow_lock == NULL) {
            ESPNOW_LOGE("esp now create mutex fail!");
            return false;
        }
    }
    return true;
}

static inline void espnow_lock(void)
{
    g_osi_funcs_p->_mutex_lock(g_espnow_lock);
}

static inline void espnow_unlock(void)
{
    g_osi_funcs_p->_mutex_unlock(g_espnow_lock);
}

#endif
