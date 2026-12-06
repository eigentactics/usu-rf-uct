/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct ble_log_environment;

extern struct ble_log_environment *ble_log_env;

/* Model the raw a0 value left by the flush call. */
extern uintptr_t ble_log_async_flush(struct ble_log_environment **);

uintptr_t ble_log_async_task_func(void)
{
    struct {
        struct ble_log_environment *env;
        unsigned char zeroed[48];
    } frame;

    /* Keep the external call even if the zeroed bytes are not read in C. */
    void *(*volatile call_memset)(void *, int, size_t) = memset;
    uintptr_t result = (uintptr_t)call_memset(frame.zeroed, 0,
                                             sizeof frame.zeroed);

    frame.env = ble_log_env;
    while (frame.env != NULL)
        result = ble_log_async_flush(&frame.env);

    return result;
}
