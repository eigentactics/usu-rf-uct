/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_btdm_state[];
extern uint8_t g_rw_init_sem[];
extern uint8_t g_rw_schd_queue[];
extern uint8_t g_bt_plf_log_level[];
extern uint8_t coex_schm_btdm_callback[];
extern uint8_t coex_schm_process[];

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

extern void bt_bb_v2_init_cmplx(uint32_t);
extern void btdm_controller_on_reset(void);
extern void r_intc_enable(void);
extern void r_intc_disable(void);
extern void btdm_vnd_offload_task_register(uint32_t, void *);
extern void btdm_rw_run(uint32_t);
extern void ble_txpwr_set_inter(uint32_t, uint32_t, uint32_t);
extern void rw_stop(void);
extern void rw_pre_main(void);
extern int ets_printf(const char *, ...);

/* The supplied byte-array declarations also name word-sized objects. */
typedef uint32_t word_alias_t __attribute__((__may_alias__));
typedef int32_t signed_word_alias_t __attribute__((__may_alias__));

#define WORD_AT(address) (*(word_alias_t *)(void *)(address))
#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

typedef void (*action_fn)(void);
typedef void (*word_action_fn)(uint32_t);
typedef void *(*context_fn)(void);
typedef uint32_t (*sem_take_fn)(void *, uint32_t);
typedef void (*sem_give_fn)(void *);
typedef uint32_t (*queue_receive_fn)(void *, void *, uint32_t);
typedef uint32_t (*coex_register_fn)(void *);
typedef void (*message_fn)(void *);
typedef void (*message_arg_fn)(uint32_t, uint32_t);

uint32_t btdm_controller_task(void)
{
    _Alignas(8) struct {
        uint8_t event;
        uint8_t arg;
        uint8_t padding[2];
        uint32_t data;
        uint8_t opaque[12];
    } msg;

    WORD_AT(s_btdm_state) = 0;

    for (;;) {
        sem_take_fn take = SLOT(r_osi_funcs_p, 52, sem_take_fn);
        uint8_t *context = SLOT(r_plf_funcs_p, 248, context_fn)();

        if (take((void *)(uintptr_t)WORD_AT(context + 8), UINT32_MAX) == 0)
            return 0;

        int ran = 0;
        for (;;) {
            uint32_t received = SLOT(r_osi_funcs_p, 92, queue_receive_fn)(
                (void *)(uintptr_t)WORD_AT(g_rw_schd_queue), &msg, 0);

            if (received != 1) {
                if (!ran)
                    btdm_rw_run(WORD_AT(s_btdm_state));
                break;
            }

            int signal_init = 0;
            switch (msg.event) {
            case 2:
                SLOT(r_ip_funcs_p, 76, action_fn)();
                break;

            case 7:
                rw_pre_main();
                WORD_AT(s_btdm_state) = 1;
                signal_init = 1;
                break;

            case 8:
                rw_stop();
                WORD_AT(s_btdm_state) = 0;
                signal_init = 1;
                break;

            case 9:
                SLOT(r_plf_funcs_p, 56, action_fn)();
                bt_bb_v2_init_cmplx(0);
                SLOT(r_modules_funcs_p, 428, action_fn)();
                SLOT(r_modules_funcs_p, 440, action_fn)();
                btdm_controller_on_reset();
                r_intc_enable();
                if (SLOT(r_osi_funcs_p, 180, coex_register_fn)(
                        coex_schm_btdm_callback) == 0) {
                    btdm_vnd_offload_task_register(1, coex_schm_process);
                } else if (*(signed_word_alias_t *)(void *)g_bt_plf_log_level > 1) {
                    ets_printf("Coex register schm btdm cb faild\n");
                }
                WORD_AT(s_btdm_state) = 2;
                signal_init = 1;
                break;

            case 10:
                SLOT(r_osi_funcs_p, 180, coex_register_fn)(0);
                SLOT(r_plf_funcs_p, 56, action_fn)();
                r_intc_disable();
                btdm_controller_on_reset();
                SLOT(r_ip_funcs_p, 292, word_action_fn)(2);
                WORD_AT(s_btdm_state) = 1;
                signal_init = 1;
                break;

            case 11: {
                const uint8_t *data = (const uint8_t *)(uintptr_t)msg.data;
                ble_txpwr_set_inter(data[0], data[1], data[2]);
                break;
            }

            case 13:
                SLOT(r_plf_funcs_p, 276, message_arg_fn)(msg.arg, msg.data);
                break;

            default:
                break;
            }

            if (signal_init) {
                SLOT(r_osi_funcs_p, 56, sem_give_fn)(
                    (void *)(uintptr_t)WORD_AT(g_rw_init_sem));
            }

            SLOT(r_plf_funcs_p, 48, message_fn)(&msg);
            btdm_rw_run(WORD_AT(s_btdm_state));
            ran = 1;
        }
    }
}
