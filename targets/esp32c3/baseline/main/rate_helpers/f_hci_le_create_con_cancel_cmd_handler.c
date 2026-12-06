/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;

/* The halfword is stored at byte offset 14 in the symbol itself. */
extern const uint16_t sdk_cfg_halfwords[] __asm__("sdk_cfg_priv_opts");

typedef uint32_t alias_word_t __attribute__((__may_alias__));

static uint8_t activity_count(void)
{
    typedef const uint8_t *(*get_config_fn)(void);
    return ((get_config_fn)r_plf_funcs_p[56 / 4])()[13];
}

static uint8_t *activity_record(uint32_t offset)
{
    const uint8_t *env = (const uint8_t *)p_llm_env;
    uintptr_t base = *(const alias_word_t *)(env + 8);
    return (uint8_t *)(base + offset);
}

uint32_t f_hci_le_create_con_cancel_cmd_handler(void *param, uint32_t opcode)
{
    typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
    typedef uint32_t (*stop_init_fn)(void);
    typedef void (*defer_fn)(void *, uint32_t, uint32_t);
    typedef void (*coex_fn)(uint32_t, uint32_t, uint32_t);
    typedef void (*free_msg_fn)(void *);
    typedef void (*complete_fn)(uint32_t, uint32_t);

    uint8_t id = 0;

    while (id < activity_count()) {
        if (activity_record(68u * id)[64] == 5)
            break;
        ++id;
    }

    if (id >= activity_count()) {
        uint32_t status = (sdk_cfg_halfwords[7] & 0x20u) ? 0u : 12u;
        ((complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
        return 0;
    }

    uint32_t offset = 68u * id;
    if (*(const alias_word_t *)activity_record(offset) == 0)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0, "llm_init.c", 628);

    if (((stop_init_fn)r_ip_funcs_p[1176 / 4])() == 12) {
        ((defer_fn)r_modules_funcs_p[208 / 4])(param, 0, opcode);
        return 1;
    }

    void **hooks = bt_rf_coex_hooks_p;
    if (hooks != 0) {
        coex_fn notify = (coex_fn)hooks[0];
        if (notify != 0) {
            const uint8_t *env = (const uint8_t *)p_llm_env;
            notify(id, env[215] == 2 ? 3u : 1u, 0);
        }
    }

    uintptr_t msg = *(const alias_word_t *)activity_record(offset);
    ((free_msg_fn)r_modules_funcs_p[216 / 4])((void *)(msg - 12u));
    *(alias_word_t *)activity_record(offset) = 0;
    return 0;
}
