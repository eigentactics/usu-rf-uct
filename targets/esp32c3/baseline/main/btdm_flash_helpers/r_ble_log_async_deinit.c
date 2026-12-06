/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct ble_log_deinit_env {
    unsigned char reserved[28];
    void *buffer;
};

typedef void (*ble_log_free_fn)(void *);

struct ble_log_deinit_osi {
    unsigned char reserved[124];
    ble_log_free_fn free_fn;
};

_Static_assert(sizeof(void *) == 4, "Requires the RV32 ILP32 ABI");
_Static_assert(offsetof(struct ble_log_deinit_env, buffer) == 28,
               "Unexpected environment layout");
_Static_assert(offsetof(struct ble_log_deinit_osi, free_fn) == 124,
               "Unexpected OSI table layout");

extern struct ble_log_deinit_env *volatile ble_log_env;
extern const struct ble_log_deinit_osi *volatile r_osi_funcs_p;

/* Forward the final callee's a0 value, as the original tail call does. */
extern uintptr_t r_ble_log_async_env_deinit(void);

uintptr_t r_ble_log_async_deinit(void)
{
    struct ble_log_deinit_env *env = ble_log_env;

    if (env != NULL) {
        void *buffer = env->buffer;

        if (buffer != NULL) {
            r_osi_funcs_p->free_fn(buffer);
            ble_log_env->buffer = NULL;
        }

        const struct ble_log_deinit_osi *osi = r_osi_funcs_p;
        env = ble_log_env;
        osi->free_fn(env);
        ble_log_env = NULL;
    }

    return r_ble_log_async_env_deinit();
}
