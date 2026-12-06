/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void *find_dependent_node(void *entry, uint32_t addr, uint32_t type);

bool bt_mesh_addr_in_dep_list(void *entry, uint32_t addr, uint32_t type)
{
    return find_dependent_node(entry, addr, type) != (void *)0;
}
