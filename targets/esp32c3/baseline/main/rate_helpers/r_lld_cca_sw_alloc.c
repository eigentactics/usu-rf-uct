/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t p_lld_cca;
extern void **r_osi_funcs_p;

typedef void *(*osi_alloc_fn)(size_t);
typedef void (*osi_free_fn)(void *);

uint32_t r_lld_cca_sw_alloc(void)
{
    void *state = ((osi_alloc_fn)r_osi_funcs_p[30])(44);
    p_lld_cca = (uint32_t)(uintptr_t)state;
    if (state == NULL)
        return 0;

    /* Keep both zeroing operations as calls to the external memset. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    clear(state, 0, 44);

    osi_alloc_fn alloc = (osi_alloc_fn)r_osi_funcs_p[30];
    unsigned char *saved_state = (unsigned char *)(uintptr_t)p_lld_cca;
    void *buffer = alloc(480);
    *(uint32_t *)(saved_state + 40) = (uint32_t)(uintptr_t)buffer;

    unsigned char *current_state = (unsigned char *)(uintptr_t)p_lld_cca;
    uint32_t buffer_address = *(uint32_t *)(current_state + 40);
    if (buffer_address == 0) {
        ((osi_free_fn)r_osi_funcs_p[31])(current_state);
        p_lld_cca = 0;
        return 0;
    }

    clear((void *)(uintptr_t)buffer_address, 0, 480);
    return 1;
}
