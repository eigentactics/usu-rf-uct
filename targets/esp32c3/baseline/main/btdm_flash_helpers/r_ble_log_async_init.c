/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing gives the address of .LC1, not its contents. When linking
 * this translation unit separately, expose this member's .LC1 and any
 * other referenced member-local symbols to the linker.
 */
extern const char ble_log_task_name[] __asm__("w59_ble_log_async_output_LC1");

extern int r_ble_log_async_env_init(uintptr_t arg2, uintptr_t arg3);
extern void r_ble_log_async_deinit(void);
extern const unsigned char *r_sdk_config_get_opts(void);
extern void ble_log_async_task_func(void *);
extern void r_ble_log_async_output(void);
extern void r_ble_log_filter_callback(void);

/* Keep both calls to the external memset, even with builtins enabled. */
extern void *call_memset(void *, int, size_t) __asm__("memset");

typedef void (*task_entry_t)(void *);
typedef int (*task_create_t)(task_entry_t, const char *, uint32_t,
                             void *, uint32_t, void *, int);
typedef void *(*alloc_t)(size_t);

struct osi_layout {
    unsigned char reserved_0[100];
    task_create_t create_task;
    unsigned char reserved_104[12];
    alloc_t allocate;
};

struct log_env_layout {
    uint8_t state;
    unsigned char reserved_1[3];
    uintptr_t callback;
    void (*output)(void);
    uint32_t word_12;
    void (*filter)(void);
    uint8_t filter_enabled;
    unsigned char reserved_21[3];
    uint32_t filter_mask;
    void *filter_buffer;
};

extern const volatile struct osi_layout *volatile r_osi_funcs_p;
extern volatile struct log_env_layout *volatile ble_log_env;
extern volatile unsigned char *volatile ble_log_async_env;

_Static_assert(sizeof(uintptr_t) == 4, "requires ILP32");
_Static_assert(offsetof(struct osi_layout, create_task) == 100, "OSI layout");
_Static_assert(offsetof(struct osi_layout, allocate) == 116, "OSI layout");
_Static_assert(offsetof(struct log_env_layout, callback) == 4, "log layout");
_Static_assert(offsetof(struct log_env_layout, output) == 8, "log layout");
_Static_assert(offsetof(struct log_env_layout, word_12) == 12, "log layout");
_Static_assert(offsetof(struct log_env_layout, filter) == 16, "log layout");
_Static_assert(offsetof(struct log_env_layout, filter_enabled) == 20, "log layout");
_Static_assert(offsetof(struct log_env_layout, filter_mask) == 24, "log layout");
_Static_assert(offsetof(struct log_env_layout, filter_buffer) == 28, "log layout");
_Static_assert(sizeof(struct log_env_layout) == 32, "log layout");

int r_ble_log_async_init(uintptr_t callback, uintptr_t start_task,
                         uintptr_t arg2, uintptr_t arg3)
{
    int status;
    void *allocation;
    volatile struct log_env_layout *env;
    volatile struct log_env_layout *current_env;
    void *buffer;

    if (callback == 0)
        return -1;

    if (r_ble_log_async_env_init(arg2, arg3) != 0) {
        status = 1;
        goto fail;
    }

    allocation = r_osi_funcs_p->allocate(32);
    ble_log_env = allocation;
    if (allocation == NULL) {
        status = 2;
        goto fail;
    }

    call_memset(allocation, 0, 32);
    env = ble_log_env;
    env->state = 0;
    env->callback = callback;
    env->output = r_ble_log_async_output;
    env->word_12 = 0;

    if (start_task != 0) {
        task_create_t create_task = r_osi_funcs_p->create_task;
        void *task_handle_out = (void *)(ble_log_async_env + 4);
        int core = r_sdk_config_get_opts()[11];

        if (create_task(ble_log_async_task_func, ble_log_task_name, 2560,
                        NULL, 0, task_handle_out, core) == -1) {
            ble_log_async_env[0] = 0;
            status = 3;
            goto fail;
        }
        ble_log_async_env[0] = 1;
    }

    env = ble_log_env;
    env->filter_enabled = 1;
    env->filter_mask = UINT32_C(0xffff);
    env->filter = r_ble_log_filter_callback;

    allocation = r_osi_funcs_p->allocate(64);
    current_env = ble_log_env;
    env->filter_buffer = allocation;
    buffer = current_env->filter_buffer;
    if (buffer == NULL) {
        status = 4;
        goto fail;
    }

    call_memset(buffer, 255, 64);
    return 0;

fail:
    r_ble_log_async_deinit();
    return status;
}
