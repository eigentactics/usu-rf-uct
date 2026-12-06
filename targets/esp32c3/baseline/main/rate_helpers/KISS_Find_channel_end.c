/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void *pAKGuideGlob;
extern void *pAkTrans;
extern void *pAPListHead;
extern uint8_t AK_Group_bssid[6];
extern uint8_t SnifGlob[32];
extern uint8_t channel_timer[20];
extern uint8_t KissRes_ht20_timer[20];
extern uint32_t g_channel_timer_init;
extern void *SC_TAG;
extern void *SC_EVENT;
extern void **g_osi_funcs_p;

extern void KISS_Init_Glob_Trans(void);
extern int32_t esp_wifi_set_channel(uint8_t primary, int secondary);
extern void sc_smartconfig_restart(void *);

/* Keep these as external calls rather than compiler builtins. */
extern void *kiss_copy(void *, const void *, size_t) __asm__("memcpy");
extern int kiss_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t kiss_u16 __attribute__((__may_alias__));
typedef uint32_t kiss_u32 __attribute__((__may_alias__));
typedef uint8_t *kiss_node_ptr __attribute__((__may_alias__));

typedef uint32_t (*kiss_log_fn)(int, const void *, const char *, ...);
typedef uint32_t (*kiss_timestamp_fn)(void);
typedef void (*kiss_timer_fn)(void *);
typedef void (*kiss_timer_setfn_fn)(void *, void (*)(void *), void *);
typedef void (*kiss_timer_arm_fn)(void *, uint32_t, bool);
typedef uint32_t (*kiss_event_wait_fn)(void *, uint32_t, int, int, uint32_t);

enum {
    OS_EVENT_WAIT = 180 / 4,
    OS_TIMER_ARM = 224 / 4,
    OS_TIMER_DISARM = 228 / 4,
    OS_TIMER_DONE = 232 / 4,
    OS_TIMER_SETFN = 236 / 4,
    OS_LOG = 332 / 4,
    OS_TIMESTAMP = 340 / 4
};

#define KISS_LOG(format, ...)                                              \
    do {                                                                   \
        void **osi = g_osi_funcs_p;                                        \
        if (osi != NULL) {                                                 \
            kiss_log_fn write_log = (kiss_log_fn)osi[OS_LOG];               \
            if (write_log != NULL) {                                       \
                const void *tag = SC_TAG;                                  \
                uint32_t timestamp = ((kiss_timestamp_fn)                   \
                                      osi[OS_TIMESTAMP])();                \
                (void)write_log(3, tag, (format), timestamp, __VA_ARGS__);   \
            }                                                              \
        }                                                                  \
    } while (0)

uint32_t KISS_Find_channel_end(void)
{
    uint8_t bssid[6];
    uint8_t *guide = pAKGuideGlob;
    int rssi = (int8_t)guide[16];
    (void)kiss_copy(bssid, guide + 17, sizeof bssid);
    uint8_t head_len = guide[23];

    if (SnifGlob[24] == 1) {
        KISS_LOG("I (%d) %s: right rssi:%d bssid:%02x:%02x:%02x:%02x:%02x:%02x\n",
                 SC_TAG, rssi, (unsigned)bssid[0], (unsigned)bssid[1],
                 (unsigned)bssid[2], (unsigned)bssid[3],
                 (unsigned)bssid[4], (unsigned)bssid[5]);
    }

    KISS_Init_Glob_Trans();
    uint8_t *trans = pAkTrans;
    guide = pAKGuideGlob;
    trans[24] = 1;
    trans[4] = head_len;
    *(kiss_u16 *)(guide + 8) = 0;
    guide[32] = 1;
    (void)kiss_copy(trans + 5, bssid, sizeof bssid);
    void *copy_result = kiss_copy(trans + 11, AK_Group_bssid, sizeof bssid);
    *(kiss_u32 *)trans = 1;

    if (SnifGlob[25] != 0) {
        ++SnifGlob[25];
        if (SnifGlob[24] == 1) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                kiss_log_fn write_log = (kiss_log_fn)osi[OS_LOG];
                if (write_log != NULL) {
                    const void *tag = SC_TAG;
                    uint32_t timestamp =
                        ((kiss_timestamp_fn)osi[OS_TIMESTAMP])();
                    return write_log(3, tag, "I (%d) %s: T|direct recved\n",
                                     timestamp, SC_TAG);
                }
            }
        }
        return (uint32_t)(uintptr_t)copy_result;
    }

    *(kiss_u32 *)(SnifGlob + 20) = 1;
    SnifGlob[25] = 1;

    KISS_LOG("I (%d) %s: TYPE: AIRKISS\n", SC_TAG);
    KISS_LOG("I (%d) %s: T|AP MAC: %02x:%02x:%02x:%02x:%02x:%02x\n",
             SC_TAG, (unsigned)trans[5], (unsigned)trans[6],
             (unsigned)trans[7], (unsigned)trans[8],
             (unsigned)trans[9], (unsigned)trans[10]);
    if (SnifGlob[24] == 1) {
        KISS_LOG("I (%d) %s: T|Head Len:%d\n", SC_TAG, (int)trans[4]);
    }

    uint8_t *ap = *(kiss_node_ptr *)((uint8_t *)pAPListHead + 88);
    while (ap != NULL && kiss_compare(bssid, ap, sizeof bssid) != 0)
        ap = *(kiss_node_ptr *)(ap + 88);

    uint8_t primary = 0;
    uint8_t secondary;
    if (ap != NULL) {
        primary = ap[84];
        secondary = ap[46];
    }
    if (primary == 0) {
        guide = pAKGuideGlob;
        primary = guide[24];
        secondary = guide[25];
    }

    ((kiss_timer_fn)g_osi_funcs_p[OS_TIMER_DISARM])(channel_timer);
    ((kiss_timer_fn)g_osi_funcs_p[OS_TIMER_DONE])(channel_timer);
    *(unsigned char *)&g_channel_timer_init = 0;
    (void)esp_wifi_set_channel(primary, secondary);

    ((kiss_timer_fn)g_osi_funcs_p[OS_TIMER_DISARM])(KissRes_ht20_timer);
    ((kiss_timer_fn)g_osi_funcs_p[OS_TIMER_DONE])(KissRes_ht20_timer);
    ((kiss_timer_setfn_fn)g_osi_funcs_p[OS_TIMER_SETFN])(
        KissRes_ht20_timer, sc_smartconfig_restart, NULL);
    ((kiss_timer_arm_fn)g_osi_funcs_p[OS_TIMER_ARM])(
        KissRes_ht20_timer, 31000, false);

    if (SnifGlob[24] == 1) {
        KISS_LOG("I (%d) %s: T|sniffer on ch:%d, snd_ch:%d\n",
                 SC_TAG, (int)primary, (int)secondary);
    }
    KISS_LOG("I (%d) %s: Found channel on %d-%d. Start to get ssid and password...\n",
             SC_TAG, (int)primary, (int)secondary);

    return ((kiss_event_wait_fn)g_osi_funcs_p[OS_EVENT_WAIT])(
        SC_EVENT, 1, 0, 0, UINT32_MAX);
}
