/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"
#include "net80211/nvs.h"

extern uint8_t *cnx_choose_rc_nvs_bytes __asm__("g_wifi_nvs");

extern void wifi_log(int, int, int, const char *, ...);
extern const uint8_t *wifi_sta_get_prof_password(void);
extern int wifi_wpa2_is_started(void);
extern int wifi_wps_is_started(void);
extern int cnx_cal_rc_util(void *);
extern int cnx_validate_owe_bss(void *);
extern void cnx_owe_resync_data(void *);
extern int cnx_get_authtype_strength(uint8_t);
extern void cnx_clear_blacklist(void);
extern void cnx_remove_rc_except(void *);
extern void scan_update_scan_history(const void *, uint8_t, uint8_t, uint8_t);

static uint8_t *candidate_at(unsigned index)
{
    uint8_t *candidate;
    __builtin_memcpy(&candidate, NET80211_CNX_BYTES +
                     NET80211_CNX_OFFSET(rc) + 4 * index,
                     sizeof candidate);
    return candidate;
}

static uint32_t load_u32(const uint8_t *address)
{
    uint32_t value;
    __builtin_memcpy(&value, address, sizeof value);
    return value;
}

static uint16_t load_u16(const uint8_t *address)
{
    uint16_t value;
    __builtin_memcpy(&value, address, sizeof value);
    return value;
}

static void *finish_choice(uint8_t *candidate)
{
    if (load_u32(candidate +
                 offsetof(struct net80211_node, owe_transition_bssid)) != 0 ||
        load_u16(candidate +
                 offsetof(struct net80211_node, owe_transition_bssid) + 4) != 0)
        cnx_owe_resync_data(candidate);

    return candidate;
}

static void reset_candidate(uint8_t *candidate, const uint8_t *nvs)
{
    uint8_t flags =
        candidate[offsetof(struct net80211_node, reserved_00a)];
    uint8_t history_arg3 =
        candidate[offsetof(struct net80211_node, ftm_responder)];
    uint8_t history_arg1 =
        candidate[offsetof(struct net80211_node, chan)];

    candidate[offsetof(struct net80211_node, reserved_00a)] =
        (uint8_t)(flags | 4);
    uint8_t history_arg2 = nvs[offsetof(struct wifi_nvs, sta_ssid)];
    candidate[offsetof(struct net80211_node, rc_skip)] = 0;
    scan_update_scan_history(
        nvs + offsetof(struct wifi_nvs, sta_ssid) + 4, history_arg1,
        history_arg2, history_arg3);
}

void *cnx_choose_rc(void)
{
    uint8_t open_profile = 0;
    if (wifi_sta_get_prof_password()[0] == 0 &&
        wifi_wpa2_is_started() == 0)
        open_profile = (uint8_t)(wifi_wps_is_started() ^ 1);

    const uint8_t prefer_auth_strength =
        cnx_choose_rc_nvs_bytes[offsetof(struct wifi_nvs, sta_sort_method)];

    for (;;) {
        uint8_t *best = 0;
        int best_utility = -1920;
        unsigned index = 0;
        uint8_t count;

        while (index < (count =
               NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)])) {
            uint8_t *candidate = candidate_at(index++);
            int utility = cnx_cal_rc_util(candidate);

            if (candidate[offsetof(struct net80211_node, rc_skip)] != 0 ||
                utility < -1919)
                continue;

            if (open_profile != 0) {
                if (cnx_validate_owe_bss(candidate) == 0)
                    continue;

                uint8_t authmode =
                    candidate[offsetof(struct net80211_node, authmode)];
                if (authmode != 0 && (authmode & 0xfb) != 9) {
                    if (load_u32(NET80211_IC_BYTES +
                                 NET80211_IC_OFFSET(mesh_enabled)) == 0)
                        continue;

                    const uint8_t *nvs = cnx_choose_rc_nvs_bytes;
                    if (nvs[offsetof(struct wifi_nvs, bssid_set)] == 0 ||
                        memcmp(nvs + offsetof(struct wifi_nvs, sta_bssid),
                               candidate +
                                   offsetof(struct net80211_node, macaddr),
                               6) != 0)
                        continue;

                    return finish_choice(candidate);
                }
            }

            const uint8_t *nvs = cnx_choose_rc_nvs_bytes;
            if (nvs[offsetof(struct wifi_nvs, bssid_set)] != 0 &&
                memcmp(nvs + offsetof(struct wifi_nvs, sta_bssid),
                       candidate + offsetof(struct net80211_node, macaddr),
                       6) == 0)
                return finish_choice(candidate);

            if (best != 0) {
                if (prefer_auth_strength != 0 && open_profile == 0) {
                    int best_strength = cnx_get_authtype_strength(
                        best[offsetof(struct net80211_node, authmode)]);
                    int strength = cnx_get_authtype_strength(
                        candidate[offsetof(struct net80211_node, authmode)]);

                    if (strength < best_strength ||
                        (strength == best_strength && utility <= best_utility))
                        continue;
                } else if (utility <= best_utility) {
                    continue;
                }
            }

            best = candidate;
            best_utility = utility;
        }

        if (best != 0) {
            wifi_log(1, 4, 5, "best bss has set.");
            return finish_choice(best);
        }

        if (NET80211_CNX_BYTES[NET80211_CNX_OFFSET(blacklist_count)] == 0 ||
            count == 0)
            return 0;

        wifi_log(1, 4, 4, "no ap found,connect to ap in blacklist");

        const uint8_t *nvs = cnx_choose_rc_nvs_bytes;
        if (nvs[offsetof(struct wifi_nvs, sta_scan_method)] == 0) {
            reset_candidate(candidate_at(0), nvs);
            cnx_remove_rc_except(candidate_at(0));
        } else {
            for (unsigned i = 0;
                 i < NET80211_CNX_BYTES[NET80211_CNX_OFFSET(rc_count)]; ++i) {
                uint8_t *candidate = candidate_at(i);
                reset_candidate(candidate, cnx_choose_rc_nvs_bytes);
            }
        }

        cnx_clear_blacklist();
    }
}
