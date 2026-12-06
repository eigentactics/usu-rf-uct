/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t ke_env[];
extern void **r_modules_funcs_p;

typedef void (*remove_msg_fn)(void *, void *);
typedef uint32_t (*free_msg_fn)(void *);

static uint8_t *load_link(const void *address)
{
    uint32_t link;
    memcpy(&link, address, sizeof(link));
    return (uint8_t *)(uintptr_t)link;
}

uint32_t r_ke_task_msg_flush(uint32_t task)
{
    uint32_t result = task;
    uint8_t *node = load_link(ke_env);

    /* An empty first list bypasses the second list entirely. */
    if (node == NULL)
        return result;

    for (unsigned pass = 0; pass < 2; ++pass) {
        while (node != NULL) {
            uint8_t *const msg = node;
            const uint8_t dest = msg[6];
            node = load_link(msg);

            if (task == dest) {
                ((remove_msg_fn)r_modules_funcs_p[7])(ke_env, msg);
                result = ((free_msg_fn)r_modules_funcs_p[54])(msg);
            }
        }

        if (pass == 0)
            node = load_link(ke_env + 8);
    }

    return result;
}
