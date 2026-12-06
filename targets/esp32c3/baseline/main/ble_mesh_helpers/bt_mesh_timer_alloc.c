/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

struct bt_mesh_timer {
    void *handle;
};

typedef void (*bt_mesh_timer_callback_t)(void);

extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern int bt_mesh_ext_timer_init(void *handle, bt_mesh_timer_callback_t callback);
extern void bt_mesh_ext_free(void *handle);
extern void bt_mesh_lib_log_error(const char *format, ...);

int bt_mesh_timer_alloc(struct bt_mesh_timer *timer,
                        bt_mesh_timer_callback_t callback)
{
    const unsigned char *config = bt_mesh_ext_config_get();
    void *handle = bt_mesh_ext_calloc(config[44]);
    int result;

    timer->handle = handle;
    if (handle == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    result = bt_mesh_ext_timer_init(handle, callback);
    if (result != 0) {
        bt_mesh_ext_free(timer->handle);
        timer->handle = NULL;
    }

    return result;
}
