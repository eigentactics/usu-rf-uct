/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef int (*prov_start_fn)(void *link, int arg);
typedef prov_start_fn aliased_prov_start_fn __attribute__((__may_alias__));

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4 &&
               sizeof(prov_start_fn) == 4, "requires RV32 ILP32");

extern void *bt_mesh_rpr_cli_find_link(void *cli, uint32_t link_arg);
extern int bt_mesh_ext_prov_link_get_expect(void *link);
extern const void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_lib_log_warn(const char *format, ...);

/*
 * Bind these four symbols to the original literal data in rpr_cli.c.o.
 * The disassembly gives the relocation targets but not the literal bytes,
 * and the original local labels are not available across translation units.
 */

int bt_mesh_rpr_start_prov(void *cli, uint32_t link_arg)
{
    /* Test the low halfword as signed, but forward the original register. */
    uint32_t low = link_arg & UINT32_C(0xffff);
    if (cli == 0 || low == 0 || low >= UINT32_C(0x8000)) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    void *link = bt_mesh_rpr_cli_find_link(cli, link_arg);
    if (link == 0) {
        bt_mesh_lib_log_error("No PB-Remote Link exists, dst 0x%04x", link_arg);
        return -19;
    }

    if (bt_mesh_ext_prov_link_get_expect(link) != 0) {
        int expect = bt_mesh_ext_prov_link_get_expect(link);
        bt_mesh_lib_log_warn("Current Prov link is running %d", expect);
        return -22;
    }

    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    prov_start_fn start = *(const aliased_prov_start_fn *)(funcs + 568);
    return start(link, 0);
}
