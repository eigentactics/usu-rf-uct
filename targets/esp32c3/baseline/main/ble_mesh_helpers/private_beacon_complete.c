/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uintptr_t (*private_beacon_update_fn)(void *subnet, uint32_t now);

struct private_beacon_ext_funcs {
    unsigned char reserved[608];
    private_beacon_update_fn update;
};

_Static_assert(sizeof(uintptr_t) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(struct private_beacon_ext_funcs, update) == 608,
               "Unexpected callback offset");

extern void bt_mesh_lib_log_debug(const char *format, ...);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern const struct private_beacon_ext_funcs *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_timer_get_32(void);

/*
 * The listing identifies the format string by relocation, but does not
 * provide its bytes. For separate linking, replace this declaration with
 * the recovered string or expose the original .LC0 under a linkable name.
 */

/* The return type represents the outgoing a0 register on both paths. */
uintptr_t private_beacon_complete(int status, void *context)
{
    bt_mesh_lib_log_debug("err %d", status);

    void *subnet = bt_mesh_ext_subnet_get((uint16_t)(uintptr_t)context);
    if (subnet == NULL)
        return 0;

    private_beacon_update_fn update = bt_mesh_ext_funcs_get()->update;
    uint32_t now = bt_mesh_ext_timer_get_32();
    return update(subnet, now);
}
