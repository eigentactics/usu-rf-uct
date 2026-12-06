/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the definitions of .LANCHOR6 and
 * .LC30. When linking this replacement, make those labels resolve to
 * the original writable state word and the original format string,
 * respectively. If they are object-local, expose them from arch_main.o.
 * Do not substitute a private state word or a guessed format string.
 */
extern volatile uint32_t controller_state __asm__("w59_arch_main_LANCHOR6");
extern const char coex_register_error[] __asm__("w59_arch_main_LC30");

typedef void (*callback_fn)(void);
typedef int32_t (*sem_take_fn)(void *, uint32_t);
typedef int32_t (*sem_give_fn)(void *);
typedef int32_t (*queue_receive_fn)(void *, void *, uint32_t);
typedef int32_t (*coex_register_fn)(callback_fn);

struct osi_table {
    uint8_t reserved_0[52];
    sem_take_fn sem_take;
    sem_give_fn sem_give;
    uint8_t reserved_60[32];
    queue_receive_fn queue_receive;
    uint8_t reserved_96[84];
    coex_register_fn coex_register;
};

struct offload_env {
    uint8_t reserved_0[8];
    void *wake_sem;
};

struct controller_message {
    uint8_t event;
    uint8_t subevent;
    uint8_t reserved_2[2];
    uintptr_t value;
    uint8_t scratch[4];
};

_Static_assert(sizeof(void *) == 4 && sizeof(uintptr_t) == 4,
               "requires the RV32 ILP32 ABI");
_Static_assert(offsetof(struct osi_table, sem_take) == 52, "sem_take offset");
_Static_assert(offsetof(struct osi_table, sem_give) == 56, "sem_give offset");
_Static_assert(offsetof(struct osi_table, queue_receive) == 92,
               "queue_receive offset");
_Static_assert(offsetof(struct osi_table, coex_register) == 180,
               "coex_register offset");
_Static_assert(offsetof(struct offload_env, wake_sem) == 8, "wake_sem offset");
_Static_assert(offsetof(struct controller_message, value) == 4,
               "message value offset");

extern const volatile struct osi_table *volatile r_osi_funcs_p;
extern void *volatile g_rw_init_sem;
extern void *volatile g_rw_schd_queue;
extern volatile int32_t g_bt_plf_log_level;

extern struct offload_env *r_btdm_vnd_ol_task_env_get(void);
extern const uint8_t *r_sdk_config_get_opts(void);
extern void bt_bb_v2_init_cmplx(uint32_t);
extern void r_cali_phase_match_p(void);
extern void r_rf_rw_v9_le_init(void);
extern void btdm_controller_on_reset(void);
extern void r_intc_enable(void);
extern void r_intc_disable(void);
extern void r_rwble_hw_disable(uint32_t);
extern void coex_schm_btdm_callback(void);
extern void coex_schm_process(void);
extern void btdm_vnd_offload_task_register(uint32_t, callback_fn);
extern int ets_printf(const char *, ...);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_btdm_task_recycle_hack(void *);
extern void btdm_rw_run(uint32_t);
extern void r_hci_tl_hci_pkt_handler(void);
extern void r_btdm_vnd_offload_process(uint32_t, uintptr_t);
extern void ble_txpwr_set_inter(uint32_t, uint32_t, uint32_t);
extern void rw_stop(void);
extern void rw_pre_main(void);

static void set_state_and_signal(uint32_t state)
{
    const volatile struct osi_table *osi = r_osi_funcs_p;
    void *sem = g_rw_init_sem;

    controller_state = state;
    (void)osi->sem_give(sem);
}

static void log_state_with_options(uint32_t id)
{
    const volatile uint8_t *opts = r_sdk_config_get_opts();
    uint32_t state = controller_state;
    uint32_t option = opts[12];

    r_ble_log_internal_x1(id, (state << 8) | option);
}

int32_t btdm_controller_task(void *arg)
{
    _Alignas(8) struct controller_message msg;

    (void)arg;
    controller_state = 0;

    for (;;) {
        sem_take_fn take = r_osi_funcs_p->sem_take;
        struct offload_env *env = r_btdm_vnd_ol_task_env_get();
        if (take(env->wake_sem, UINT32_MAX) == 0)
            return 0;

        int ran = 0;
        for (;;) {
            const volatile struct osi_table *osi = r_osi_funcs_p;
            void *queue = g_rw_schd_queue;
            if (osi->queue_receive(queue, &msg, 0) != 1)
                break;

            switch (msg.event) {
            case 2:
                r_hci_tl_hci_pkt_handler();
                break;

            case 7:
                rw_pre_main();
                set_state_and_signal(1);
                r_ble_log_internal_x1(UINT32_C(0x40a80245), controller_state);
                break;

            case 8:
                rw_stop();
                set_state_and_signal(0);
                r_ble_log_internal_x1(UINT32_C(0x40c80246), controller_state);
                break;

            case 9: {
                (void)r_sdk_config_get_opts();
                bt_bb_v2_init_cmplx(0);
                r_cali_phase_match_p();
                r_rf_rw_v9_le_init();
                btdm_controller_on_reset();
                r_intc_enable();

                if (r_osi_funcs_p->coex_register(coex_schm_btdm_callback) == 0)
                    btdm_vnd_offload_task_register(1, coex_schm_process);
                else if (g_bt_plf_log_level > 1)
                    (void)ets_printf(coex_register_error);

                controller_state = 2;
                const volatile struct osi_table *signal_osi = r_osi_funcs_p;
                void *sem = g_rw_init_sem;
                (void)signal_osi->sem_give(sem);
                log_state_with_options(UINT32_C(0x40e80243));
                break;
            }

            case 10:
                (void)r_osi_funcs_p->coex_register((callback_fn)0);
                (void)r_sdk_config_get_opts();
                r_intc_disable();
                btdm_controller_on_reset();
                r_rwble_hw_disable(2);
                set_state_and_signal(1);
                log_state_with_options(UINT32_C(0x41080244));
                break;

            case 11: {
                const volatile uint8_t *p =
                    (const volatile uint8_t *)msg.value;
                uint32_t third = p[2];
                uint32_t second = p[1];
                uint32_t first = p[0];
                ble_txpwr_set_inter(first, second, third);
                break;
            }

            case 13:
                r_btdm_vnd_offload_process(msg.subevent, msg.value);
                break;

            default:
                break;
            }

            r_btdm_task_recycle_hack(&msg);
            ran = 1;
            btdm_rw_run(controller_state);
        }

        if (!ran)
            btdm_rw_run(controller_state);
    }
}
