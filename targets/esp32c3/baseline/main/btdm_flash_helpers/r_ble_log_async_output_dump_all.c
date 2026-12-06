/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t ble_log_env;
extern uintptr_t ble_log_async_flush(void *snapshot);

/* Use a separate C name so the compiler retains the external memset call. */
extern void *dump_all_memset(void *, int, size_t) __asm__("memset");

struct dump_all_snapshot {
    uint32_t head;
    unsigned char tail[48];
};

uintptr_t r_ble_log_async_output_dump_all(uintptr_t arg)
{
    if (arg == 0)
        return 0;

    struct dump_all_snapshot snapshot;
    dump_all_memset(snapshot.tail, 0, sizeof snapshot.tail);

    uint32_t head = ble_log_env;
    ble_log_env = 0;
    snapshot.head = head;

    uintptr_t result = ble_log_async_flush(&snapshot);
    ble_log_env = snapshot.head;
    return result;
}
