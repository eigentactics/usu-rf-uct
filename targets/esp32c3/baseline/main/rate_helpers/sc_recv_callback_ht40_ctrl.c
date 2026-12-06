/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lock_type[8];
extern uint8_t SnifGlob[32];
extern uint8_t restart_ht40_timer[20];
extern uint32_t g_touch_timeout;
extern uint32_t ht40_state;
extern uint32_t ht40_filter;
extern uint32_t ht40_rssi_low;
extern uint32_t ht40_rssi_high;
extern uint32_t ht40_qos;
extern uint32_t ht40_timestamp;
extern void *g_config_data;
extern void *SC_EVENT;
extern void *SC_TAG;
extern void **g_osi_funcs_p;

extern uint32_t sc_os_get_time_ms(void);
extern int32_t ht40_scanning_sync_frame(uint32_t, uint32_t, uint32_t, uint32_t);
extern void sc_ht40_get_qos_auth_group_info(uint32_t, uint32_t);
extern void sc_smartconfig_restart(void *);
extern uint32_t sc_data_frame(uint32_t);
extern uint32_t sc_get_data_index(uint32_t);
extern uint32_t sc_start_frame(uint32_t);
extern uint32_t sc_group_frame(uint32_t);
extern uint32_t sc_get_group_index(uint32_t);
extern uint32_t sc_pkg_cmp(void *, uint32_t, uint32_t, uint32_t, uint32_t);
extern void sc_pkg_save(void *, uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t sc_recv_completed(uint32_t);
extern int32_t sc_get_ssid_passwd(uint32_t);
extern void sc_set_state(uint32_t, uint32_t, uint32_t);

typedef void (*log_write_fn)(uint32_t, const void *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*timer_disarm_fn)(void *);
typedef void (*timer_setfn_fn)(void *, void (*)(void *), void *);
typedef void (*timer_arm_fn)(void *, uint32_t, uint32_t);
typedef int32_t (*event_post_fn)(void *, int32_t, const void *, uint32_t,
                                 uint32_t);

#define HT40_LOG(enabled, level, format, ...)                              \
    do {                                                                  \
        if (enabled) {                                                    \
            void **log_osi = g_osi_funcs_p;                                \
            if (log_osi != 0) {                                           \
                log_write_fn log_write = (log_write_fn)log_osi[83];        \
                if (log_write != 0) {                                     \
                    const void *log_tag = SC_TAG;                         \
                    uint32_t log_ms = ((log_timestamp_fn)log_osi[85])();    \
                    log_write((level), log_tag, (format),                 \
                              (int)log_ms, __VA_ARGS__);                   \
                }                                                        \
            }                                                            \
        }                                                                \
    } while (0)

static uint16_t read_le16(const void *address)
{
    const uint8_t *p = address;
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t read_le32(const void *address)
{
    const uint8_t *p = address;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void write_le32(void *address, uint32_t value)
{
    uint8_t *p = address;
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static uint8_t low_byte(const uint32_t *p)
{
    return *(const uint8_t *)p;
}

static uint8_t *package_at(uint8_t *config, uint32_t index)
{
    return config + 1288u + 4u * index;
}

uint32_t sc_recv_callback_ht40_ctrl(uint32_t filter, uint32_t rssi,
                                   uint32_t frame_length, uint32_t arg3)
{
    uint32_t now = sc_os_get_time_ms();

    if (read_le32(lock_type) == 0 && read_le32(lock_type + 4) != 1) {
        HT40_LOG(SnifGlob[24] == 1, 2,
                 "W (%d) %s: drop HT40 pkt\n", (const char *)SC_TAG);
        return 0;
    }

    if (frame_length <= 24)
        return 0;

    uint16_t length = (uint16_t)(frame_length - 24u);
    if (ht40_scanning_sync_frame(filter, rssi, length, arg3) >= 0) {
        sc_ht40_get_qos_auth_group_info(length, filter);
        if (low_byte(&ht40_state) == 5) {
            write_le32(SnifGlob + 20, 3);
            SnifGlob[25] = 1;

            HT40_LOG(1, 3, "I (%d) %s: TYPE: ESPTOUCH_V2\n",
                     (const char *)SC_TAG);

            ((timer_disarm_fn)g_osi_funcs_p[57])(restart_ht40_timer);
            ((timer_setfn_fn)g_osi_funcs_p[59])(restart_ht40_timer,
                                               sc_smartconfig_restart, 0);
            ((timer_arm_fn)g_osi_funcs_p[56])(
                restart_ht40_timer, 1000u * low_byte(&g_touch_timeout), 0);
            ((event_post_fn)g_osi_funcs_p[45])(SC_EVENT, 1, 0, 0, UINT32_MAX);
            write_le32(lock_type + 4, 1);
        }
        return 5;
    }

    if (low_byte(&ht40_state) != 5)
        return 0;

    if ((int32_t)rssi <= (int16_t)read_le16(&ht40_rssi_low) &&
        (int16_t)rssi >= (int16_t)read_le16(&ht40_rssi_high)) {
        HT40_LOG(SnifGlob[24] == 1, 3,
                 "I (%d) %s: rssi out range\n", (const char *)SC_TAG);
        return 0;
    }

    if (filter != low_byte(&ht40_filter)) {
        HT40_LOG(SnifGlob[24] == 1, 3,
                 "I (%d) %s: filter: %d, ht40_filter: %d\n",
                 (const char *)SC_TAG, (int)filter,
                 (int)low_byte(&ht40_filter));
        return 0;
    }

    uint8_t *config = g_config_data;
    unsigned overhead = low_byte(&ht40_qos) + config[21];
    if (length <= overhead) {
        HT40_LOG(SnifGlob[24] == 1, 3,
                 "I (%d) %s: invalid length\n", (const char *)SC_TAG);
        return 0;
    }
    length = (uint16_t)(length - overhead);

    if (!sc_data_frame(length)) {
        if (!sc_start_frame(length) && !sc_group_frame(length))
            return 0;

        uint32_t group = sc_get_group_index(length);
        if (group != 0) {
            unsigned current_group = ((uint8_t *)g_config_data)[22];
            if (group != current_group && group != current_group + 8u)
                return 0;
        }

        config = g_config_data;
        config[27] = 50;
        unsigned previous = config[23];
        config[22] = (uint8_t)group;
        if (previous + 1u == group)
            ++package_at(config, previous)[2];
        config[23] = (uint8_t)group;

        HT40_LOG(SnifGlob[24] == 1, 3, "I (%d) %s: mimo %d/0 %d\n",
                 (const char *)SC_TAG, (int)group, (int)length);

        ht40_timestamp = now;
        return 3;
    }

    uint32_t data_index = sc_get_data_index(length);
    uint32_t elapsed = now - ht40_timestamp;
    config = g_config_data;
    unsigned group_base = config[22];
    if (elapsed > 400u)
        return 0;

    unsigned previous = config[23];
    uint16_t index = (uint16_t)(group_base + data_index);
    int logging = SnifGlob[24] == 1;

    if (index == previous &&
        read_le16(package_at(config, index)) != length) {
        HT40_LOG(logging, 3,
                 "I (%d) %s: drop: len diff. prev:%x, cur:%x\n\n",
                 (const char *)SC_TAG,
                 (unsigned)read_le16(package_at(g_config_data, index)),
                 (unsigned)length);
        --package_at(g_config_data, index)[2];
        return 0;
    }

    if (index < previous || index > previous + 4u) {
        HT40_LOG(logging, 3, "I (%d) %s: drop: prev:%d, cur:%d\n\n",
                 (const char *)SC_TAG,
                 (int)((uint8_t *)g_config_data)[23], (int)index);
        return 0;
    }

    uint8_t index_byte = (uint8_t)index;
    uint8_t score = (uint8_t)(config[27] + previous + 1u - index_byte);
    config[27] = score;

    HT40_LOG(logging, 3, "I (%d) %s: mimo, %d/%d [%d] %d\n",
             (const char *)SC_TAG, (int)(((uint8_t *)g_config_data)[22] >> 3),
             (int)data_index, (int)score, (int)length);

    uint32_t different =
        sc_pkg_cmp(package_at(g_config_data, index), 0, 0, 1, length);

    config = g_config_data;
    uint8_t *package = package_at(config, index);
    if (package[2] < score) {
        package[2] = score;
        if (different != 0) {
            config[26] = 1;
            sc_pkg_save(package, 0, 0, 1, length);
        }
    } else if (package[2] == score) {
        package[2] = (uint8_t)(different != 0 ? score - 1 : score + 1);
    }

    config = g_config_data;
    uint8_t maximum = config[24];
    config[23] = index_byte;
    config[24] = maximum < index_byte ? index_byte : maximum;

    if (config[26] != 0 && sc_recv_completed(1) != 0) {
        ((uint8_t *)g_config_data)[26] = 0;
        if (sc_get_ssid_passwd(1) == 0) {
            sc_set_state(7, 1, arg3);
            return 6;
        }
    }

    ht40_timestamp = now;
    return 4;
}
