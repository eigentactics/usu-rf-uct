/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>

extern void *ble_log_env;
extern const void *r_osi_funcs_p;

typedef void (*osi_free_fn)(void *);

_Static_assert(sizeof(void *) == 4, "Expected RV32 data pointers");
_Static_assert(sizeof(osi_free_fn) == 4, "Expected RV32 function pointers");

static osi_free_fn load_free_callback(void)
{
    osi_free_fn callback;
    memcpy(&callback, (const unsigned char *)r_osi_funcs_p + 124,
           sizeof callback);
    return callback;
}

void r_ble_log_simple_deinit(void)
{
    void *env = ble_log_env;
    if (env == NULL)
        return;

    void *buffer;
    memcpy(&buffer, (const unsigned char *)env + 28, sizeof buffer);

    if (buffer != NULL) {
        load_free_callback()(buffer);

        /* The callback may have changed the global environment pointer. */
        void *null_buffer = NULL;
        memcpy((unsigned char *)ble_log_env + 28, &null_buffer,
               sizeof null_buffer);
    }

    osi_free_fn callback = load_free_callback();
    callback(ble_log_env);
    ble_log_env = NULL;
}
