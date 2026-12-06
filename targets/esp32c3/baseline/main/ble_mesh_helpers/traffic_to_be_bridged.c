/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* ABI-facing declarations for the RV32 ILP32 symbols. */
extern const void *bt_mesh_ext_config_get(void);
extern uint32_t bt_mesh_subnet_bridge_state_get(void);
extern uintptr_t bt_mesh_find_bridge_table_entry(void *rx);
extern uint32_t bt_mesh_bridge_rpl_find(void *rx);

/* Read the first configuration word without assuming its declared type. */
typedef uint32_t config_word_t __attribute__((__may_alias__));

uint8_t traffic_to_be_bridged(void *rx)
{
    const volatile config_word_t *config = bt_mesh_ext_config_get();

    if ((*config & (UINT32_C(1) << 19)) == 0)
        return 0;

    if (bt_mesh_subnet_bridge_state_get() != UINT32_C(1))
        return 0;

    if (bt_mesh_find_bridge_table_entry(rx) == 0)
        return 0;

    return (uint8_t)(bt_mesh_bridge_rpl_find(rx) ^ UINT32_C(1));
}
