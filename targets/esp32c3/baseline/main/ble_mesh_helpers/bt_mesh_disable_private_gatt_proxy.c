/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly identifies the error string only by its local label,
 * .LC12; it does not include the string's bytes. The link must expose
 * that exact string as .LC12. If the original label is local to
 * prb_srv.c.o, it must be exported or supplied by a link shim.
 */

extern unsigned char *prb_srv;
extern const void *bt_mesh_ext_funcs_get(void);
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);

typedef uintptr_t (*proxy_callback_t)(const void *);

_Static_assert(sizeof(void *) == 4 && sizeof(uintptr_t) == 4 &&
               sizeof(proxy_callback_t) == 4, "requires RV32 ILP32");

uintptr_t bt_mesh_disable_private_gatt_proxy(void)
{
    unsigned char *srv = prb_srv;

    if (srv == NULL)
        return bt_mesh_lib_log_error("No Private Beacon Server context provided");

    srv[6] = 0;

    const void *ext_funcs = bt_mesh_ext_funcs_get();
    proxy_callback_t callback;
    memcpy(&callback, (const unsigned char *)ext_funcs + 132,
           sizeof callback);

    /* The original tail jump leaves the table pointer in a0. */
    return callback(ext_funcs);
}
