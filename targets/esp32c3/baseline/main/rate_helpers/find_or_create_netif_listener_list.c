/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdlib.h>

extern uint8_t s_netif_listener_lists[];

typedef struct {
    uint32_t netif;
    uint32_t listeners;
    uint32_t next;
} netif_listener_list;

uint32_t find_or_create_netif_listener_list(uint32_t netif)
{
    uint32_t *head = (uint32_t *)(void *)s_netif_listener_lists;
    uint32_t old_head = *head;

    for (uint32_t addr = old_head; addr != 0;) {
        const netif_listener_list *entry =
            (const netif_listener_list *)(uintptr_t)addr;
        if (entry->netif == netif)
            return addr;
        addr = entry->next;
    }

    netif_listener_list *entry = malloc(sizeof *entry);
    if (entry == NULL)
        return 0;

    entry->listeners = 0;
    entry->next = old_head;
    entry->netif = netif;

    uint32_t addr = (uint32_t)(uintptr_t)entry;
    *head = addr;
    return addr;
}
