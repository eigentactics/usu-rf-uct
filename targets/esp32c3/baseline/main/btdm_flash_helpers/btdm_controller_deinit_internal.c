/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*release_fn)(void *);

struct osi_table {
    unsigned char reserved_0[40];
    release_fn sem_delete;
    unsigned char reserved_44[36];
    release_fn queue_delete;
    unsigned char reserved_84[20];
    release_fn task_delete;
    unsigned char reserved_108[16];
    release_fn mem_free;
};

struct vendor_task_env {
    unsigned char reserved_0[8];
    void *sem;
};

struct controller_env {
    void *at_0;
    unsigned char reserved_4[4];
    void *at_8;
    unsigned char reserved_12[4];
    void *at_16;
    unsigned char reserved_20[4];
    void *at_24;
    unsigned char reserved_28[8];
    void *at_36;
};

_Static_assert(sizeof(void *) == 4 && sizeof(release_fn) == 4,
               "Requires the ESP32-C3 ILP32 ABI");
_Static_assert(offsetof(struct osi_table, sem_delete) == 40, "OSI layout");
_Static_assert(offsetof(struct osi_table, queue_delete) == 80, "OSI layout");
_Static_assert(offsetof(struct osi_table, task_delete) == 104, "OSI layout");
_Static_assert(offsetof(struct osi_table, mem_free) == 124, "OSI layout");
_Static_assert(offsetof(struct vendor_task_env, sem) == 8, "Task layout");
_Static_assert(offsetof(struct controller_env, at_8) == 8, "Controller layout");
_Static_assert(offsetof(struct controller_env, at_16) == 16, "Controller layout");
_Static_assert(offsetof(struct controller_env, at_24) == 24, "Controller layout");
_Static_assert(offsetof(struct controller_env, at_36) == 36, "Controller layout");

extern void *volatile g_rw_init_sem;
extern void *volatile g_rw_controller_task_handle;
extern void *volatile g_waking_sleeping_sem;
extern void *volatile g_rw_schd_queue;
extern const volatile struct osi_table *volatile r_osi_funcs_p;
extern volatile struct controller_env *volatile btdm_env_p;
extern void *volatile r_ip_funcs_p;
extern void *volatile r_plf_funcs_p;
extern const volatile unsigned char sdk_cfg_priv_opts[];

extern volatile struct vendor_task_env *r_btdm_vnd_ol_task_env_get(void);
extern void r_intc_deinit(void);
extern void r_ble_log_internal_x3(uint32_t, void *, void *,
                                 volatile struct controller_env *);
extern void r_lld_env_deinit(void);
extern void r_llm_env_deinit(void);
extern void r_ble_util_buf_env_deinit(void);

/*
 * The original does not synthesize a status code. Capture the raw a0
 * left by calls on its exit paths without declaring void callees non-void.
 */
#define RV32_CALL_CLOBBERS                                                    \
    "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",                          \
    "a1", "a2", "a3", "a4", "a5", "a6", "a7", "memory"

#define CALL_CAPTURE_A0(symbol, result)                                       \
    do {                                                                      \
        register uintptr_t rv_a0 __asm__("a0");                                \
        __asm__ volatile ("call " #symbol : "=r"(rv_a0) :                     \
                          : RV32_CALL_CLOBBERS);                               \
        (result) = rv_a0;                                                      \
    } while (0)

static uintptr_t release_capture_a0(release_fn release, void *arg)
{
    register uintptr_t rv_a0 __asm__("a0") = (uintptr_t)arg;

    __asm__ volatile ("jalr ra, 0(%1)"
                      : "+r"(rv_a0)
                      : "r"(release)
                      : RV32_CALL_CLOBBERS);
    return rv_a0;
}

uintptr_t btdm_controller_deinit_internal(void)
{
    void *handle;
    void *platform;
    void *ip;
    volatile struct controller_env *env;
    uintptr_t result;

    handle = g_rw_init_sem;
    if (handle != NULL) {
        r_osi_funcs_p->sem_delete(handle);
        g_rw_init_sem = NULL;
    }

    handle = g_rw_controller_task_handle;
    if (handle != NULL) {
        r_osi_funcs_p->task_delete(handle);
        g_rw_controller_task_handle = NULL;
    }

    handle = g_waking_sleeping_sem;
    if (handle != NULL) {
        r_osi_funcs_p->sem_delete(handle);
        g_waking_sleeping_sem = NULL;
    }

    if (r_btdm_vnd_ol_task_env_get()->sem != NULL) {
        release_fn sem_delete = r_osi_funcs_p->sem_delete;
        handle = r_btdm_vnd_ol_task_env_get()->sem;
        sem_delete(handle);
        r_btdm_vnd_ol_task_env_get()->sem = NULL;
    }

    handle = g_rw_schd_queue;
    if (handle != NULL) {
        r_osi_funcs_p->queue_delete(handle);
        g_rw_schd_queue = NULL;
    }

    r_intc_deinit();
    platform = r_plf_funcs_p;
    ip = r_ip_funcs_p;
    env = btdm_env_p;
    r_ble_log_internal_x3(UINT32_C(0x40c8024d), ip, platform, env);

    r_lld_env_deinit();
    r_llm_env_deinit();
    r_ble_util_buf_env_deinit();
    CALL_CAPTURE_A0(r_hci_tl_env_deinit, result);
    if (sdk_cfg_priv_opts[9] != 0) {
        CALL_CAPTURE_A0(r_flash_env_deinit, result);
    }

    env = btdm_env_p;
    if (env == NULL) {
        return result;
    }

    handle = env->at_0;
    if (handle != NULL) {
        r_osi_funcs_p->mem_free(handle);
        btdm_env_p->at_0 = NULL;
    }

    handle = btdm_env_p->at_8;
    if (handle != NULL) {
        r_osi_funcs_p->mem_free(handle);
        btdm_env_p->at_8 = NULL;
    }

    handle = btdm_env_p->at_16;
    if (handle != NULL) {
        r_osi_funcs_p->mem_free(handle);
        btdm_env_p->at_16 = NULL;
    }

    handle = btdm_env_p->at_24;
    if (handle != NULL) {
        r_osi_funcs_p->mem_free(handle);
        btdm_env_p->at_24 = NULL;
    }

    handle = btdm_env_p->at_36;
    if (handle != NULL) {
        r_osi_funcs_p->mem_free(handle);
        btdm_env_p->at_36 = NULL;
    }

    env = btdm_env_p;
    if (env == NULL) {
        return 0;
    }

    result = release_capture_a0(r_osi_funcs_p->mem_free, (void *)env);
    btdm_env_p = NULL;
    return result;
}
