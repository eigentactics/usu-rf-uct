/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint8_t *byte_ptr_word __attribute__((__may_alias__));
typedef uint16_t halfword __attribute__((__may_alias__));
typedef void (*coex_callback)(uint32_t, uint32_t, uint32_t);

struct coex_hooks {
    coex_callback activity_update;
};

extern uint8_t *volatile p_llm_env;
extern struct coex_hooks *volatile bt_rf_coex_hooks_p;

/*
 * This is the existing shared byte at llm_scan.o's .LANCHOR0, not a new
 * variable. For separate linkage, export an alias at that exact location
 * and set LLM_SYNC_STOP_INDEX_SYMBOL to the alias's assembler name.
 */
#ifndef LLM_SYNC_STOP_INDEX_SYMBOL
#define LLM_SYNC_STOP_INDEX_SYMBOL "w59_llm_scan_LANCHOR0"
#endif
extern volatile uint8_t llm_sync_stop_index
    __asm__(LLM_SYNC_STOP_INDEX_SYMBOL);

extern uint32_t r_llm_activity_syncing_get(void);
extern const uint8_t *r_sdk_config_get_opts(void);
extern uint32_t r_lld_scan_create_sync_cancel(uint32_t activity);
extern uint32_t r_lld_sync_stop(uint32_t activity);
extern void r_ble_log_internal_x1(uint32_t code, uint32_t value);
extern void r_ke_msg_free(void *message);
extern void r_ke_msg_forward(void *param, uint32_t dest, uint32_t src);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t length);
extern void r_hci_send_2_host(void *message);

/* Use a non-builtin C name so the six-byte copy remains an external call. */
extern void *copy_event_address(void *dest, const void *src, size_t length)
    __asm__("memcpy");

static inline uint8_t *activity_at(uint8_t *env, uint32_t offset)
{
    return *(const volatile byte_ptr_word *)(env + 8) + offset;
}

static inline void notify_coex(uint32_t activity, uint32_t event)
{
    const volatile struct coex_hooks *hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_callback callback = hooks->activity_update;
        if (callback != NULL)
            callback(activity, event, 0);
    }
}

int f_hci_le_per_adv_create_sync_cancel_cmd_handler(void *param,
                                                  uint32_t opcode)
{
    uint8_t *env = p_llm_env;
    uint32_t status = 12;
    uint32_t activity = 0;
    uint32_t offset = 0;

    if (*(volatile uint8_t *)(env + 215) != 1) {
        *(volatile uint8_t *)(env + 215) = 2;
        activity = r_llm_activity_syncing_get();

        if (activity < r_sdk_config_get_opts()[13]) {
            status = r_lld_scan_create_sync_cancel(activity);
            if (status != 0) {
                if (r_lld_sync_stop(activity) != 0) {
                    r_ke_msg_forward(param, 0, opcode);
                    return 1;
                }

                llm_sync_stop_index = (uint8_t)activity;
                notify_coex(activity, 5);
                return 0;
            }

            offset = activity * 68u;
            *(volatile uint8_t *)(activity_at(p_llm_env, offset) + 64) = 0;
            r_ble_log_internal_x1(0x404e0213u, activity);

            uint8_t *record = activity_at(p_llm_env, offset);
            uintptr_t payload = (uintptr_t)*(const volatile byte_ptr_word *)record;
            r_ke_msg_free((void *)(payload - 12u));

            record = activity_at(p_llm_env, offset);
            *(volatile byte_ptr_word *)record = NULL;
            notify_coex(activity, 6);
        }
    }

    r_llm_cmd_cmp_send(opcode, status);
    if (status == 0) {
        uint8_t *event = r_ke_msg_alloc(0x1104u, 0, 0x3eu, 18);
        *(volatile halfword *)(event + 0) = 0x440eu;
        env = p_llm_env;
        *(volatile halfword *)(event + 2) = (uint16_t)activity;

        const volatile uint8_t *record = activity_at(env, offset);
        *(volatile uint8_t *)(event + 4) = record[40];
        *(volatile uint8_t *)(event + 5) = record[65];
        copy_event_address(event + 6, (const void *)(record + 4), 6);

        *(volatile uint8_t *)(event + 12) = 1;
        *(volatile halfword *)(event + 14) = 6;
        *(volatile uint8_t *)(event + 16) = 0;
        r_hci_send_2_host(event);
    }

    return 0;
}
