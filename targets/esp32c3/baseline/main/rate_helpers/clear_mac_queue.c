/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *g_osi_funcs_p;
extern void *mac_list_lock;
extern uint32_t g_deauth_mac_list[3];
extern uint32_t g_sa_query_mac_list[3];
extern uint32_t g_auth_mac_list[3];
extern uint32_t g_assoc_mac_list[3];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void free_mac_info(void *);

typedef void (*mac_lock_fn)(void *);

static uint32_t load_le32(const void *address)
{
    const unsigned char *p = address;

    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static mac_lock_fn load_lock_slot(const uint8_t *table, unsigned offset)
{
    return (mac_lock_fn)(uintptr_t)load_le32(table + offset);
}

void clear_mac_queue(uint32_t queue_id)
{
    static uint32_t *const queues[4] = {
        g_deauth_mac_list,
        g_sa_query_mac_list,
        g_auth_mac_list,
        g_assoc_mac_list
    };

    /*
     * The disassembly does not include the bytes at .LANCHOR6.
     * Replace this placeholder with the original literal for exact logging.
     */
    wifi_log(1, 8, 4, "clear deauth mac list");

    void *lock = mac_list_lock;
    if (lock == 0)
        return;

    uint32_t *queue = queues[queue_id];
    load_lock_slot(g_osi_funcs_p, 84)(lock);

    while (queue[0] != 0) {
        void *node = (void *)(uintptr_t)queue[0];
        uint32_t next = load_le32(node);

        queue[0] = next;
        if (next == 0)
            queue[1] = (uint32_t)(uintptr_t)&queue[0];

        free_mac_info(node);
    }

    const uint8_t *osi = g_osi_funcs_p;
    queue[2] = 0;
    load_lock_slot(osi, 88)(mac_list_lock);
}
