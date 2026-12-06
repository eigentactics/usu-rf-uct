/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The eight-byte memcpy source .LANCHOR2 is llm.o's member-local
 * le_default_evt_mask (1f 00 00 00 00 00 00 00), exported by the member
 * rewrite as w59_llm_LANCHOR2.
 */
extern const uint8_t r_llm_init_anchor2[8] __asm__("w59_llm_LANCHOR2");

extern uint8_t *volatile p_llm_env;
extern const uint8_t TASK_DESC_LLM_FLASH[];
extern const uint8_t co_default_bdaddr[6];

extern void r_ke_task_create(uint32_t task, const void *descriptor);
extern void r_ke_msg_free(void *message);
extern void r_ke_timer_clear(uint32_t id, uint32_t task);
extern const uint8_t *r_sdk_config_get_opts(void);
extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern void r_llm_env_adv_dup_filt_deinit_eco(void);
extern void llm_exception_list_init(void);
extern void llm_duplicate_list_init(void);
extern uint32_t r_ble_log_internal_x1(uint32_t event, uint32_t value);

typedef uint8_t (*param_get_fn)(uint8_t id, uint8_t *length, uint8_t *data);
extern struct {
    param_get_fn volatile get;
} rwip_param;

/* Use distinct C identifiers so the explicit libc calls are not inlined. */
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define BYTE_AT(p, n) (*(volatile uint8_t *)((p) + (n)))
#define HALF_AT(p, n) (*(volatile alias_u16 *)((p) + (n)))
#define WORD_AT(p, n) (*(volatile alias_u32 *)((p) + (n)))

uint32_t r_llm_init(uint32_t mode)
{
    if (mode == 0) {
        r_ke_task_create(0, TASK_DESC_LLM_FLASH);
    } else if (mode == 1 || mode == 2) {
        uint8_t *env;
        uint32_t entries;
        uint32_t duplicate_filter;
        uint8_t filter_state;
        const uint8_t *opts;
        uint8_t param[3];
        uint8_t value;

        if (mode == 2) {
            uint8_t i = 0;
            for (;;) {
                opts = r_sdk_config_get_opts();
                if (i >= BYTE_AT(opts, 13))
                    break;

                env = p_llm_env;
                uint8_t *table = (uint8_t *)(uintptr_t)WORD_AT(env, 8);
                uint32_t payload = WORD_AT(table, (unsigned)i * 68u);
                if (payload != 0)
                    r_ke_msg_free((void *)(uintptr_t)(payload - 12u));

                i = (uint8_t)(i + 1u);
            }
            r_ke_timer_clear(4, 0);
            r_ke_timer_clear(6, 0);
        }

        env = p_llm_env;
        entries = WORD_AT(env, 8);
        opts = r_sdk_config_get_opts();
        call_memset((void *)(uintptr_t)entries, 0,
                    (size_t)BYTE_AT(opts, 13) * 68u);

        env = p_llm_env;
        if (WORD_AT(env, 204) != 0 && BYTE_AT(env, 215) == 2) {
            opts = r_sdk_config_get_opts_ext();
            if (BYTE_AT(opts, 35) != 0)
                r_llm_env_adv_dup_filt_deinit_eco();
        }

        env = p_llm_env;
        filter_state = BYTE_AT(env, 208);
        duplicate_filter = WORD_AT(env, 204);
        call_memset(env, 0, 220);

        env = p_llm_env;
        WORD_AT(env, 8) = entries;
        BYTE_AT(env, 208) = filter_state;
        WORD_AT(env, 204) = duplicate_filter;

        opts = r_sdk_config_get_opts_ext();
        if (BYTE_AT(opts, 35) != 0) {
            llm_exception_list_init();
            llm_duplicate_list_init();
        }

        env = p_llm_env;
        HALF_AT(env, 196) = 900;
        WORD_AT(env, 156) = UINT32_C(0x0148001b);
        HALF_AT(env, 162) = 1799;
        call_memcpy(env, r_llm_init_anchor2, 8);

        env = p_llm_env;
        call_memset(env + 24, 255, 4);
        BYTE_AT(env, 28) = 31;
        call_memset(env + 29, 255, 4);
        BYTE_AT(env, 33) = 31;

        param[0] = 6;
        if (rwip_param.get(1, &param[0], env + 12) != 0) {
            env = p_llm_env;
            call_memcpy(env + 12, co_default_bdaddr, 6);
        }

        env = p_llm_env;
        param[0] = 32;
        rwip_param.get(128, &param[0], env + 164);

        param[0] = 1;
        if (rwip_param.get(21, &param[0], &param[1]) == 0)
            value = param[1] & 1u;
        else
            value = 1;
        env = p_llm_env;
        BYTE_AT(env, 216) = value;

        param[0] = 1;
        if (rwip_param.get(25, &param[0], &param[2]) == 0)
            value = param[2] & 1u;
        else
            value = 1;
        env = p_llm_env;
        BYTE_AT(env, 217) = value;

        opts = r_sdk_config_get_opts_ext();
        if (BYTE_AT(opts, 25) == 2) {
            env = p_llm_env;
            BYTE_AT(env, 217) = 0;
        }

        opts = r_sdk_config_get_opts_ext();
        if (BYTE_AT(opts, 27) == 0) {
            env = p_llm_env;
            BYTE_AT(env, 217) = 0;
            BYTE_AT(env, 34) = 1;
        }

        env = p_llm_env;
        param[0] = 1;
        if (rwip_param.get(22, &param[0], env + 213) != 0) {
            env = p_llm_env;
            BYTE_AT(env, 213) = 1;
        }
    }

    uint8_t *env = p_llm_env;
    return r_ble_log_internal_x1(UINT32_C(0x400e016f),
                                ((uint32_t)BYTE_AT(env, 217) << 8) | mode);
}
