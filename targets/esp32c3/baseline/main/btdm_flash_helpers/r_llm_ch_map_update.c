/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile p_llm_env;
extern const uint8_t sdk_cfg_priv_opts[];

extern uint32_t r_lld_read_clock(void);
extern uint8_t *r_lld_ch_assess_data_get(void);
extern uint32_t r_co_nb_good_le_channels(uint8_t *map);
extern void r_lld_ch_map_set(uint8_t *map);
extern const uint8_t *r_sdk_config_get_opts(void);
extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern void r_ke_msg_send_basic(uint16_t id, uint16_t dest, uint16_t src);
extern void r_ke_timer_set(uint16_t id, uint16_t task, uint32_t delay);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_lld_per_adv_ch_map_update(uint8_t activity, uint8_t *map);

/* The original tail call passes the logger's a0 through unchanged. */
extern uint32_t r_ble_log_internal_hex(uintptr_t tag, uint32_t length,
                                     uint8_t *data);

/* These fields are naturally aligned in the pinned RV32 objects. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load_u16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t load_u32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline volatile uint8_t *activity_record(unsigned index)
{
    uint8_t *env = p_llm_env;
    uintptr_t table = load_u32(env + 8);
    return (volatile uint8_t *)(table + 68u * index);
}

uint32_t r_llm_ch_map_update(void)
{
    uint32_t now = r_lld_read_clock();
    uint8_t *env = p_llm_env;
    uint8_t *assessment = r_lld_ch_assess_data_get();
    const volatile uint8_t *assessment_env = p_llm_env;

    uint32_t reset_age = load_u16(sdk_cfg_priv_opts + 18);
    uint32_t restore_age = load_u16(sdk_cfg_priv_opts + 20);
    int score_limit = *(const volatile int8_t *)(sdk_cfg_priv_opts + 24);

    uint8_t *map = env + 29;
    volatile uint8_t *map_bytes = map;
    const volatile uint8_t *allowed = env + 24;
    volatile int8_t *scores = (volatile int8_t *)(assessment + 148);

    for (unsigned ch = 0; ch < 37; ++ch) {
        unsigned byte = ch >> 3;
        unsigned bit = 1u << (ch & 7u);

        if ((allowed[byte] & bit) == 0) {
            map_bytes[byte] = (uint8_t)(map_bytes[byte] & ~bit);
        } else if (assessment_env[217] != 0) {
            uint32_t age = (now - load_u32(assessment + 4u * ch))
                         & UINT32_C(0x0fffffff);

            if (age >= reset_age) {
                scores[ch] = 0;
                if (age > restore_age)
                    map_bytes[byte] = (uint8_t)(map_bytes[byte] | bit);
            } else if (scores[ch] <= score_limit) {
                map_bytes[byte] = (uint8_t)(map_bytes[byte] & ~bit);
            }
        }
    }

    uint32_t good = r_co_nb_good_le_channels(map);
    if (good <= 1u) {
        for (unsigned ch = 0; ch < 37; ++ch) {
            unsigned byte = ch >> 3;
            unsigned bit = 1u << (ch & 7u);

            if ((allowed[byte] & bit) != 0) {
                uint8_t current = map_bytes[byte];
                if ((current & bit) == 0) {
                    map_bytes[byte] = (uint8_t)(current | bit);
                    if (good == 1u)
                        break;
                    good = 1u;
                }
            }
        }
    }

    r_lld_ch_map_set(map);

    unsigned sent = 0;
    for (unsigned i = 0; ; ++i) {
        const volatile uint8_t *opts = r_sdk_config_get_opts();
        if (i >= opts[13])
            break;

        volatile uint8_t *record = activity_record(i);
        if (record[64] == 9 && record[40] == 0) {
            r_ke_msg_send_basic(2, (uint16_t)((i << 8) | 1u), 0);
            sent = 1;
        }

        record = activity_record(i);
        if (record[64] == 12) {
            const volatile uint8_t *ext = r_sdk_config_get_opts_ext();
            if (ext[24] == 0) {
                r_assert_err(0, "llm.c", 1332);  /* retail .LC0 */
            }
            r_lld_per_adv_ch_map_update((uint8_t)i, map);
        }
    }

    if (sent != 0) {
        uint32_t delay = 100u * load_u16(sdk_cfg_priv_opts + 16);
        r_ke_timer_set(4, 0, delay);
    } else {
        volatile uint8_t *current_env = p_llm_env;
        current_env[34] = 0;
    }

    return r_ble_log_internal_hex((uintptr_t)UINT32_C(0x40080174), 5, map);
}
