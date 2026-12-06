/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern unsigned char *volatile llc_env[];
extern const volatile unsigned char co_rate_to_phy[];
extern const volatile unsigned char sdk_cfg_priv_opts[];

extern const volatile unsigned char *r_sdk_config_get_opts(void);
extern const volatile unsigned char *r_sdk_config_get_opts_ext(void);
extern unsigned char *r_ke_malloc(uint32_t size, uint32_t heap);
extern void r_ke_state_set(uint32_t task, uint32_t state);
extern void r_co_list_init(void *list);
extern const void *r_llm_le_features_get_hack(void);
extern uint32_t r_lld_con_start_eco(uint32_t link, void *params);
extern void r_llc_le_ping_set(uint32_t link, uint32_t timeout);
extern void r_phy_upd_proc_start(uint32_t link);
extern void r_dl_upd_proc_start(uint32_t link);
extern void r_assert_param(uint32_t link, const void *value,
                           const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);

/* Keep these copies as external calls even with memcpy builtins enabled. */
extern void *llc_external_copy(void *, const void *, size_t) __asm__("memcpy");

/* The listing references .LC0 but does not include its string contents. */
#ifndef LLC_START_ASSERT_FILE
#define LLC_START_ASSERT_FILE "llc.c"
#endif

typedef uint16_t llc_u16 __attribute__((__may_alias__));
typedef uint32_t llc_u32 __attribute__((__may_alias__));

#define BYTE(p, n) (*(volatile unsigned char *)((p) + (n)))
#define HALF(p, n) (*(volatile llc_u16 *)((p) + (n)))
#define WORD(p, n) (*(volatile llc_u32 *)((p) + (n)))

uint32_t r_llc_start(uint32_t link, const void *start_params,
                     const void *initial_data)
{
    const volatile unsigned char *in = start_params;
    unsigned char *env;
    uint32_t status;

    if (link >= r_sdk_config_get_opts()[13])
        return 9;

    env = llc_env[link];
    if (env != NULL) {
        r_assert_param(link, env, LLC_START_ASSERT_FILE, 292);
        status = 255;
    } else {
        env = r_ke_malloc(76, 0);
        llc_env[link] = env;

        if (env == NULL) {
            status = 7;
        } else {
            _Alignas(4) unsigned char driver[40];
            uint8_t flags, rate, phy, role;
            uint16_t time, length;
            unsigned char *current;
            const void *features;

            r_ke_state_set((link << 8) | 1u, 0);
            r_co_list_init(env + 40);

            flags = BYTE(env, 68);
            BYTE(env, 69) = 0;
            HALF(env, 70) = 0;
            BYTE(env, 68) = flags & 0xf0u;

            HALF(env, 14) = HALF(in, 10);
            length = HALF(in, 12);
            HALF(env, 66) = 0;
            BYTE(env, 73) = 0;
            HALF(env, 16) = length;
            HALF(env, 18) = HALF(in, 14);
            llc_external_copy(env + 8,
                              (const unsigned char *)start_params + 16, 5);

            features = r_llm_le_features_get_hack();
            llc_external_copy(env + 48, features, 8);

            if (link < r_sdk_config_get_opts()[13]) {
                current = llc_env[link];
                if (current != NULL)
                    BYTE(current, 48) = BYTE(current, 48) & 0xfbu;
            }

            HALF(env, 20) = 27;
            rate = BYTE(in, 36);
            phy = co_rate_to_phy[rate];
            time = phy == 3 ? 2704 : 328;
            HALF(env, 24) = time;
            HALF(env, 26) = time;
            HALF(env, 30) = 519;
            HALF(env, 22) = 27;
            BYTE(env, 28) = phy;
            BYTE(env, 29) = phy;
            llc_external_copy(env + 32, initial_data, 8);

            if (phy == 3) {
                length = HALF(env, 34);
                HALF(env, 34) = length < 2704 ? 2704 : length;
            }

            role = BYTE(in, 37);
            length = HALF(env, 66);
            WORD(env, 0) = 0;
            HALF(env, 66) = (length & 0xfffeu) | (role == 0);
            {
                uint32_t first = WORD(in, 0);
                WORD(env, 4) = 0;
                BYTE(driver, 36) = role;
                WORD(driver, 0) = first;
            }
            HALF(driver, 4) = HALF(in, 4);
            BYTE(driver, 6) = BYTE(in, 6);
            BYTE(driver, 7) = BYTE(in, 7);
            WORD(driver, 8) = WORD(in, 8);
            WORD(driver, 12) = WORD(in, 12);
            WORD(driver, 16) = WORD(in, 16);
            BYTE(driver, 20) = BYTE(in, 20);
            BYTE(driver, 21) = BYTE(in, 21);
            BYTE(driver, 22) = BYTE(in, 22);
            HALF(driver, 24) = HALF(in, 24);
            WORD(driver, 28) = WORD(in, 28);
            WORD(driver, 32) = WORD(in, 32);
            BYTE(driver, 37) = rate;
            HALF(driver, 38) = HALF(in, 38);

            status = r_lld_con_start_eco(link, driver);

            if (sdk_cfg_priv_opts[56] != 0 &&
                r_sdk_config_get_opts_ext()[32] != 0)
                r_llc_le_ping_set(link, 3000);

            if (sdk_cfg_priv_opts[57] != 0 &&
                r_sdk_config_get_opts_ext()[24] != 0)
                r_phy_upd_proc_start(link);

            if (sdk_cfg_priv_opts[55] != 0)
                r_dl_upd_proc_start(link);
        }
    }

    r_ble_log_internal_x1(0x400f0077u, (status << 8) | link);
    return status;
}
