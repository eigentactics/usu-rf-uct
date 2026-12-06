/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include <inttypes.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/wifi_defs.h"
#include "net80211/osi_funcs.h"
#include "net80211/output.h"
#include "net80211/vap.h"
#include "pp/pp.h"

/* The OS adapter table as the pointer array this body was built with. */
extern void **do_osi __asm__("g_osi_funcs_p");
#define OSI_SLOT(f) (offsetof(struct wifi_osi_funcs, f) / sizeof(void *))
extern void *g_wifi_global_lock;
extern uint8_t g_hmac_cnt[];

extern void wifi_log(int, int, int, const char *, ...);
extern void *ieee80211_search_node(uint32_t, const uint8_t *, uint32_t *);
extern int is_wapi_alloc_tx_buf(void *);
extern int config_is_cache_tx_buf_enabled(void);
extern void *ieee80211_wapi_alloc_tx_buf(void *, uint32_t);
extern void *ieee80211_alloc_tx_buf(void *, uint32_t, void *);
extern int ieee80211_post_hmac_tx(void *);

static uint32_t load_u32(const void *base, unsigned offset)
{
    uint32_t value;
    memcpy(&value, (const uint8_t *)base + offset, sizeof value);
    return value;
}

static int32_t load_i32(const void *base, unsigned offset)
{
    int32_t value;
    memcpy(&value, (const uint8_t *)base + offset, sizeof value);
    return value;
}

static void *load_ptr(const void *base, unsigned offset)
{
    void *value;
    memcpy(&value, (const uint8_t *)base + offset, sizeof value);
    return value;
}

static void store_u32(void *base, unsigned offset, uint32_t value)
{
    memcpy((uint8_t *)base + offset, &value, sizeof value);
}

/* Forced inline as in retail (an inline lw/jalr per lock call); GCC 15 -Os kept it out of
 * line (evidence/tx-residual-02). */
static inline __attribute__((always_inline)) void call_wifi_lock_slot(unsigned slot)
{
    void (*fn)(void *);
    memcpy(&fn, &do_osi[slot], sizeof fn);
    fn(g_wifi_global_lock);
}

int ieee80211_output_do(uint32_t ifx, void *data, uint32_t len,
                        uint32_t tx_mode, void *netbuf)
{
    uint32_t status = 0;
    void *node;
    void *txbuf;
    void *desc;
    unsigned counter_offset;
    uint32_t mode_bit;

    if (data == NULL || len == 0) {
        wifi_log(1, 64, 2, "buffer null\n");
        return ESP_ERR_INVALID_ARG;
    }
    if (len > 1564) {
        wifi_log(1, 64, 2, "ieee80211_output_do: Packets larger than static buffer size, len = %d\n", (int)len);
        return ESP_ERR_INVALID_ARG;
    }

    call_wifi_lock_slot(OSI_SLOT(_mutex_lock));

    counter_offset = ifx == 0 ? 44u : 40u;
    store_u32(g_hmac_cnt, counter_offset,
              load_u32(g_hmac_cnt, counter_offset) + 1u);

    node = ieee80211_search_node(ifx, data, &status);
    if (node == NULL) {
        call_wifi_lock_slot(OSI_SLOT(_mutex_unlock));
        return (int)status;
    }

    if (ifx == WIFI_IF_AP) {
        if (((const uint8_t *)node)[offsetof(struct net80211_node, disconnect_pending)] != 0) {
            call_wifi_lock_slot(OSI_SLOT(_mutex_unlock));
            return ESP_ERR_WIFI_NOT_CONNECT;
        }

        if ((load_u32(node, offsetof(struct net80211_node, flags)) & NET80211_NODE_F_PWR_MGT) != 0 &&
            tx_mode == 0) {
            const void *ctx =
                load_ptr(&g_ic, offsetof(struct ieee80211com, ap_vif));
            int32_t current = load_i32(ctx, offsetof(struct net80211_vap, ps_queued));
            int32_t limit = load_i32(ctx, offsetof(struct net80211_vap, ps_queue_limit));

            if (current >= limit &&
                load_i32(node, offsetof(struct net80211_node, psq_state.depth)) > 0) {
                uint16_t count;
                memcpy(&count, g_hmac_cnt + 58, sizeof count);
                count = (uint16_t)(count + 1u);
                memcpy(g_hmac_cnt + 58, &count, sizeof count);
                call_wifi_lock_slot(OSI_SLOT(_mutex_unlock));
                return ESP_ERR_NO_MEM;
            }
        }
    }

    if (is_wapi_alloc_tx_buf(node) && !config_is_cache_tx_buf_enabled())
        txbuf = ieee80211_wapi_alloc_tx_buf(data, len);
    else
        txbuf = ieee80211_alloc_tx_buf(data, len, netbuf);

    if (txbuf == NULL) {
        call_wifi_lock_slot(OSI_SLOT(_mutex_unlock));
        return ESP_ERR_NO_MEM;
    }

    desc = load_ptr(txbuf, offsetof(struct net80211_ebuf, txdesc));
    store_u32(desc, offsetof(struct net80211_txdesc, control),
              (load_u32(desc, offsetof(struct net80211_txdesc, control)) &
               ~PP_TXDESC_IFX_MASK)
                       | ((ifx & 1u) << 19));

    mode_bit = (load_u32(&g_ic, offsetof(struct ieee80211com, mesh_enabled)) != 0 &&
                tx_mode == 1) ? NET80211_EBUF_F_MESH : 0u;
    store_u32(txbuf, offsetof(struct net80211_ebuf, flags),
              (load_u32(txbuf, offsetof(struct net80211_ebuf, flags)) &
               ~NET80211_EBUF_F_MESH) | mode_bit);

    (void)ieee80211_post_hmac_tx(txbuf);
    call_wifi_lock_slot(OSI_SLOT(_mutex_unlock));
    return 0;
}
