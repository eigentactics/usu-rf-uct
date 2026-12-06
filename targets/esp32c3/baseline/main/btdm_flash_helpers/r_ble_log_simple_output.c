/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint32_t (*ble_log_output_fn)(uint32_t, void *, uint32_t,
                                      uintptr_t, uint32_t);

struct ble_log_environment {
    uint8_t flags;
    ble_log_output_fn output;
};

extern struct ble_log_environment *ble_log_env;

_Static_assert(offsetof(struct ble_log_environment, output) == 4,
               "Unexpected BLE log environment layout");

/* Use aliases so the compiler keeps the calls to these external symbols. */
extern void *ble_log_memset(void *, int, size_t) __asm__("memset");
extern void *ble_log_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t r_ble_log_simple_output(uint32_t count, const void *data,
                                 uint32_t extra_count, uintptr_t arg)
{
    _Alignas(4) uint8_t record[26];

    record[0] = record[1] = record[2] = record[3] = 0;
    ble_log_memset(record + 4, 0, 22);

    uint16_t length = (uint16_t)(count + extra_count + 2u);
    record[0] = (uint8_t)length;
    record[1] = (uint8_t)(length >> 8);
    ble_log_memcpy(record + 2, data, count);

    struct ble_log_environment *env = ble_log_env;
    uint8_t flags = env->flags;
    uint32_t mode = (flags & 2u) ? 10u : (flags & 1u) ? 18u : 6u;

    return env->output(count + 2u, record, extra_count, arg, mode);
}
