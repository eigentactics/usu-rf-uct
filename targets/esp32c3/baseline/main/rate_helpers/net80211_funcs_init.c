/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/funcs.h"
#include "net80211/osi_funcs.h"

extern const char *esp_net80211_rom_version_get(void);
extern int net80211_printf(const char *, ...);
extern void net80211_data_ptr_init(void);
extern void net80211_softap_funcs_init(void);
extern void wifi_log(int, int, int, const char *, ...);

extern void cnx_node_is_existing(void);
extern void cnx_node_search(void);
extern void chm_is_at_home_channel(void);
extern void ieee80211_copy_eb_header(void);
extern void ieee80211_output_process(void);
extern void ieee80211_output_pending_eb(void);
extern void ieee80211_recycle_cache_eb(void);
extern void wifi_is_started(void);
extern void ieee80211_search_node(void);
extern void ieee80211_classify(void);
extern void ieee80211_output_raw_process(void);
extern void ic_ebuf_alloc(void);
extern void ic_ebuf_recycle_tx(void);
extern void ieee80211_encap_esfbuf(void);
extern void ieee80211_pwrsave(void);
extern void ieee80211_is_tx_allowed(void);
extern void wifi_get_macaddr(uint8_t, uint8_t *);
extern void ieee80211_crypto_encap(void);
extern void ieee80211_align_eb(void);
extern void ieee80211_ampdu_request(void);
extern void ieee80211_set_tx_desc(void);
extern void sta_input(void);
extern void ieee80211_ampdu_reorder(void);
extern void ieee80211_crypto_decap(void);
extern void ieee80211_decap(void);
extern void sta_rx_eapol(void);
extern void ieee80211_decap_amsdu(void);
extern void ic_ebuf_recycle_rx(void);
extern void sta_bip_check(void);
extern void sta_recv_mgmt(void);
extern void sta_recv_ctl(void);
extern void ampdu_dispatch(void);
extern void ampdu_dispatch_as_many_as_possible(void);
extern void ampdu_dispatch_movement(void);
extern void ampdu_dispatch_all(void);
extern void ampdu_dispatch_upto(void);
extern void ieee80211_ampdu_start_age_timer(void);
extern void ic_reset_rx_ba(void);
extern void ieee80211_set_tx_pti(void);
extern void esp_wifi_get_mode(void);
extern void wifi_ant_update_empty_func(void);
extern void wifi_rf_phy_enable(void);
extern void wifi_rf_phy_disable(void);
extern void ieee80211_gettid(void);

int net80211_funcs_init(void)
{
    const char *version = esp_net80211_rom_version_get();
    /* The disassembly identifies .LC9 but does not include its contents. */
    net80211_printf("net80211 rom version: %s\n", version);
    net80211_data_ptr_init();

    struct net80211_funcs *table =
        g_osi_funcs_p->_calloc_internal(1, sizeof(*table));
    net80211_funcs = table;

    if (table == NULL) {
        wifi_log(6, 1, 1, "alloc net80211 funcs fail\n");
        return 257;
    }

    /* Store callback addresses in four-byte RV32 slots; do not call them here. */
#define SET_SLOT(field, fn) (table->field = (net80211_slot_fn)(fn))
    SET_SLOT(cnx_node_is_existing, cnx_node_is_existing);
    SET_SLOT(cnx_node_search, cnx_node_search);
    SET_SLOT(chm_is_at_home_channel, chm_is_at_home_channel);
    SET_SLOT(ieee80211_copy_eb_header, ieee80211_copy_eb_header);
    SET_SLOT(ieee80211_output_process, ieee80211_output_process);
    SET_SLOT(ieee80211_output_pending_eb, ieee80211_output_pending_eb);
    SET_SLOT(ieee80211_recycle_cache_eb, ieee80211_recycle_cache_eb);
    SET_SLOT(wifi_is_started, wifi_is_started);
    SET_SLOT(ieee80211_search_node, ieee80211_search_node);
    SET_SLOT(ieee80211_classify, ieee80211_classify);
    SET_SLOT(ieee80211_output_raw_process, ieee80211_output_raw_process);
    SET_SLOT(ic_ebuf_alloc, ic_ebuf_alloc);
    SET_SLOT(ic_ebuf_recycle_tx, ic_ebuf_recycle_tx);
    SET_SLOT(ieee80211_encap_esfbuf, ieee80211_encap_esfbuf);
    SET_SLOT(ieee80211_pwrsave, ieee80211_pwrsave);
    SET_SLOT(ieee80211_is_tx_allowed, ieee80211_is_tx_allowed);
    SET_SLOT(wifi_get_macaddr, wifi_get_macaddr);
    SET_SLOT(ieee80211_crypto_encap, ieee80211_crypto_encap);
    SET_SLOT(ieee80211_align_eb, ieee80211_align_eb);
    SET_SLOT(ieee80211_ampdu_request, ieee80211_ampdu_request);
    SET_SLOT(ieee80211_set_tx_desc, ieee80211_set_tx_desc);
    SET_SLOT(sta_input, sta_input);
    SET_SLOT(ieee80211_ampdu_reorder, ieee80211_ampdu_reorder);
    SET_SLOT(ieee80211_crypto_decap, ieee80211_crypto_decap);
    SET_SLOT(ieee80211_decap, ieee80211_decap);
    SET_SLOT(sta_rx_eapol, sta_rx_eapol);
    SET_SLOT(ieee80211_decap_amsdu, ieee80211_decap_amsdu);
    SET_SLOT(ic_ebuf_recycle_rx, ic_ebuf_recycle_rx);
    SET_SLOT(sta_bip_check, sta_bip_check);
    SET_SLOT(sta_recv_mgmt, sta_recv_mgmt);
    SET_SLOT(sta_recv_ctl, sta_recv_ctl);
    SET_SLOT(reserved_50, 0);
    SET_SLOT(ampdu_dispatch, ampdu_dispatch);
    SET_SLOT(ampdu_dispatch_as_many_as_possible,
             ampdu_dispatch_as_many_as_possible);
    SET_SLOT(ampdu_dispatch_movement, ampdu_dispatch_movement);
    SET_SLOT(ampdu_dispatch_all, ampdu_dispatch_all);
    SET_SLOT(ampdu_dispatch_upto, ampdu_dispatch_upto);
    SET_SLOT(ieee80211_ampdu_start_age_timer,
             ieee80211_ampdu_start_age_timer);
    SET_SLOT(ic_reset_rx_ba, ic_reset_rx_ba);
    SET_SLOT(ieee80211_set_tx_pti, ieee80211_set_tx_pti);
    SET_SLOT(esp_wifi_get_mode, esp_wifi_get_mode);
    SET_SLOT(wifi_ant_update_empty_func, wifi_ant_update_empty_func);
    SET_SLOT(wifi_rf_phy_enable, wifi_rf_phy_enable);
    SET_SLOT(wifi_rf_phy_disable, wifi_rf_phy_disable);
    SET_SLOT(wifi_log, wifi_log);
    SET_SLOT(ieee80211_gettid, ieee80211_gettid);
#undef SET_SLOT

    net80211_softap_funcs_init();
    return 0;
}
