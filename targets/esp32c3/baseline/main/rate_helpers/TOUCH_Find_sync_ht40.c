/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t SnifGlob[32];
extern uint8_t channel_timer[20];
extern uint8_t TouchRestart_ht40_timer[20];
extern uint32_t g_channel_timer_init;
extern uint32_t g_sync_len_min;
extern uint32_t g_sync_min;
extern uint32_t g_ET_TimeOut;
extern void *pETGuideGlob;
extern void *pTouchGlob;
extern void *SC_TAG;
extern void *SC_EVENT;
extern void **g_osi_funcs_p;

extern void TOUCH_Init_glob(void);
extern void sc_smartconfig_restart(void *);
extern int esp_wifi_set_channel(uint8_t, int);
extern void *touch_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static inline uint16_t load16(const void *p)
{
    return *(const volatile u16_alias *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const volatile u32_alias *)p;
}

static inline void store16(void *p, uint16_t value)
{
    *(volatile u16_alias *)p = value;
}

static inline void store32(void *p, uint32_t value)
{
    *(volatile u32_alias *)p = value;
}

static void clear_lengths(uint8_t *guide, unsigned count)
{
    for (unsigned i = 0; i < count; ++i)
        store16(guide + 32 + 4 * i, 0);
}

static inline void **osi_table(void)
{
    return *(void **volatile *)&g_osi_funcs_p;
}

typedef void (*timer_op)(void *);
typedef void (*timer_setfn)(void *, void (*)(void *), void *);
typedef void (*timer_arm)(void *, uint32_t, int);
typedef int (*event_post)(void *, int32_t, const void *, size_t, uint32_t);
typedef void (*log_write)(int, const void *, const char *, ...);
typedef uint32_t (*log_timestamp)(void);

static void reset_timer(void *timer)
{
    ((timer_op)osi_table()[57])(timer);
    ((timer_op)osi_table()[58])(timer);
}

enum log_kind {
    LOG_TYPE,
    LOG_ENCRYPTED,
    LOG_SNIFFER,
    LOG_RSSI,
    LOG_FOUND
};

static void write_log(void **table, enum log_kind kind)
{
    static const char type_fmt[] = "I (%d) %s: TYPE: ESPTOUCH\n";
    static const char encrypted_fmt[] = "I (%d) %s: The password is encrypted\n";
    static const char sniffer_fmt[] = "I (%d) %s: F|sniffer on ch:%d,width:%d\n";
    static const char rssi_fmt[] = "I (%d) %s: F|rssi:%d, ch:%d\n\rF|head:%d\n";
    static const char found_fmt[] =
        "I (%d) %s: Found channel on %d-%d. Start to get ssid and password...\n";

    if (table == NULL)
        return;

    log_write write = (log_write)table[83];
    if (write == NULL)
        return;

    void *tag = SC_TAG;
    uint32_t stamp = ((log_timestamp)table[85])();
    void *message_tag = SC_TAG;

    if (kind == LOG_TYPE) {
        write(3, tag, type_fmt, stamp, message_tag);
    } else if (kind == LOG_ENCRYPTED) {
        write(3, tag, encrypted_fmt, stamp, message_tag);
    } else {
        const uint8_t *touch = pTouchGlob;
        if (kind == LOG_RSSI) {
            unsigned head = load16(touch + 116);
            int channel = touch[26];
            int rssi = (int16_t)load16(touch + 114);
            write(3, tag, rssi_fmt, stamp, message_tag, rssi, channel, head);
        } else {
            int width = touch[27];
            int channel = touch[26];
            write(3, tag, kind == LOG_SNIFFER ? sniffer_fmt : found_fmt,
                  stamp, message_tag, channel, width);
        }
    }
}

static inline int sync_pattern(int value)
{
    uint16_t masked = (uint16_t)value & 0xfffbu;
    return masked == 2u || masked == 0xfffau;
}

/*
 * Some exits leave an address in a0 rather than a status code. The entry
 * shim supplies the base of the original RV32 frame for those return values.
 */
static uint32_t touch_find_sync_ht40_impl(uint32_t, uint32_t)
    __asm__("touch_find_sync_ht40_impl")
    __attribute__((used, noinline, noclone));

static uint32_t touch_find_sync_ht40_impl(uint32_t input, uint32_t frame)
{
    const uint8_t *packet = (const uint8_t *)(uintptr_t)input;
    uint8_t channel = SnifGlob[1];
    uint8_t *guide = pETGuideGlob;

    if (guide[28] != channel) {
        clear_lengths(guide, 13);
        guide[28] = channel;
    }

    unsigned length = load32(packet + 44) & 0xfffu;
    if (length > 640u || length < load16(&g_sync_len_min))
        return input;

    for (unsigned i = 0; i < 13; ++i) {
        if ((int16_t)load16(guide + 32 + 4 * i) == (int)length)
            return length;
    }

    int delta[3];
    int rssi[3];
    unsigned matches = 0;
    uint32_t result = input;

    for (unsigned i = 0; i < 13; ++i) {
        uint8_t *entry = guide + 32 + 4 * i;
        uint16_t difference = (uint16_t)(length - load16(entry));
        result = (uint16_t)(difference + 3u);
        if (result > 6u)
            continue;

        rssi[matches] = (int16_t)load16(entry + 2);
        delta[matches] = (int16_t)difference;
        ++matches;
        result = frame + 32u + 2u * matches;
        if (matches != 3)
            continue;

        int sum = delta[0] + delta[1] + delta[2];
        int product = delta[0] * delta[1] * delta[2];
        result = (uint32_t)(int32_t)(int16_t)product;
        if (!sync_pattern(sum)) {
            matches = 2;
            continue;
        }
        if (((uint16_t)product & 0xfffbu) != 2u) {
            /* The second product test runs on the masked value, which stays in a0. */
            result &= ~4u;
            if (result != 0xfffffffau) {
                matches = 2;
                continue;
            }
        }

        unsigned positives = (delta[0] > 0) + (delta[1] > 0) + (delta[2] > 0);
        int current_rssi = (int8_t)packet[0];
        for (unsigned j = 0; j < 3; ++j) {
            if ((unsigned)(rssi[j] - current_rssi + 20) > 40u) {
                clear_lengths(guide, i);
                return frame + 16u + 2u * j;
            }
        }

        result = frame + 22u;
        unsigned minimum = load16(&g_sync_min);
        uint16_t count = (uint16_t)(load16(guide + 84) + 1u);
        store16(guide + 84, count);
        store16(guide + 84 + 2u * count,
                (uint16_t)(length - minimum - positives));

        count = load16(guide + 84);
        uint8_t *slot = guide + (ptrdiff_t)count - 1;
        slot[29] = channel;
        slot[90] = (uint8_t)((rssi[0] + rssi[1] + rssi[2]) / 3);

        if (count <= 1) {
            clear_lengths(pETGuideGlob, 13);
            return result;
        }

        if (load16(guide + 86) != load16(guide + 88) &&
            guide[29] != guide[30]) {
            store16(guide + 84, 0);
            return result;
        }

        reset_timer(channel_timer);
        *(volatile uint8_t *)&g_channel_timer_init = 0;
        TOUCH_Init_glob();
        SnifGlob[25] = 1;
        void **table = osi_table();
        store32(SnifGlob + 20, 0);
        write_log(table, LOG_TYPE);

        if ((load32(packet + 44) & 0xfffu) <= 573u)
            write_log(osi_table(), LOG_ENCRYPTED);

        uint8_t *touch = pTouchGlob;
        store32(touch + 4, 1);
        guide = pETGuideGlob;
        int average = ((int8_t)guide[90] + (int8_t)guide[91]) / 2;
        store16(touch + 114, (uint16_t)average);
        count = load16(guide + 84);
        store16(touch + 116, load16(guide + 84 + 2u * count));

        uint8_t primary = touch[24];
        if (primary != 0) {
            touch[26] = primary;
            touch[27] = touch[25];
        } else {
            touch[26] = channel;
            touch[27] = 0;
        }

        reset_timer(TouchRestart_ht40_timer);
        ((timer_setfn)osi_table()[59])(TouchRestart_ht40_timer,
                                      sc_smartconfig_restart, NULL);
        uint32_t timeout = g_ET_TimeOut * 1000u;
        ((timer_arm)osi_table()[56])(TouchRestart_ht40_timer, timeout, 0);

        if (SnifGlob[24] == 1) {
            write_log(osi_table(), LOG_SNIFFER);
            write_log(osi_table(), LOG_RSSI);
        }
        write_log(osi_table(), LOG_FOUND);

        ((event_post)osi_table()[45])(SC_EVENT, 1, NULL, 0, UINT32_MAX);
        touch_memset((uint8_t *)pETGuideGlob + 84, 0, 6);
        reset_timer(channel_timer);
        touch = pTouchGlob;
        *(volatile uint8_t *)&g_channel_timer_init = 0;
        result = (uint32_t)esp_wifi_set_channel(touch[26], touch[27]);
        clear_lengths(pETGuideGlob, 13);
        return result;
    }

    for (unsigned i = 0; i < 12; ++i)
        store16(guide + 32 + 4 * i, load16(guide + 36 + 4 * i));
    for (unsigned i = 0; i < 12; ++i)
        store16(guide + 34 + 4 * i, load16(guide + 38 + 4 * i));
    store16(guide + 80, (uint16_t)length);
    store16(guide + 82, (uint16_t)(int8_t)packet[0]);
    return result;
}

__attribute__((naked))
uint32_t TOUCH_Find_sync_ht40(uint32_t input __attribute__((unused)))
{
    __asm__(
        "addi a1, sp, -80\n\t"
        "tail touch_find_sync_ht40_impl\n\t"
    );
}
