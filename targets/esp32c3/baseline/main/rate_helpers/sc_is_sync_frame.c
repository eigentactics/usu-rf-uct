/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *g_config_data;
extern const uint8_t sc_fixed_offset[];
extern uint8_t zero_mac[6];
extern void **g_osi_funcs_p;
extern void *SC_TAG;
extern uint8_t channel_timer[20];
extern uint32_t g_channel_timer_init;

extern uint8_t *sc_get_apinfo(const uint8_t *);
extern void sc_set_dst_chan(uint32_t);
extern int esp_wifi_set_channel(uint8_t, int);
extern void sc_channel_timer_cb(void *);

/* Keep these as external calls, including the fixed-size operations. */
extern int sync_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *sync_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *sync_memset(void *, int, size_t) __asm__("memset");

typedef void (*sync_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*sync_timestamp_fn)(void);
typedef void (*sync_timer_disarm_fn)(void *);
typedef uint16_t sync_u16 __attribute__((__may_alias__));

enum {
    CFG_PEER_MAC = 0xa30,
    CFG_CHANNEL = 0xa36,
    CFG_SSID = 0xa8b,
    CFG_AP_MAC = 0xaee,
    OSI_TIMER_DISARM = 228 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

static const uint16_t sync_lengths[] = {
    0x0418, 0x0080, 0x0081, 0x0082, 0x0083, 0x0084, 0x0085, 0x0086, 0
};

uint32_t sc_is_sync_frame(uint32_t, uint32_t, uint32_t,
                          uint32_t, uint32_t, uint32_t);

/*
 * The listed prototype has six parameters, but the retail entry also
 * consumes the incoming a6. Give the implementation a seventh ABI
 * parameter so that it reads a6 directly at the public symbol.
 */
uint32_t sc_is_sync_frame_rv32(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t)
    __asm__("sc_is_sync_frame");

uint32_t
sc_is_sync_frame_rv32(uint32_t frame_type, uint32_t frame_length,
                     uint32_t ap_mac_addr, uint32_t peer_mac_addr,
                     uint32_t current_channel, uint32_t slot,
                     uint32_t incoming_a6)
{
    if (frame_type > 4)
        return 0;

    uint8_t fixed = sc_fixed_offset[2u * frame_type + slot];
    uint32_t length = frame_length - fixed;
    unsigned index = 0;
    while (sync_lengths[index] != 0 && length != sync_lengths[index])
        ++index;
    if (sync_lengths[index] == 0)
        return 0;

    const uint8_t *ap_mac = (const uint8_t *)(uintptr_t)ap_mac_addr;
    const uint8_t *peer_mac = (const uint8_t *)(uintptr_t)peer_mac_addr;
    uint8_t *cfg = g_config_data;
    int replace_ap = 0;

    if (sync_memcmp(cfg + CFG_AP_MAC, zero_mac, 6) == 0) {
        sync_memcpy(cfg + CFG_AP_MAC, ap_mac, 6);
        sync_memcpy(cfg + CFG_PEER_MAC, peer_mac, 6);
    } else {
        if (sync_memcmp(cfg + CFG_PEER_MAC, peer_mac, 6) != 0)
            return 0;
        if (sync_memcmp(cfg + CFG_AP_MAC, ap_mac, 6) != 0) {
            if (slot == 0)
                return 0;
            replace_ap = 1;
            sync_memcpy(cfg + CFG_AP_MAC, ap_mac, 6);
            sync_memcpy(cfg + CFG_PEER_MAC, peer_mac, 6);
        }
    }

    if (replace_ap && cfg[0] == 3)
        cfg[0] = 0;

    uint8_t *record = cfg + 20u * slot;
    record[2] = (uint8_t)(index << 3);
    record[3] = (uint8_t)(index << 3);
    record[1] = fixed;
    record[7] = 100;
    *(sync_u16 *)(record + 10) = (uint16_t)incoming_a6;
    *(sync_u16 *)(record + 12) = (uint16_t)incoming_a6;
    sync_memset(cfg + CFG_SSID, 0, 33);

    uint8_t *ap = sc_get_apinfo(ap_mac);
    void **osi;
    sync_log_fn log;
    uint8_t ap_channel;

    if (ap == NULL)
        goto fallback_channel;

    if (ap[48u + slot] > 4) {
        osi = g_osi_funcs_p;
        if (osi == NULL || (log = (sync_log_fn)osi[OSI_LOG_WRITE]) == NULL)
            goto fallback_channel;

        const char *tag = SC_TAG;
        uint32_t timestamp = ((sync_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
        log(2, tag, "W (%d) %s: invalid apinfo ssid:%s\n",
            (int)timestamp, (const char *)SC_TAG, (const char *)(ap + 51));
    }

    if (ap[48u + slot] != frame_type)
        goto fallback_channel;
    ap_channel = ap[84];
    if (ap_channel == 0)
        goto fallback_channel;

    osi = g_osi_funcs_p;
    if (current_channel == ap_channel) {
        ((uint8_t *)g_config_data)[CFG_CHANNEL] = (uint8_t)current_channel;
        if (osi == NULL || (log = (sync_log_fn)osi[OSI_LOG_WRITE]) == NULL)
            goto switch_channel;

        const char *tag = SC_TAG;
        uint32_t timestamp = ((sync_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
        log(3, tag, "I (%d) %s: lock channel: %d\n",
            (int)timestamp, (const char *)SC_TAG, (int)current_channel);
    } else {
        if (osi != NULL && (log = (sync_log_fn)osi[OSI_LOG_WRITE]) != NULL) {
            const char *tag = SC_TAG;
            uint32_t timestamp = ((sync_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
            int logged_channel = ap[84];
            log(3, tag, "I (%d) %s: fix channel from %d to %d\n",
                (int)timestamp, (const char *)SC_TAG,
                (int)current_channel, logged_channel);
        }
        ap_channel = ap[84];
        ((uint8_t *)g_config_data)[CFG_CHANNEL] = ap_channel;
        sc_set_dst_chan(ap_channel);
    }
    goto check_channel;

fallback_channel:
    if (current_channel != 0) {
        ((uint8_t *)g_config_data)[CFG_CHANNEL] = (uint8_t)current_channel;
        goto switch_channel;
    }

check_channel:
    if (((uint8_t *)g_config_data)[CFG_CHANNEL] == 0)
        goto update_ssid;

switch_channel:
    osi = g_osi_funcs_p;
    ((sync_timer_disarm_fn)osi[OSI_TIMER_DISARM])(channel_timer);
    *(uint8_t *)&g_channel_timer_init = 0;
    esp_wifi_set_channel(((uint8_t *)g_config_data)[CFG_CHANNEL], 0);
    sc_channel_timer_cb(NULL);

update_ssid:
    cfg = g_config_data;
    if (ap != NULL) {
        sync_memcpy(cfg + CFG_SSID, ap + 51, 33);
    } else {
        sync_memset(cfg + CFG_SSID, 0, 33);
        osi = g_osi_funcs_p;
        if (osi != NULL && (log = (sync_log_fn)osi[OSI_LOG_WRITE]) != NULL) {
            const char *tag = SC_TAG;
            uint32_t timestamp = ((sync_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
            log(3, tag, "I (%d) %s: ssid is hidden\n",
                (int)timestamp, (const char *)SC_TAG);
        }
    }

    return 1;
}
