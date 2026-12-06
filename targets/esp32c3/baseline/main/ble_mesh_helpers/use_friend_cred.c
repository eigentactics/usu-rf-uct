/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_net_get_sub_net_idx(uint32_t);

typedef uint32_t (*friend_cred_fn)(uint32_t, uint32_t);
typedef uint32_t (*subnet_cred_fn)(uint32_t);

_Static_assert(sizeof(friend_cred_fn) == 4 && sizeof(subnet_cred_fn) == 4,
               "RV32 function pointers required");

static uint32_t config_word(void)
{
    uint32_t word;
    memcpy(&word, bt_mesh_ext_config_get(), sizeof word);
    return word;
}

/* Arguments and results represent the full RV32 ABI register values. */
uint32_t use_friend_cred(uint32_t net_idx, uint32_t arg)
{
    if ((config_word() & (UINT32_C(1) << 15)) != 0 &&
        bt_mesh_ext_net_get_sub_net_idx(0) == net_idx) {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        subnet_cred_fn fn;
        memcpy(&fn, funcs + 272, sizeof fn);

        uint32_t result = fn(arg);
        if (result != 0)
            return result;
    }

    if ((config_word() & (UINT32_C(1) << 14)) != 0) {
        const unsigned char *funcs = bt_mesh_ext_funcs_get();
        friend_cred_fn fn;
        memcpy(&fn, funcs + 256, sizeof fn);
        return fn(net_idx, arg);
    }

    return 0;
}
