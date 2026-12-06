/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pCHListHead;
extern void *pAPListHead;
extern void *pTouchGlob;
extern void *SC_EVENT;
extern void *SC_TAG;
extern void **g_osi_funcs_p;

extern uint8_t SnifGlob[32];
extern uint8_t channel_timer[20];
extern uint8_t TouchRestart_ht20_timer[20];
extern uint8_t Restart_delay_timer[20];
extern uint8_t ET_Multicast_bssid[6];
extern uint8_t sc_restart_flag;
extern uint32_t g_channel_timer_init;
extern uint32_t g_ET_TimeOut;

extern void TOUCH_Init_glob(void);
extern void sc_smartconfig_restart(void *);
extern void restart_delay_cb(void *);
extern uint32_t esp_wifi_set_channel(uint8_t, int);

extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern int compare_bytes(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t halfword_alias __attribute__((__may_alias__));
typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint8_t *pointer_alias __attribute__((__may_alias__));

static uint8_t *load_link(const uint8_t *p, size_t offset)
{
    return *(const pointer_alias *)(p + offset);
}

enum {
    OSI_EVENT_WAIT    = 180 / 4,
    OSI_TIMER_ARM     = 224 / 4,
    OSI_TIMER_DISARM  = 228 / 4,
    OSI_TIMER_DONE    = 232 / 4,
    OSI_TIMER_SETFN   = 236 / 4,
    OSI_LOG_WRITE     = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

typedef void (*timer_op)(void *);
typedef void (*timer_callback)(void *);
typedef void (*timer_setfn)(void *, timer_callback, void *);
typedef void (*timer_arm)(void *, uint32_t, int);
typedef uint32_t (*event_wait)(void *, uint32_t, int, int, uint32_t);
typedef uint32_t (*log_timestamp)(void);
typedef void (*log_write)(int, const void *, const char *, ...);

static void stop_timer(void *timer)
{
    ((timer_op)g_osi_funcs_p[OSI_TIMER_DISARM])(timer);
    ((timer_op)g_osi_funcs_p[OSI_TIMER_DONE])(timer);
}

struct log_record {
    log_write write;
    const void *tag;
    uint32_t time;
};

static struct log_record begin_log(void **osi)
{
    struct log_record log = {0};

    if (osi != NULL && (log.write = (log_write)osi[OSI_LOG_WRITE]) != NULL) {
        log.tag = SC_TAG;
        log.time = ((log_timestamp)osi[OSI_LOG_TIMESTAMP])();
    }
    return log;
}

uint32_t touch_find_sync_ht20_end(void)
    __asm__("TOUCH_Find_sync_ht20_end.constprop.0");

uint32_t touch_find_sync_ht20_end(void)
{
    uint8_t *entry = load_link(pCHListHead, 12);
    uint8_t bssid[6];
    int best_rssi = 0;
    uint8_t head_len = 0;
    uint8_t channel = 0;
    uint8_t secondary = 0;
    uint8_t *touch;
    void **osi;
    struct log_record log;

    TOUCH_Init_glob();

    for (; entry != NULL; entry = load_link(entry, 12)) {
        int rssi = (int8_t)entry[6];

        if (best_rssi == 0 || best_rssi < rssi) {
            copy_bytes(bssid, entry, sizeof bssid);
            touch = pTouchGlob;
            head_len = entry[7];
            touch[28] = entry[8];
            *(halfword_alias *)(touch + 30) =
                *(const halfword_alias *)(entry + 10);
            best_rssi = rssi;
        }
    }

    if (SnifGlob[24] == 1) {
        osi = g_osi_funcs_p;
        log_write write = osi != NULL ? (log_write)osi[OSI_LOG_WRITE] : NULL;

        if (write != NULL) {
            unsigned int first = bssid[0];
            const void *tag = SC_TAG;
            uint32_t time = ((log_timestamp)osi[OSI_LOG_TIMESTAMP])();

            write(3, tag,
                  "I (%d) %s: confirm rssi:%d, bssid:%02x:%02x:%02x:%02x:%02x:%02x\n",
                  (int)time, SC_TAG, best_rssi, first, (unsigned int)bssid[1],
                  (unsigned int)bssid[2], (unsigned int)bssid[3],
                  (unsigned int)bssid[4], (unsigned int)bssid[5]);
        }
    }

    SnifGlob[25] = 1;
    osi = g_osi_funcs_p;
    *(word_alias *)(SnifGlob + 20) = 0;
    log = begin_log(osi);
    if (log.write != NULL) {
        log.write(3, log.tag, "I (%d) %s: TYPE: ESPTOUCH\n",
                  (int)log.time, SC_TAG);
    }

    touch = pTouchGlob;
    touch[8] = head_len;
    *(word_alias *)touch = 1;
    touch[23] = 1;

    for (entry = load_link(pAPListHead, 88);
         entry != NULL;
         entry = load_link(entry, 88)) {
        if (compare_bytes(bssid, entry, sizeof bssid) == 0) {
            channel = entry[84];
            secondary = entry[46];
            break;
        }
    }

    stop_timer(channel_timer);
    ((unsigned char *)&g_channel_timer_init)[0] = 0;
    esp_wifi_set_channel(channel, secondary);

    touch = pTouchGlob;
    touch[24] = channel;
    touch[25] = secondary;

    stop_timer(TouchRestart_ht20_timer);
    ((timer_setfn)g_osi_funcs_p[OSI_TIMER_SETFN])(
        TouchRestart_ht20_timer, sc_smartconfig_restart, NULL);
    ((timer_arm)g_osi_funcs_p[OSI_TIMER_ARM])(
        TouchRestart_ht20_timer, g_ET_TimeOut * UINT32_C(1000), 0);

    stop_timer(Restart_delay_timer);
    ((timer_setfn)g_osi_funcs_p[OSI_TIMER_SETFN])(
        Restart_delay_timer, restart_delay_cb, NULL);

    uint8_t verbose = SnifGlob[24];
    sc_restart_flag = 0;
    if (verbose == 1) {
        log = begin_log(g_osi_funcs_p);
        if (log.write != NULL) {
            log.write(3, log.tag, "I (%d) %s: T|sniffer on ch:%d,width:%d\n",
                      (int)log.time, SC_TAG, (int)channel, (int)secondary);
        }
    }

    copy_bytes((uint8_t *)pTouchGlob + 9, bssid, sizeof bssid);
    log = begin_log(g_osi_funcs_p);
    if (log.write != NULL) {
        const uint8_t *mac = (const uint8_t *)pTouchGlob + 9;

        log.write(3, log.tag,
                  "I (%d) %s: T|AP MAC: %02x:%02x:%02x:%02x:%02x:%02x\n",
                  (int)log.time, SC_TAG,
                  (unsigned int)mac[0], (unsigned int)mac[1],
                  (unsigned int)mac[2], (unsigned int)mac[3],
                  (unsigned int)mac[4], (unsigned int)mac[5]);
    }

    copy_bytes((uint8_t *)pTouchGlob + 15, ET_Multicast_bssid, 6);
    if (SnifGlob[24] == 1) {
        log = begin_log(g_osi_funcs_p);
        if (log.write != NULL) {
            touch = pTouchGlob;
            log.write(3, log.tag, "I (%d) %s: T|Head Len:%d\n",
                      (int)log.time, SC_TAG, (int)touch[8]);
        }
    }

    touch = pTouchGlob;
    osi = g_osi_funcs_p;
    if (*(const word_alias *)(touch + 4) == 0) {
        *(halfword_alias *)(touch + 26) =
            *(const halfword_alias *)(touch + 24);

        log = begin_log(osi);
        if (log.write != NULL) {
            touch = pTouchGlob;
            log.write(3, log.tag,
                      "I (%d) %s: Found channel on %d-%d. Start to get ssid and password...\n",
                      (int)log.time, SC_TAG, (int)touch[24], (int)touch[25]);
        }

        ((event_wait)g_osi_funcs_p[OSI_EVENT_WAIT])(
            SC_EVENT, 1, 0, 0, UINT32_MAX);

        if (SnifGlob[24] == 1) {
            log = begin_log(g_osi_funcs_p);
            if (log.write != NULL) {
                log.write(3, log.tag, "I (%d) %s: T|SYNC STATUS\n",
                          (int)log.time, SC_TAG);
            }
        }
    }

    stop_timer(channel_timer);
    ((unsigned char *)&g_channel_timer_init)[0] = 0;
    return esp_wifi_set_channel(channel, secondary);
}
