/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_w51_is_roots_found_13;
extern uint8_t mesh_w51_roots_found_time_12[8];
extern uint32_t mesh_w51_max_ie_len_11;
extern uint32_t s_mesh_conflict_roots;
extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t s_mesh_roots_ie_life[32];
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_root_conflicts_allowed(void);
extern uint32_t mesh_get_vnd_roots_len(uint32_t);
extern void _mesh_check_window_close_expire(uint32_t, uint32_t);
extern void _mesh_set_flag_roots_found(uint32_t);
extern void wifi_mesh_event_post(uint32_t, void *, uint32_t);
extern void mesh_free(void *, const char *, unsigned);
extern void wifi_vnd_ext_mesh_roots_free_part(uint32_t)
    __asm__("_wifi_vnd_ext_mesh_roots_free.part.0");
extern void esp_mesh_map_change_beacon_interval(uint32_t);
extern void _mesh_timer_process_announce(uint32_t *);
extern void _mesh_timer_process_yield(uint32_t *);
extern void _mesh_timer_process_fixed(uint32_t *);
extern void _mesh_timer_process_gone(uint32_t *);
extern void _mesh_timer_process_conflict_root(uint32_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint64_t (*mesh_clock_fn)(void);

static uint64_t mesh_clock_now(void)
{
    return ((mesh_clock_fn)g_osi_funcs_p[66])();
}

uint32_t esp_mesh_get_vnd_roots_len(void *beacon, void *unused1,
                                   void *unused2, void *unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    uint32_t allowed = esp_mesh_is_root_conflicts_allowed();
    if (allowed != 0)
        return 0;

    uint32_t event_data[3] = {0, 0, 0};
    uint32_t len = mesh_get_vnd_roots_len(allowed);
    uint32_t timer_len = len;
    _mesh_check_window_close_expire(0, len);
    _mesh_check_window_close_expire(1, len);

    volatile alias_u32 *const found_time =
        (volatile alias_u32 *)(void *)mesh_w51_roots_found_time_12;

    if (len == 0) {
        if (mesh_w51_is_roots_found_13 != 0) {
            uint64_t first = mesh_clock_now();
            uint32_t first_hi = (uint32_t)(first >> 32);
            uint32_t saved_hi = found_time[1];
            int earlier = (int32_t)first_hi < (int32_t)saved_hi ||
                (first_hi == saved_hi && (uint32_t)first < found_time[0]);

            uint64_t second = mesh_clock_now();
            uint32_t saved_lo = found_time[0];
            saved_hi = found_time[1];
            uint32_t lo = (uint32_t)second;
            uint32_t hi = (uint32_t)(second >> 32);
            uint32_t borrow = lo < saved_lo;

            lo -= saved_lo;
            /* The earlier-time path is now + hi:~lo + 1 in retail: it adds the
             * saved high word plus the carry out of ~lo + 1 (2^32 - lo). */
            hi = (earlier ? hi + saved_hi + 1u : hi - saved_hi) - borrow;
            event_data[0] = (hi << 12) | (lo >> 20);

            uint32_t max_len = mesh_w51_max_ie_len_11;
            uintptr_t roots = s_mesh_conflict_roots;
            int count = roots != 0 ? *(const uint8_t *)roots : 0;
            wifi_log(1, 0x200000, 2,
                     "%d<beacon>len:%d, max_ie_len:%d, conflict_roots>num:%d",
                     0x9b8, 0, (int32_t)max_len, count);
            wifi_mesh_event_post(60, event_data, 12);

            mesh_w51_is_roots_found_13 = 0;
            mesh_w51_max_ie_len_11 = 0;
            _mesh_set_flag_roots_found(0);
            (void)mesh_clock_now();
        }

        uintptr_t roots = s_mesh_conflict_roots;
        if (roots != 0) {
            mesh_free((void *)roots, "esp_mesh_get_vnd_roots_len", 0x9c5);
            s_mesh_conflict_roots = 0;
        }
        wifi_vnd_ext_mesh_roots_free_part(1);
        return 0;
    }

    if (beacon == 0)
        return len;

    if (mesh_w51_is_roots_found_13 == 0) {
        mesh_w51_is_roots_found_13 = 1;
        uint64_t now = mesh_clock_now();
        found_time[0] = (uint32_t)now;
        found_time[1] = (uint32_t)(now >> 32);

        uint32_t max_len = mesh_w51_max_ie_len_11;
        if ((int32_t)max_len < (int32_t)len)
            max_len = len;
        mesh_w51_max_ie_len_11 = max_len;

        wifi_log(1, 0x200000, 2,
                 "%d<beacon>len:%d, max_ie_len:%d, now:%llu",
                 0x9d5, (int32_t)len, (int32_t)max_len,
                 (unsigned long long)((int64_t)now >> 10));

        const uint8_t *vnd = wifi_vnd_ext_mesh_roots;
        const uint8_t *life = s_mesh_roots_ie_life;
        wifi_log(1, 0x200000, 2,
                 "%d[used:%d,%d,%d,%d], count<announce:%d, yield:%d, "
                 "fixed:%d, gone:%d>, expire[fixed:%d, gone:%d]",
                 0x9d7, vnd[0] & 1, vnd[8] & 1, vnd[16] & 1,
                 vnd[24] & 1, vnd[1], vnd[9], vnd[17], vnd[25],
                 life[0], life[16]);
    }

    esp_mesh_map_change_beacon_interval(300);
    _mesh_timer_process_announce(&timer_len);
    _mesh_timer_process_yield(&timer_len);
    _mesh_timer_process_fixed(&timer_len);
    _mesh_timer_process_gone(&timer_len);
    _mesh_timer_process_conflict_root(&timer_len);
    _mesh_set_flag_roots_found(1);
    return timer_len;
}
