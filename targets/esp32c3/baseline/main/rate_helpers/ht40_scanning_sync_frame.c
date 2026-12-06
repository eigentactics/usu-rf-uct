/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ht40_state;
extern uint32_t ht40_filter;
extern uint32_t ht40_rssi_low;
extern uint32_t ht40_rssi_high;
extern uint32_t ht40_qos;
extern uint8_t ht40_sc_frame_cnt[64];
extern uint8_t SnifGlob[32];
extern uint8_t channel_timer[20];
extern uint32_t g_channel_timer_init;
extern void *SC_TAG;
extern void *g_config_data;
extern void *psni_info;
extern void **g_osi_funcs_p;
extern const uint8_t sc_fixed_offset[];
extern const uint8_t sc_sync_frame[];

extern uint32_t ht40_lock_channel(uint32_t, uint32_t);
extern void sc_set_state(uint32_t, uint32_t, uint32_t);
extern int esp_wifi_set_channel(uint8_t, int);
extern void sc_channel_timer_cb(void *);

typedef void (*log_write_fn)(unsigned int, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*timer_disarm_fn)(void *);
typedef uint16_t alias_u16 __attribute__((__may_alias__));

enum {
    OSI_TIMER_DISARM = 228 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4,
    CONFIG_LENGTH_OFFSET = 21,
    CONFIG_LOCK_CHANNEL = 4096 - 1482
};

static int signed_halfword(uint16_t value)
{
    return value < 0x8000u ? (int)value : (int)value - 0x10000;
}

static void log_channel(const char *format, uint32_t channel, int current)
{
    void **osi = g_osi_funcs_p;
    if (osi != 0) {
        log_write_fn write = (log_write_fn)osi[OSI_LOG_WRITE];
        if (write != 0) {
            const char *tag = SC_TAG;
            uint32_t timestamp = ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
            int logged_channel = current ? (int)SnifGlob[1] : (int)channel;
            write(3, tag, format, (int)timestamp,
                  (const char *)SC_TAG, logged_channel);
        }
    }
}

uint32_t ht40_scanning_sync_frame(uint32_t filter, uint32_t rssi,
                                  uint32_t frame_length, uint32_t channel)
{
    if (*(const unsigned char *)&ht40_state != 0)
        return UINT32_MAX;

    if (frame_length > 1050u + sc_fixed_offset[6] ||
        frame_length <= 128u + sc_fixed_offset[0])
        return UINT32_MAX;

    const uint32_t sync_length =
        (uint32_t)sc_sync_frame[0] | ((uint32_t)sc_sync_frame[1] << 8);
    uint32_t result = UINT32_MAX;
    unsigned int last_index = 0;
    unsigned int last_qos = 0;
    int matched = 0;
    int locked = 0;

    for (int qos = 1; qos >= 0; --qos) {
        for (int index = 3; index >= 0; --index) {
            if (frame_length != sync_length + sc_fixed_offset[2 * index] +
                                    2u * (unsigned int)qos)
                continue;

            last_index = (unsigned int)index;
            last_qos = (unsigned int)qos;
            result = 32u * last_qos + 8u * last_index;

            if (!matched) {
                if (channel == 0) {
                    log_channel("I (%d) %s: current_channel: %d\n", 0, 1);
                    channel = SnifGlob[1];
                }

                locked = (uint8_t)ht40_lock_channel(channel, filter) != 0;
                if (locked) {
                    sc_set_state(3, 1, channel);
                    ((unsigned char *)g_config_data)[CONFIG_LOCK_CHANNEL] =
                        (unsigned char)channel;
                    *(unsigned char *)psni_info = 1;

                    log_channel("I (%d) %s: mimo lock channel: %d\n",
                                channel, 0);

                    if (((unsigned char *)g_config_data)[CONFIG_LOCK_CHANNEL] != 0) {
                        ((timer_disarm_fn)g_osi_funcs_p[OSI_TIMER_DISARM])(
                            channel_timer);
                        *(unsigned char *)&g_channel_timer_init = 0;
                        esp_wifi_set_channel(
                            ((unsigned char *)g_config_data)[CONFIG_LOCK_CHANNEL],
                            0);
                        sc_channel_timer_cb(0);
                    }
                }
            }

            ++ht40_sc_frame_cnt[result];
            matched = 1;
        }
    }

    if (locked) {
        int high = signed_halfword((uint16_t)(rssi + 15u));
        int low = signed_halfword((uint16_t)(rssi - 15u));
        *(alias_u16 *)&ht40_rssi_high = (uint16_t)(high < 0 ? high : -1);
        *(alias_u16 *)&ht40_rssi_low = (uint16_t)(low < -128 ? -128 : low);
        *(unsigned char *)&ht40_filter = (unsigned char)filter;

        if (SnifGlob[24] == 1) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                log_write_fn write = (log_write_fn)osi[OSI_LOG_WRITE];
                if (write != 0) {
                    const char *tag = SC_TAG;
                    uint32_t timestamp =
                        ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                    int logged_high =
                        signed_halfword(*(const alias_u16 *)&ht40_rssi_high);
                    int logged_low =
                        signed_halfword(*(const alias_u16 *)&ht40_rssi_low);
                    write(3, tag, "I (%d) %s: filter:%x, rssi range:[%d, %d]\n",
                          (int)timestamp, (const char *)SC_TAG,
                          (unsigned int)filter, logged_low, logged_high);
                }
            }
        }

        ((unsigned char *)g_config_data)[CONFIG_LENGTH_OFFSET] =
            sc_fixed_offset[2u * last_index];
        *(unsigned char *)&ht40_qos = (unsigned char)(2u * last_qos);
    }

    return result;
}
