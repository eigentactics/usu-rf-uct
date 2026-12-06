/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/funcs.h"

extern void ieee80211_register_hostap_timer(void);
extern void hostap_input(void *);
extern void wifi_create_softap(void);
extern void wifi_destroy_softap(void);
extern int wifi_softap_start(void);
extern int wifi_softap_stop(void);
extern int wifi_softap_set_config(void *);
extern int wifi_softap_get_config(void *);
extern uint8_t wifi_softap_cur_max_ap_bss_num(void);

typedef void (*hostap_input_fn)(void *);
typedef void (*softap_action_fn)(void);
typedef int (*softap_state_fn)(void);
typedef int (*softap_config_fn)(void *);
typedef uint8_t (*softap_bss_count_fn)(void);

void net80211_softap_funcs_init(void)
{
    ieee80211_register_hostap_timer();

    struct net80211_funcs *table = net80211_funcs;

    *(hostap_input_fn volatile *)&table->hostap_input = hostap_input;
    *(softap_action_fn volatile *)&table->wifi_create_softap = wifi_create_softap;
    *(softap_action_fn volatile *)&table->wifi_destroy_softap = wifi_destroy_softap;
    *(softap_state_fn volatile *)&table->wifi_softap_start = wifi_softap_start;
    *(softap_state_fn volatile *)&table->wifi_softap_stop = wifi_softap_stop;
    *(softap_config_fn volatile *)&table->wifi_softap_set_config =
        wifi_softap_set_config;
    *(softap_config_fn volatile *)&table->wifi_softap_get_config =
        wifi_softap_get_config;
    *(softap_bss_count_fn volatile *)&table->wifi_softap_cur_max_ap_bss_num =
        wifi_softap_cur_max_ap_bss_num;
}
