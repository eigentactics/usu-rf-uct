/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "core/misc_nvs.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

/* Unsized views preserve the retail-like -Os instruction schedule. */
extern uint8_t cnx_sta_assoc_ic_bytes[] __asm__("g_ic");
extern uint8_t *cnx_sta_assoc_misc_bytes __asm__("g_misc_nvs");
extern void **cnx_sta_assoc_osi_slots __asm__("g_osi_funcs_p");

#define IC_ADDR(member) \
    (cnx_sta_assoc_ic_bytes + NET80211_IC_OFFSET(member))
#define MISC_ADDR(member) \
    (cnx_sta_assoc_misc_bytes + offsetof(struct misc_nvs, member))
#define OSI_SLOT(member) \
    cnx_sta_assoc_osi_slots[offsetof(struct wifi_osi_funcs, member) / \
                            sizeof(void *)]
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))

extern void ic_set_sta(uint8_t, void *);
extern void cnx_beacon_timeout(void);
extern void cnx_handshake_timeout(void);
extern void wifi_log(int, int, int, const char *, ...);

typedef void (*timer_op_fn)(void *);
typedef void (*timer_setfn_fn)(void *, void *, void *);
typedef void (*timer_arm_fn)(void *, uint32_t, uint32_t);
typedef void (*assoc_cb_fn)(void);
typedef int (*assoc_check_fn)(void);

static uint16_t load_u16(const void *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static const uint8_t *load_table(const void *p)
{
    const uint8_t *table;
    memcpy(&table, p, sizeof table);
    return table;
}

static void reset_timer(void *timer, void (*callback)(void))
{
    ((timer_op_fn)OSI_SLOT(_timer_disarm))(timer);
    ((timer_op_fn)OSI_SLOT(_timer_done))(timer);
    ((timer_setfn_fn)OSI_SLOT(_timer_setfn))(timer, (void *)callback, 0);
}

static void arm_timer(void *timer, uint32_t duration)
{
    ((timer_arm_fn)OSI_SLOT(_timer_arm))(timer, duration, 0);
}

static void call_assoc_callback(const uint8_t *table, unsigned offset)
{
    if (table != 0) {
        assoc_cb_fn callback;
        memcpy(&callback, table + offset, sizeof callback);
        if (callback != 0)
            callback();
    }
}

void cnx_sta_associated(uint8_t *sta, uint8_t *node)
{
    ic_set_sta(1, node);

    uint8_t *beacon_timer = VAP_ADDR(sta, beacon_timer);
    uint8_t *handshake_timer = VAP_ADDR(sta, mlme_timer);

    reset_timer(beacon_timer, cnx_beacon_timeout);
    arm_timer(beacon_timer,
              (uint32_t)load_u16(VAP_ADDR(sta, inactive_time)) * 1000u);

    reset_timer(handshake_timer, cnx_handshake_timeout);

    if (load_u32(MISC_ADDR(wps_type)) != 0 &&
        load_u32(MISC_ADDR(wps_status)) == 2) {
        wifi_log(1, 4, 4, "start 20s connect timer");
        arm_timer(handshake_timer, 20000u);
        call_assoc_callback(load_table(IC_ADDR(wps_cb)), 12);
        return;
    }

    uint8_t mode = *IC_ADDR(sta_security.authmode);
    if (mode != NET80211_AUTH_WPA2_ENT &&
        mode != NET80211_AUTH_WPA2_ENT_SHA256 &&
        mode != NET80211_AUTH_WPA2_ENT_SHA384_SUITE_B) {
        wifi_log(1, 4, 4, "start 10s connect timer for 4 way handshake");
        arm_timer(handshake_timer, 10000u);
        return;
    }

    const uint8_t *table = load_table(IC_ADDR(wpa2_cb));
    if (table == 0)
        return;

    assoc_check_fn check;
    memcpy(&check, table + offsetof(struct wpa2_funcs, wpa2_init),
           sizeof check);
    if (check == 0)
        return;

    if (check() != 0) {
        wifi_log(1, 4, 4, "start 1s connect timer for 4 way handshake");
        arm_timer(handshake_timer, 1000u);
        return;
    }

    wifi_log(1, 4, 4, "start 30s connect timer for 4 way handshake");
    arm_timer(handshake_timer, 30000u);
    call_assoc_callback(load_table(IC_ADDR(wpa2_cb)),
                        offsetof(struct wpa2_funcs, wpa2_start));
}

#undef VAP_ADDR
#undef OSI_SLOT
#undef MISC_ADDR
#undef IC_ADDR
