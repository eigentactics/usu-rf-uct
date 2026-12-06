/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * The disassembly shows references to .LC1 and .LC24 but not their
 * contents. Supply the exact original NUL-terminated bytes under the
 * two external names below. The original local labels cannot be linked
 * by name from a separate translation unit.
 *
 * These declarations describe the RV32 ILP32 register interface. Compile
 * this unit without cross-unit LTO: the disassembly does not establish
 * the original C types, including whether the tail callees return void.
 */

extern const unsigned char *
bt_mesh_ext_prov_link_get_pb_remote_data(uintptr_t arg0, uintptr_t arg1);

extern const unsigned char *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_info(const char *format, ...);
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);

typedef uintptr_t (*link_close_fn)(uintptr_t, uint32_t, uintptr_t);

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(sizeof(link_close_fn) == 4, "requires 32-bit function pointers");

uintptr_t bt_mesh_rpr_cli_link_close(uintptr_t arg0, uintptr_t arg1)
{
    const unsigned char *remote =
        bt_mesh_ext_prov_link_get_pb_remote_data(arg0, arg1);

    if (remote == 0) {
        return bt_mesh_lib_log_error("No PB-Remote client data provided");
    }

    bt_mesh_lib_log_info("RprCliLinkCls:%p:Rsn:%d", arg0, arg1);

    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    link_close_fn close_link;
    uint16_t remote_arg1;
    uintptr_t remote_arg0;

    memcpy(&close_link, funcs + 712, sizeof close_link);
    memcpy(&remote_arg1, remote + 10, sizeof remote_arg1);
    memcpy(&remote_arg0, remote, sizeof remote_arg0);

    return close_link(remote_arg0, remote_arg1, arg1);
}
