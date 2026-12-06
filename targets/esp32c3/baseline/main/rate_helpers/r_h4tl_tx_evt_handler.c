/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t h4tl_env[];
extern void **r_modules_funcs_p;

typedef uint32_t (*module_call_t)(uint32_t);
typedef void (*completion_t)(uint32_t);
typedef void (*tx_done_t)(void *);
typedef uint32_t (*write_t)(void *, uint32_t, tx_done_t, void *);

uint32_t r_h4tl_tx_evt_handler(void)
{
    uint32_t event_result = ((module_call_t)r_modules_funcs_p[59])(8);
    uint8_t slot = h4tl_env[36];

    if (slot != UINT8_MAX) {
        const uint8_t *entry = h4tl_env + (size_t)slot * 12;
        void *queued;
        completion_t complete;

        memcpy(&queued, entry + 24, sizeof queued);
        if (queued != NULL)
            return event_result;

        memcpy(&complete, entry + 28, sizeof complete);
        if (complete != NULL)
            complete(event_result);

        void *pending;
        memcpy(&pending, h4tl_env + 24, sizeof pending);
        slot = (pending != NULL && h4tl_env[34] != 0) ? 0 : UINT8_MAX;
        h4tl_env[36] = slot;

        if (slot != UINT8_MAX) {
            void **modules = r_modules_funcs_p;
            const uint8_t *interface;
            uint16_t length;
            write_t write;

            memcpy(&interface, h4tl_env, sizeof interface);
            memcpy(&length, h4tl_env + 32, sizeof length);
            memcpy(&write, interface + 4, sizeof write);
            return write(pending, (uint32_t)length + 1,
                         (tx_done_t)modules[37], h4tl_env);
        }
    }

    return ((module_call_t)r_modules_funcs_p[172])(2);
}
