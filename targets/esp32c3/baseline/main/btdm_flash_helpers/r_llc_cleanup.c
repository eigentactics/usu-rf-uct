/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *llc_env[];
extern void r_ke_free(void *ptr);
extern void r_llc_llcp_trans_timer_set(uint32_t link_id, uint32_t timer,
                                      uint32_t enable);
extern void r_ke_state_set(uint32_t task_id, uint32_t state);
extern uint32_t r_ble_log_internal_x1(uint32_t tag, uint32_t value);

static void *load_pointer(const void *address)
{
    void *value;
    memcpy(&value, address, sizeof value);
    return value;
}

uint32_t r_llc_cleanup(uint32_t link_id, uint32_t reason)
{
    void **slot = &llc_env[link_id];
    unsigned char *env = *slot;
    void *node = load_pointer(env + 40);

    while (node != NULL) {
        void *next = load_pointer(node);
        r_ke_free(node);
        node = next;
    }

    void *message = load_pointer(env + 4);
    if (message != NULL)
        r_ke_free((void *)((uintptr_t)message - 12u));

    message = load_pointer(env);
    if (message != NULL)
        r_ke_free((void *)((uintptr_t)message - 12u));

    r_llc_llcp_trans_timer_set(link_id, 0, 0);
    r_llc_llcp_trans_timer_set(link_id, 1, 0);
    r_ke_state_set((link_id << 8) | 1u, 255);
    r_ke_free(env);
    *slot = NULL;

    return r_ble_log_internal_x1(0x400f0075u, (reason << 8) | link_id);
}
