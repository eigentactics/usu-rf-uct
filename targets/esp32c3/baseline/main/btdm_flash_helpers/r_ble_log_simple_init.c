/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef void (*ble_log_callback_address)(void);
typedef void *(*ble_log_alloc_fn)(size_t);

struct ble_log_environment {
    uint32_t reserved_0;
    void *argument;
    ble_log_callback_address output;
    uint32_t reserved_12;
    ble_log_callback_address filter;
    uint8_t enabled;
    uint8_t reserved_21[3];
    uint32_t mask;
    void *buffer;
};

struct ble_log_osi_table {
    unsigned char reserved[116];
    ble_log_alloc_fn allocate;
};

extern const volatile struct ble_log_osi_table *volatile r_osi_funcs_p;
extern volatile struct ble_log_environment *volatile ble_log_env;

/* Only the addresses of these two callbacks are used here. */
extern void r_ble_log_simple_output(void);
extern void r_ble_log_filter_callback(void);
extern void r_ble_log_simple_deinit(void);

_Static_assert(offsetof(struct ble_log_osi_table, allocate) == 116,
               "OSI allocator slot");
_Static_assert(offsetof(struct ble_log_environment, argument) == 4 &&
               offsetof(struct ble_log_environment, output) == 8 &&
               offsetof(struct ble_log_environment, filter) == 16 &&
               offsetof(struct ble_log_environment, enabled) == 20 &&
               offsetof(struct ble_log_environment, mask) == 24 &&
               offsetof(struct ble_log_environment, buffer) == 28 &&
               sizeof(struct ble_log_environment) == 32,
               "RV32 log environment layout");

static void call_memset(void *destination, int value, size_t size)
{
    /* Keep the external call even when the fill could be inlined. */
    void *(*volatile fill)(void *, int, size_t) = memset;
    (void)fill(destination, value, size);
}

int r_ble_log_simple_init(void *argument)
{
    if (argument == NULL)
        return -1;

    void *allocation = r_osi_funcs_p->allocate(32);
    ble_log_env = allocation;
    if (allocation == NULL)
        return -1;

    call_memset(allocation, 0, 24);

    volatile struct ble_log_environment *env = ble_log_env;
    env->output = r_ble_log_simple_output;
    env->enabled = 1;
    env->mask = UINT32_C(0xffff);
    env->filter = r_ble_log_filter_callback;

    const volatile struct ble_log_osi_table *osi = r_osi_funcs_p;
    env->argument = argument;
    void *buffer = osi->allocate(64);

    volatile struct ble_log_environment *current = ble_log_env;
    env->buffer = buffer;
    buffer = current->buffer;
    if (buffer == NULL) {
        r_ble_log_simple_deinit();
        return -2;
    }

    call_memset(buffer, 255, 64);
    return 0;
}
