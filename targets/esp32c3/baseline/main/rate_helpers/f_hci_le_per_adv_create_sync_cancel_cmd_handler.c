/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t llm_sync_cancel_cc_act_id[];

typedef uint32_t (*get_activity_fn)(void);
typedef const uint8_t *(*get_config_fn)(void);
typedef uint32_t (*activity_op_fn)(uint32_t);
typedef void (*command_complete_fn)(uint32_t, uint32_t);
typedef void (*message_free_fn)(void *);
typedef void (*message_save_fn)(uint32_t, uint32_t, uint32_t);
typedef uint8_t *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(void *);
typedef void (*coex_hook_fn)(uint32_t, uint32_t, uint32_t);

typedef uint32_t __attribute__((__may_alias__)) word32;
typedef uint16_t __attribute__((__may_alias__)) word16;

static uint8_t *activity_record(uint32_t activity)
{
    uint8_t *env = p_llm_env;
    uintptr_t base = *(const word32 *)(env + 8);
    return (uint8_t *)(base + 68u * activity);
}

static void notify_coex(uint32_t activity, uint32_t event)
{
    void **hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL) {
        coex_hook_fn hook = (coex_hook_fn)hooks[0];
        if (hook != NULL)
            hook(activity, event, 0);
    }
}

uint32_t f_hci_le_per_adv_create_sync_cancel_cmd_handler(uint32_t command,
                                                        uint32_t opcode)
{
    uint8_t *env = p_llm_env;
    uint32_t activity = 0;
    uint32_t status = 12;

    if (env[215] != 1) {
        env[215] = 2;
        activity = ((get_activity_fn)r_ip_funcs_p[1296 / 4])();
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[56 / 4])();

        if (activity < config[13]) {
            status = ((activity_op_fn)r_ip_funcs_p[992 / 4])(activity);
            if (status != 0) {
                if (((activity_op_fn)r_ip_funcs_p[372 / 4])(activity) != 0) {
                    ((message_save_fn)r_modules_funcs_p[208 / 4])(
                        command, 0, opcode);
                    return 1;
                }

                llm_sync_cancel_cc_act_id[0] = (uint8_t)activity;
                notify_coex(activity, 5);
                return 0;
            }

            uint8_t *record = activity_record(activity);
            uintptr_t payload = *(const word32 *)record;
            record[64] = 0;
            ((message_free_fn)r_modules_funcs_p[216 / 4])(
                (void *)(payload - 12u));
            *(word32 *)activity_record(activity) = 0;
            notify_coex(activity, 6);
        }
    }

    ((command_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);

    if (status == 0) {
        uint8_t *event = ((message_alloc_fn)r_modules_funcs_p[200 / 4])(
            0x1104, 0, 62, 18);
        *(word16 *)(event + 0) = 0x440e;
        *(word16 *)(event + 2) = (uint16_t)activity;

        const uint8_t *record = activity_record(activity);
        event[4] = record[40];
        event[5] = record[65];
        memcpy(event + 6, record + 4, 6);
        event[12] = 1;
        *(word16 *)(event + 14) = 6;
        event[16] = 0;
        ((message_send_fn)r_ip_funcs_p[140 / 4])(event);
    }

    return 0;
}
