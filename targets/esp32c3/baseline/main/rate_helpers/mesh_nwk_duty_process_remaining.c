/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_mesh_ps_duty[16];
extern void **g_osi_funcs_p;

extern uint32_t mesh_nwk_duty_check_duration_expire(uint32_t, uint32_t,
                                                   uint32_t);
extern void mesh_nwk_duty_clr_remaining(void);
extern const char *dutytype2str(uint32_t);
extern void esp_mesh_ps_duty_cycle_set_process(uint32_t, uint32_t, uint32_t,
                                               uint32_t, void *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int64_t __moddi3(int64_t, int64_t);
extern int64_t __divdi3(int64_t, int64_t);

static uint32_t load_le32(const volatile uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

/*
 * The supplied prototype names only a0, but the retail entry also consumes
 * a1 (an optional record pointer) and a2 (association-response flags).
 * Define the retail symbol with all three register inputs. A caller using
 * only the one-argument C prototype does not establish a1 or a2.
 */
uint32_t mesh_nwk_duty_process_remaining(void *);
uint32_t mesh_nwk_duty_process_remaining_abi(void *, const void *, uint32_t)
    __asm__("mesh_nwk_duty_process_remaining");

uint32_t mesh_nwk_duty_process_remaining_abi(void *record,
                                             const void *source,
                                             uint32_t assoc_flags)
{
    volatile uint8_t *p = record;
    const uint8_t *source_bytes = source;
    uint32_t duration = load_le32(p + 2);
    uint32_t timestamp_lo = load_le32(p + 7);
    uint32_t timestamp_hi = load_le32(p + 11);
    int64_t timestamp =
        (int64_t)(((uint64_t)timestamp_hi << 32) | timestamp_lo);
    const int64_t minute_us = INT64_C(60000000);
    unsigned reason;

    if (source == 0 && (esp_mesh_ps_duty[0] & 0x80u)) {
        reason = 1;
    } else if (p[0] == 0) {
        reason = 2;
    } else if (mesh_nwk_duty_check_duration_expire(duration, timestamp_lo,
                                                    timestamp_hi) != 0) {
        reason = 3;
    } else {
        typedef uint64_t (*clock_fn)(void);
        clock_fn get_time = (clock_fn)g_osi_funcs_p[66];
        uint64_t now = get_time();
        uint64_t budget = (uint64_t)((int64_t)(int32_t)duration * minute_us);
        int64_t remaining =
            (int64_t)(budget - (now - (uint64_t)timestamp));
        int64_t rem = __moddi3(remaining, minute_us);
        uint32_t minutes = (uint32_t)__divdi3(remaining, minute_us);
        minutes += rem > INT64_C(30000000);

        p[3] = (uint8_t)(minutes >> 8);
        p[4] = (uint8_t)(minutes >> 16);
        p[5] = (uint8_t)(minutes >> 24);
        unsigned duty_for_log = p[1];
        p[2] = (uint8_t)minutes;

        int64_t remaining_ms = __divdi3(remaining, 1000);
        int64_t timestamp_ms = __divdi3(timestamp, 1000);
        wifi_log(1, 0x10000, 2,
                 "(remain)process, remain_duration_mins:%d, nwk_duty:%d, "
                 "duration_mins:%d, timestamp:%lld ms, remain_us:%lld ms",
                 (int32_t)minutes, (int)duty_for_log, (int32_t)duration,
                 (long long)timestamp_ms, (long long)remaining_ms);

        minutes = load_le32(p + 2);
        if (minutes != 0) {
            _Alignas(4) uint8_t update[16] = {0};

            update[3] = (uint8_t)minutes;
            update[4] = (uint8_t)(minutes >> 8);
            update[5] = (uint8_t)(minutes >> 16);
            update[6] = (uint8_t)(minutes >> 24);
            unsigned duty = p[1];
            update[2] = (uint8_t)duty;
            update[15] = p[6];
            update[13] = source_bytes ? source_bytes[13] : esp_mesh_ps_duty[13];

            const char *type = dutytype2str(esp_mesh_ps_duty[0]);
            uint32_t logged_minutes = load_le32(p + 2);
            unsigned rule = p[6];

            wifi_log(1, 0x10000, 2,
                     "(remain)master, nwk_duty:%d, type:%s, update:%d, "
                     "new duration_mins:%d, rule:%d%s",
                     (int)duty, type, (int)update[13], (int32_t)logged_minutes,
                     (int)rule, assoc_flags ? "(from assoc response)" : "");

            if (source_bytes)
                esp_mesh_ps_duty[13] = update[13];

            esp_mesh_ps_duty_cycle_set_process(0, 1, 0,
                                               (assoc_flags << 16) | 0x100u,
                                               update);
            return 0;
        }

        reason = 4;
    }

    mesh_nwk_duty_clr_remaining();
    wifi_log(1, 0x10000, 2, "(remain)clear, %s, nwk_clear_reason:%d",
             source ? "income check" : "auto-expire", (int)reason);

    /*
     * The retail code addresses these bytes relative to esp_mesh_ps_duty,
     * beyond the declared 16-byte object. Preserve the two machine stores
     * without forming out-of-bounds C array accesses.
     */
    __asm__ volatile ("sb %1, 26(%0)\n\t"
                      "sb %2, 25(%0)"
                      :
                      : "r"(esp_mesh_ps_duty),
                        "r"(source ? 2u : 3u), "r"(reason)
                      : "memory");
    return 1;
}
