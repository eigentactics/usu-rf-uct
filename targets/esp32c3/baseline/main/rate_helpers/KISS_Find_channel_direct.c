/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pAPListHead;
extern void *pAKGuideGlob;
extern void *pAkDiret;
extern void *SC_TAG;
extern void *SC_EVENT;
extern void **g_osi_funcs_p;
extern uint8_t SnifGlob[32];
extern uint8_t channel_timer[20];
extern uint8_t KissRes_ht20_timer[20];
extern uint32_t g_channel_timer_init;

extern void KISS_Init_Glob_Diret(void);
extern int32_t esp_wifi_set_channel(uint8_t primary, int secondary);
extern void sc_smartconfig_restart(void *);

extern int kiss_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *kiss_memmove(void *, const void *, size_t) __asm__("memmove");
extern void *kiss_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *kiss_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t kiss_u16 __attribute__((__may_alias__));
typedef uint32_t kiss_u32 __attribute__((__may_alias__));

typedef uint32_t (*kiss_log_fn)(int, const void *, const char *, ...);
typedef uint32_t (*kiss_timestamp_fn)(void);
typedef void (*kiss_timer_fn)(void *);
typedef void (*kiss_timer_setfn_fn)(void *, void (*)(void *), void *);
typedef void (*kiss_timer_arm_fn)(void *, uint32_t, int);
typedef void (*kiss_event_post_fn)(void *, int32_t, const void *, size_t,
                                   uint32_t);

static uint16_t kiss_read16(const void *p)
{
    return *(const kiss_u16 *)p;
}

static uint32_t kiss_read32(const void *p)
{
    return *(const kiss_u32 *)p;
}

static void kiss_write16(void *p, uint16_t value)
{
    *(kiss_u16 *)p = value;
}

static void kiss_write32(void *p, uint32_t value)
{
    *(kiss_u32 *)p = value;
}

static int kiss_match_delta(int value)
{
    int masked = value & ~4;
    return masked == 2 || masked == -6;
}

/* Retail keeps the three deltas in a stack array at sp+40 (96-byte frame) and
   leaves a0 pointing past the last slot when the delta checks reject the frame:
   the loop exits to the epilogue at 0x4e6 with a0 = sp+46, the incoming sp - 50. */
static uint32_t kiss_delta_reject(void *incoming_sp)
{
    return (uint32_t)(uintptr_t)incoming_sp - 50u;
}

static kiss_log_fn kiss_get_logger(void **osi)
{
    return osi ? (kiss_log_fn)osi[332 / 4] : NULL;
}

static void kiss_log_mac(const char *format, const uint8_t *mac)
{
    void **osi = g_osi_funcs_p;
    kiss_log_fn log = kiss_get_logger(osi);
    if (log) {
        const void *tag = SC_TAG;
        uint32_t timestamp = ((kiss_timestamp_fn)osi[340 / 4])();
        log(3, tag, format, timestamp, SC_TAG,
            mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
    }
}

static uint32_t kiss_log_channel(void **osi, kiss_log_fn log,
                                 const char *format, const uint8_t *ap)
{
    const void *tag = SC_TAG;
    uint32_t timestamp = ((kiss_timestamp_fn)osi[340 / 4])();
    return log(3, tag, format, timestamp, SC_TAG, ap[84], ap[46]);
}

uint32_t KISS_Find_channel_direct(uint32_t input)
{
    uint8_t *frame = (uint8_t *)(uintptr_t)input;
    const uint8_t *bssid = frame + 52;
    uint8_t *ap = (uint8_t *)(uintptr_t)
        kiss_read32((const uint8_t *)pAPListHead + 88);
    uint32_t result = input;

    while (ap) {
        result = (uint32_t)kiss_memcmp(bssid, ap, 6);
        if (result == 0)
            break;
        ap = (uint8_t *)(uintptr_t)kiss_read32(ap + 88);
    }
    if (!ap)
        return result;

    uint16_t length = (uint16_t)(kiss_read32(frame + 44) & 0x0fff);
    uint16_t sequence = kiss_read16(frame + 70) >> 4;
    if (length < 64 || length > 125 || kiss_read16(ap + 14) == sequence)
        return 0;

    uint8_t *history = ap + 6;
    kiss_memmove(history, ap + 8, 6);
    kiss_write16(ap + 12, length);
    kiss_write16(ap + 14, sequence);

    int delta[3];
    unsigned positive = 0;
    for (unsigned i = 0; i < 3; ++i) {
        delta[i] = (int16_t)(length - kiss_read16(history + 2 * i));
        if (delta[i] < -3 || delta[i] > 3)
            return kiss_delta_reject(__builtin_frame_address(0));
        positive += delta[i] > 0;
    }
    if (!kiss_match_delta(delta[0] + delta[1] + delta[2]) ||
        !kiss_match_delta(delta[0] * delta[1] * delta[2]))
        return kiss_delta_reject(__builtin_frame_address(0));

    uint8_t *guide = pAKGuideGlob;
    int count = (int16_t)(kiss_read16(guide) + 1);
    kiss_write16(guide, (uint16_t)count);
    kiss_write16(guide + 2 * count, (uint16_t)(length - 1 - positive));
    if ((int16_t)kiss_read16(guide) <= 0)
        return (uint32_t)(uintptr_t)kiss_memset(history, 0, 8);

    KISS_Init_Glob_Diret();
    uint8_t *direct = pAkDiret;
    if (!direct) {
        void **osi = g_osi_funcs_p;
        kiss_log_fn log = kiss_get_logger(osi);
        if (log) {
            const void *tag = SC_TAG;
            uint32_t timestamp = ((kiss_timestamp_fn)osi[340 / 4])();
            log(1, tag, "E (%d) %s: p_kiss NULL\n", timestamp, SC_TAG);
        }
    }

    guide = pAKGuideGlob;
    direct[24] = 0;
    count = (int16_t)kiss_read16(guide);
    direct[4] = (uint8_t)kiss_read16(guide + 2 * count);
    kiss_write16(guide, 0);
    guide[31] = 1;

    if (frame[48] == 136) {
        direct[20] = 1;
        uint16_t value = kiss_read16(frame + 72);
        kiss_write16(direct + 22, (uint16_t)((value << 8) | (value >> 8)));
    }

    kiss_memcpy(direct + 5, frame + 58, 6);
    kiss_memcpy(direct + 11, bssid, 6);
    kiss_write32(direct, 1);

    uint8_t transfers = SnifGlob[25];
    if (transfers != 0) {
        SnifGlob[25] = (uint8_t)(transfers + 1);
        uint8_t primary = ap[84];
        uint8_t secondary = ap[46];
        result = primary;
        if (SnifGlob[1] != primary || SnifGlob[2] != secondary)
            result = (uint32_t)esp_wifi_set_channel(primary, secondary);

        if (SnifGlob[24] == 1) {
            void **osi = g_osi_funcs_p;
            kiss_log_fn log = kiss_get_logger(osi);
            if (log)
                return kiss_log_channel(
                    osi, log, "I (%d) %s: T|trans ch%d,snd_ch:%d\n", ap);
        }
        return result;
    }

    ((kiss_timer_fn)g_osi_funcs_p[228 / 4])(channel_timer);
    ((kiss_timer_fn)g_osi_funcs_p[232 / 4])(channel_timer);
    uint8_t primary = ap[84];
    uint8_t secondary = ap[46];
    ((uint8_t *)&g_channel_timer_init)[0] = 0;
    esp_wifi_set_channel(primary, secondary);

    ((kiss_timer_fn)g_osi_funcs_p[228 / 4])(KissRes_ht20_timer);
    ((kiss_timer_fn)g_osi_funcs_p[232 / 4])(KissRes_ht20_timer);
    ((kiss_timer_setfn_fn)g_osi_funcs_p[236 / 4])(
        KissRes_ht20_timer, sc_smartconfig_restart, NULL);
    ((kiss_timer_arm_fn)g_osi_funcs_p[224 / 4])(KissRes_ht20_timer, 31000, 0);

    void **osi = g_osi_funcs_p;
    kiss_write32(SnifGlob + 20, 1);
    SnifGlob[25] = 1;
    kiss_log_fn log = kiss_get_logger(osi);
    if (log) {
        const void *tag = SC_TAG;
        uint32_t timestamp = ((kiss_timestamp_fn)osi[340 / 4])();
        log(3, tag, "I (%d) %s: TYPE: AIRKISS\n", timestamp, SC_TAG);
    }

    kiss_log_mac("I (%d) %s: T|PHONE MAC: %02x:%02x:%02x:%02x:%02x:%02x\n",
                 direct + 5);
    kiss_log_mac("I (%d) %s: T|AP MAC:%02x:%02x:%02x:%02x:%02x:%02x\n",
                 direct + 11);

    if (SnifGlob[24] == 1) {
        osi = g_osi_funcs_p;
        log = kiss_get_logger(osi);
        if (log) {
            const void *tag = SC_TAG;
            uint32_t timestamp = ((kiss_timestamp_fn)osi[340 / 4])();
            log(3, tag, "I (%d) %s: T|head Len:%d\n",
                timestamp, SC_TAG, direct[4]);
        }

        if (!log || SnifGlob[24] == 1) {
            osi = g_osi_funcs_p;
            log = kiss_get_logger(osi);
            if (log)
                kiss_log_channel(
                    osi, log, "I (%d) %s: T|sniffer on ch:%d,snd_ch:%d\n", ap);
        }
    }

    osi = g_osi_funcs_p;
    log = kiss_get_logger(osi);
    if (log)
        kiss_log_channel(
            osi, log,
            "I (%d) %s: Found channel on %d-%d. Start to get ssid and password...\n",
            ap);

    ((kiss_event_post_fn)g_osi_funcs_p[180 / 4])(
        SC_EVENT, 1, NULL, 0, UINT32_MAX);
    return (uint32_t)(uintptr_t)kiss_memset(history, 0, 8);
}
