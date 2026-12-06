/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t SnifGlob[32];
extern uint8_t ET_Multicast_bssid[6];
extern uint8_t ET_Broadcast_bssid[6];
extern uint8_t channel_timer[20];
extern uint8_t TouchRestart_ht20_timer[20];
extern uint8_t Restart_delay_timer[20];
extern uint8_t sc_restart_flag;
extern uint32_t g_channel_timer_init;
extern uint32_t g_ET_TimeOut;
extern uint32_t g_sync_len_min;
extern uint32_t g_sync_min;
extern void *pAPListHead;
extern void *pETGuideGlob;
extern void *pCHListTral;
extern void *pTouchGlob;
extern void *SC_EVENT;
extern void *SC_TAG;
extern void **g_osi_funcs_p;

extern uint32_t touch_sync_end(void)
    __asm__("TOUCH_Find_sync_ht20_end.constprop.0");
extern uint32_t sc_smartconfig_restart(void *);
extern void sc_channel_timer_cb(void *);
extern void restart_delay_cb(void *);
extern void TOUCH_Init_glob(void);
extern int esp_wifi_set_channel(uint8_t, int);

/* Preserve the library calls, including the actual memcmp return value. */
extern int lib_compare(const void *, const void *, size_t) __asm__("memcmp");
extern void *lib_move(void *, const void *, size_t) __asm__("memmove");
extern void *lib_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *lib_set(void *, int, size_t) __asm__("memset");

typedef struct __attribute__((packed, may_alias)) {
    uint16_t v;
} field16;

typedef struct __attribute__((packed, may_alias)) {
    uint32_t v;
} field32;

static uint16_t get16(const void *p)
{
    return ((const field16 *)p)->v;
}

static uint32_t get32(const void *p)
{
    return ((const field32 *)p)->v;
}

static void put16(void *p, uint16_t v)
{
    ((field16 *)p)->v = v;
}

static void put32(void *p, uint32_t v)
{
    ((field32 *)p)->v = v;
}

static uint8_t *get_pointer(const void *p)
{
    return (uint8_t *)(uintptr_t)get32(p);
}

static uint16_t swap16(uint16_t v)
{
    return (uint16_t)((v << 8) | (v >> 8));
}

typedef void (*log_fn)(int, const void *, const char *, ...);
typedef uint32_t (*timestamp_fn)(void);
typedef void *(*calloc_fn)(size_t, size_t);
typedef void (*timer_op_fn)(void *);
typedef void (*timer_arm_fn)(void *, uint32_t, int);
typedef void (*timer_set_fn)(void *, void (*)(void *), void *);
typedef void (*restart_timer_set_fn)(void *, uint32_t (*)(void *), void *);
typedef int (*event_post_fn)(void *, int32_t, const void *, size_t, uint32_t);

enum {
    OSI_EVENT_POST = 45,
    OSI_TIMER_ARM = 56,
    OSI_TIMER_DISARM = 57,
    OSI_TIMER_DONE = 58,
    OSI_TIMER_SET = 59,
    OSI_LOG = 83,
    OSI_TIMESTAMP = 85,
    OSI_CALLOC = 92
};

/* Compute the log arguments that come from mutable state after the clock call. */
#define WITH_LOG(enabled, ...)                                             \
    do {                                                                   \
        if (enabled) {                                                     \
            void **ops = g_osi_funcs_p;                                     \
            if (ops != NULL && ops[OSI_LOG] != NULL) {                      \
                log_fn log_write = (log_fn)ops[OSI_LOG];                    \
                const void *tag = SC_TAG;                                  \
                uint32_t stamp = ((timestamp_fn)ops[OSI_TIMESTAMP])();      \
                __VA_ARGS__;                                               \
            }                                                              \
        }                                                                  \
    } while (0)

#define MAC_ARGS(p)                                                        \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2],                   \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static void stop_timer(void *timer)
{
    ((timer_op_fn)g_osi_funcs_p[OSI_TIMER_DISARM])(timer);
    ((timer_op_fn)g_osi_funcs_p[OSI_TIMER_DONE])(timer);
}

static void lock_ap_channel(const uint8_t *ap)
{
    stop_timer(channel_timer);
    uint8_t primary = ap[84];
    int secondary = ap[46];
    ((unsigned char *)&g_channel_timer_init)[0] = 0;
    esp_wifi_set_channel(primary, secondary);
}

static int sync_value_matches(uint16_t v)
{
    unsigned masked = v & 0xfffbu;
    return masked == 2u || masked == 0xfffau;
}

uint32_t TOUCH_Find_sync_ht20(uint32_t input)
{
    uint8_t *frame = (uint8_t *)(uintptr_t)input;
    uint8_t *ap = get_pointer((const uint8_t *)pAPListHead + 88);
    uint8_t channel = SnifGlob[1];

    int cmp = lib_compare(frame + 52, ET_Multicast_bssid, 3);
    if (cmp != 0)
        cmp = lib_compare(frame + 52, ET_Broadcast_bssid, 6);
    int first_address = cmp == 0;

    if (!first_address) {
        cmp = lib_compare(frame + 64, ET_Multicast_bssid, 3);
        if (cmp != 0)
            cmp = lib_compare(frame + 64, ET_Broadcast_bssid, 6);
        if (cmp != 0)
            return (uint32_t)cmp;
    }

    uint8_t *guide = pETGuideGlob;
    if (first_address) {
        if (guide[27] != channel) {
            uint8_t locked = guide[26];
            guide[27] = channel;
            if (locked == 1)
                return touch_sync_end();
        }
    } else if (guide[28] != channel) {
        guide[28] = channel;
    }

    const uint8_t *ap_address = frame + (first_address ? 58 : 52);
    while (ap != NULL) {
        cmp = lib_compare(ap_address, ap, 6);
        if (cmp == 0)
            break;
        ap = get_pointer(ap + 88);
    }
    if (ap == NULL)
        return (uint32_t)cmp;

    unsigned length = get32(frame + 44) & 0xfffu;
    unsigned sequence = get16(frame + 70) >> 4;
    if (length > 640 || length < (uint16_t)g_sync_len_min)
        return 0;

    uint8_t *history = ap + (first_address ? 36 : 26);
    if (get16(history + 8) == sequence && get16(ap + 32) == length)
        return 0;

    lib_move(history, history + 2, 6);
    put16(history + 6, (uint16_t)length);
    put16(history + 8, (uint16_t)sequence);

    uint16_t diffs[3];
    unsigned near = 0;
    unsigned positive = 0;
    for (unsigned i = 0; i < 3; ++i) {
        uint16_t d = (uint16_t)(length - get16(history + 2 * i));
        diffs[i] = d;
        if ((uint16_t)(d + 3) <= 6) {
            ++near;
            if ((int16_t)d > 0)
                ++positive;
        }
    }

    if (near != 3 ||
        !sync_value_matches((uint16_t)(diffs[0] + diffs[1] + diffs[2])) ||
        !sync_value_matches((uint16_t)((uint32_t)diffs[0] * diffs[1] * diffs[2])))
        /* Retail falls out of the delta loop (.L102 -> .L93, .L123 -> .L93) with
         * a0 still holding its 16-bit delta cursor: sp+40 advanced three
         * halfwords, sp+46 in its 112-byte frame, the caller's sp minus 66. */
        return (uint32_t)(uintptr_t)__builtin_frame_address(0) - 66u;

    unsigned count_offset = first_address ? 8 : 0;
    uint8_t *count_field = guide + count_offset;
    int count = (int16_t)(uint16_t)(get16(count_field) + 1);
    unsigned minimum = (uint16_t)g_sync_min;
    put16(count_field, (uint16_t)count);
    put16(count_field + 2 * count, (uint16_t)(length - minimum - positive));

    if (first_address) {
        if ((int16_t)get16(count_field) == 1) {
            guide[16] = frame[0];
            lib_copy(guide + 17, frame + 58, 6);
        }

        WITH_LOG(SnifGlob[24] == 1,
            const uint8_t *g = pETGuideGlob;
            int n = (int16_t)get16(g + 8);
            int sample = (int16_t)get16(g + 8 + 2 * n);
            log_write(3, tag, "I (%d) %s: T|once %d %d\n",
                      stamp, SC_TAG, n, sample);
        );

        if ((int16_t)get16((uint8_t *)pETGuideGlob + 8) > 0) {
            uint8_t *node = ((calloc_fn)g_osi_funcs_p[OSI_CALLOC])(16, 1);
            if (node == NULL)
                return sc_smartconfig_restart(NULL);

            if (frame[48] == 136) {
                node[8] = 1;
                put16(node + 10, swap16(get16(frame + 72)));
            }

            lib_copy(node, (uint8_t *)pETGuideGlob + 17, 6);
            guide = pETGuideGlob;
            node[6] = guide[16];
            count = (int16_t)get16(guide + 8);
            uint8_t sample = (uint8_t)get16(guide + 8 + 2 * count);
            put32(node + 12, 0);
            node[7] = sample;

            uint8_t *old_tail = pCHListTral;
            pCHListTral = node;
            put32(old_tail + 12, (uint32_t)(uintptr_t)node);
            put16(guide + 8, 0);
            lib_set(ap + 26, 0, 8);

            WITH_LOG(SnifGlob[24] == 1,
                log_write(3, tag,
                          "I (%d) %s: save rssi:%d ,bssid:%02x:%02x:%02x:%02x:%02x:%02x\n",
                          stamp, SC_TAG, (int)(int8_t)node[6], MAC_ARGS(node));
            );

            if ((int8_t)node[6] >= -59 || SnifGlob[26] == 1)
                return touch_sync_end();

            guide = pETGuideGlob;
            if (guide[25] != 1) {
                guide[24] = channel;
                guide[25] = 1;
                WITH_LOG(SnifGlob[24] == 1,
                    log_write(3, tag, "I (%d) %s: iCh lock\n", stamp, SC_TAG);
                );
            }
            sc_channel_timer_cb(NULL);
        }
        return (uint32_t)(uintptr_t)lib_set(history, 0, 8);
    }

    if ((int16_t)get16(guide) <= 0)
        return (uint32_t)(uintptr_t)lib_set(history, 0, 8);

    lock_ap_channel(ap);
    stop_timer(TouchRestart_ht20_timer);
    ((restart_timer_set_fn)g_osi_funcs_p[OSI_TIMER_SET])(
        TouchRestart_ht20_timer, sc_smartconfig_restart, NULL);
    ((timer_arm_fn)g_osi_funcs_p[OSI_TIMER_ARM])(
        TouchRestart_ht20_timer, UINT32_C(1000) * g_ET_TimeOut, 0);
    stop_timer(Restart_delay_timer);
    ((timer_set_fn)g_osi_funcs_p[OSI_TIMER_SET])(
        Restart_delay_timer, restart_delay_cb, NULL);

    sc_restart_flag = 0;
    TOUCH_Init_glob();
    SnifGlob[25] = 1;
    put32(SnifGlob + 20, 0);

    WITH_LOG(1,
        log_write(3, tag, "I (%d) %s: TYPE: ESPTOUCH\n", stamp, SC_TAG);
    );
    WITH_LOG(get16(ap + 32) <= 573,
        log_write(3, tag, "I (%d) %s: The password is encrypted\n",
                  stamp, SC_TAG);
    );

    guide = pETGuideGlob;
    uint8_t *touch = pTouchGlob;
    count = (int16_t)get16(guide);
    uint16_t sample = get16(guide + 2 * count);
    put32(touch, 1);
    touch[8] = (uint8_t)sample;
    if (frame[48] == 136) {
        touch[28] = 1;
        put16(touch + 30, swap16(get16(frame + 72)));
    }
    touch[23] = 0;
    put16(guide, 0);
    touch[24] = ap[84];
    touch[25] = ap[46];

    WITH_LOG(SnifGlob[24] == 1,
        log_write(3, tag, "I (%d) %s: T|sniffer on ch:%d, snd_ch:%d\n",
                  stamp, SC_TAG, ap[84], ap[46]);
    );

    touch = pTouchGlob;
    for (unsigned i = 0; i < 6; ++i)
        touch[9 + i] = frame[58 + i];
    WITH_LOG(1,
        const uint8_t *mac = (const uint8_t *)pTouchGlob + 9;
        log_write(3, tag, "I (%d) %s: T|PHONE MAC:%02x:%02x:%02x:%02x:%02x:%02x\n",
                  stamp, SC_TAG, MAC_ARGS(mac));
    );

    touch = pTouchGlob;
    for (unsigned i = 0; i < 6; ++i)
        touch[15 + i] = frame[52 + i];
    WITH_LOG(1,
        const uint8_t *mac = (const uint8_t *)pTouchGlob + 15;
        log_write(3, tag, "I (%d) %s: T|AP MAC:%02x:%02x:%02x:%02x:%02x:%02x\n",
                  stamp, SC_TAG, MAC_ARGS(mac));
    );

    WITH_LOG(SnifGlob[24] == 1,
        const uint8_t *g = pTouchGlob;
        log_write(3, tag, "I (%d) %s: T|Head Len:%d\n", stamp, SC_TAG, g[8]);
    );

    touch = pTouchGlob;
    uint32_t state = get32(touch + 4);
    if (state == 0) {
        put16(touch + 116, touch[8]);
        put16(touch + 26, get16(touch + 24));
        WITH_LOG(1,
            const uint8_t *g = pTouchGlob;
            log_write(3, tag,
                      "I (%d) %s: Found channel on %d-%d. Start to get ssid and password...\n",
                      stamp, SC_TAG, g[24], g[25]);
        );

        ((event_post_fn)g_osi_funcs_p[OSI_EVENT_POST])(
            SC_EVENT, 1, NULL, 0, UINT32_MAX);
        WITH_LOG(SnifGlob[24] == 1,
            log_write(3, tag, "I (%d) %s: T|SYNC STATUS\n", stamp, SC_TAG);
        );
    } else if (state == 1) {
        put16(touch + 116, touch[8]);
    }

    lock_ap_channel(ap);
    return (uint32_t)(uintptr_t)lib_set(history, 0, 8);
}
