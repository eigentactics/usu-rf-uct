/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

extern uint8_t s_meshcop_instance_name[];
extern char *strndup(const char *, size_t);

typedef void *meshcop_slot_t __attribute__((__may_alias__));

uint32_t esp_openthread_set_meshcop_instance_name(uint32_t name)
{
    volatile meshcop_slot_t *slot =
        (volatile meshcop_slot_t *)(void *)s_meshcop_instance_name;
    void *old_name = *slot;

    if (old_name != NULL) {
        free(old_name);
        *slot = NULL;
    }

    if (name == 0)
        return 0;

    char *new_name = strndup((const char *)(uintptr_t)name, 63);
    *slot = new_name;
    return new_name == NULL ? 257u : 0u;
}
