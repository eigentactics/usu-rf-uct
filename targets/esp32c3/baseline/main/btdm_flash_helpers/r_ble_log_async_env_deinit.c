/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* Retail layout as used by r_ble_log_async_env_deinit (ble_log_async_output.o). */
struct ble_log_async_buf {
    uint8_t reserved_0[20];
    void *data;                       /* +20, heap block */
};

struct ble_log_async_env {
    uint8_t initialized;              /* +0 */
    uint8_t reserved_1[3];
    void *handle;                     /* +4, released through OSI slot 104 */
    void *block;                      /* +8, heap block */
    struct ble_log_async_buf **bufs;  /* +12, three buffers */
};

_Static_assert(offsetof(struct ble_log_async_buf, data) == 20, "buffer data offset");
_Static_assert(offsetof(struct ble_log_async_env, handle) == 4, "handle offset");
_Static_assert(offsetof(struct ble_log_async_env, block) == 8, "block offset");
_Static_assert(offsetof(struct ble_log_async_env, bufs) == 12, "buffer table offset");

typedef void (*osi_release_fn)(void *);

struct ble_log_osi_table {
    uint8_t reserved_0[104];
    osi_release_fn delete_handle;     /* +104 */
    uint8_t reserved_108[16];
    osi_release_fn free;              /* +124 */
};

_Static_assert(offsetof(struct ble_log_osi_table, delete_handle) == 104, "OSI slot 104");
_Static_assert(offsetof(struct ble_log_osi_table, free) == 124, "OSI slot 124");

extern struct ble_log_async_env *volatile ble_log_async_env;
extern const struct ble_log_osi_table *volatile r_osi_funcs_p;

#define BLE_LOG_ASYNC_BUF_COUNT 3

void r_ble_log_async_env_deinit(void)
{
    if (ble_log_async_env == NULL)
        return;

    if (ble_log_async_env->bufs != NULL) {
        for (int i = 0; i < BLE_LOG_ASYNC_BUF_COUNT; i++) {
            struct ble_log_async_buf *buf = ble_log_async_env->bufs[i];
            if (buf == NULL)
                continue;
            if (buf->data != NULL) {
                r_osi_funcs_p->free(buf->data);
                ble_log_async_env->bufs[i]->data = NULL;
            }
            r_osi_funcs_p->free(ble_log_async_env->bufs[i]);
            ble_log_async_env->bufs[i] = NULL;
        }
        r_osi_funcs_p->free(ble_log_async_env->bufs);
        ble_log_async_env->bufs = NULL;
    }

    if (ble_log_async_env->block != NULL) {
        r_osi_funcs_p->free(ble_log_async_env->block);
        ble_log_async_env->block = NULL;
    }

    if (ble_log_async_env->handle != NULL) {
        r_osi_funcs_p->delete_handle(ble_log_async_env->handle);
        struct ble_log_async_env *env = ble_log_async_env;
        env->initialized = 0;
        env->handle = NULL;
    }

    r_osi_funcs_p->free(ble_log_async_env);
    ble_log_async_env = NULL;
}
