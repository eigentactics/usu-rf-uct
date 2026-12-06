/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_config_data;
extern uint32_t ht40_state;
extern uint32_t ht40_filter;
extern uint32_t ht40_qos;
extern uint32_t ht40_timestamp;
extern uint8_t ht40_sc_frame_cnt[64];
extern uint8_t SnifGlob[32];
extern const uint8_t sc_fixed_offset[];
extern void **g_osi_funcs_p;
extern void *SC_TAG;

extern uint32_t sc_start_frame(uint16_t);
extern uint32_t sc_group_frame(uint16_t);
extern uint32_t sc_get_group_index(uint16_t);
extern uint32_t sc_os_get_time_ms(void);

typedef void (*log_write_fn)(int, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);

uint32_t sc_ht40_get_qos_auth_group_info(uint32_t length, uint32_t filter,
                                        uint32_t unused)
{
    (void)unused;

    uint8_t *config = g_config_data;
    if (config[20] != 3 || *(uint8_t *)&ht40_state != 0)
        return 0;

    int max_sum = 0;
    int max_sum_pos = 0;
    int max_count = 0;
    int second_count = 0;
    int max_count_pos = 0;

    for (int block = 56; block >= 0; block -= 8) {
        int sum = 0;
        int count = 0;

        for (int pos = block; pos < block + 8; ++pos) {
            int frames = ht40_sc_frame_cnt[pos];
            if (frames == 0)
                continue;

            sum += frames;
            if (sum > max_sum) {
                max_sum = sum;
                max_sum_pos = pos;
            }

            ++count;
            if (count >= max_count) {
                second_count = max_count;
                max_count = count;
                max_count_pos = pos;
            }
        }
    }

    if (SnifGlob[24] == 1) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[83];
            if (log_write != 0) {
                const char *tag = SC_TAG;
                int time = (int)((log_timestamp_fn)osi[85])();
                log_write(3, tag,
                          "I (%d) %s: max_cont:%d, sec_cont:%d, max_count:%d, "
                          "max_cont_pos:%d, max_count_pos:%d\n",
                          time, (const char *)SC_TAG, max_count, second_count,
                          max_sum, max_sum_pos, max_count_pos);
            }
        }
    }

    if (second_count >= max_count || max_sum_pos != max_count_pos)
        return 0;

    int qos = max_sum_pos >> 5;
    uint8_t qos_offset = (uint8_t)(2 * qos);
    int auth = (max_sum_pos >> 3) & 3;

    *(uint8_t *)&ht40_qos = qos_offset;
    uint8_t fixed_offset = sc_fixed_offset[2 * auth];
    config = g_config_data;
    config[21] = fixed_offset;

    uint32_t adjusted_length = length - (uint32_t)(fixed_offset + qos_offset);
    uint16_t frame_length = (uint16_t)adjusted_length;
    if (sc_start_frame(frame_length) == 0 && sc_group_frame(frame_length) == 0)
        return 0;

    uint32_t group = sc_get_group_index(frame_length);
    config = g_config_data;
    config[27] = 50;
    config[22] = (uint8_t)group;
    config[23] = (uint8_t)group;

    ht40_timestamp = sc_os_get_time_ms();
    *(uint8_t *)&ht40_state = 5;

    config = g_config_data;
    uint8_t log_enabled = SnifGlob[24];
    config[2797] = (uint8_t)auth;
    *(uint8_t *)&ht40_filter = (uint8_t)filter;

    if (log_enabled == 1) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[83];
            if (log_write != 0) {
                const char *tag = SC_TAG;
                int time = (int)((log_timestamp_fn)osi[85])();
                config = g_config_data;
                log_write(3, tag,
                          "I (%d) %s: len:%d, qos:%d, auth:%d, group:%d, offset:%d\n",
                          time, (const char *)SC_TAG, (int32_t)adjusted_length,
                          qos, auth, (int32_t)group, (int)config[21]);
            }
        }
    }

    return 0;
}
