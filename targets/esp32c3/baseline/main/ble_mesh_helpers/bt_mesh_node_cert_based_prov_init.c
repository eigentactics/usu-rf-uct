/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

/*
 * Bind these declarations to the original object's storage and string
 * constants. If they are local symbols, they must be exposed under these
 * names for a separately compiled replacement to link. The disassembly
 * does not contain the bytes of .LC4 or .LC8.
 */
extern void *records_list;
static const char assertion_file[] = "./core/cbp.c";
static const char assertion_expression[] = "records_list";
static const char assertion_function[] = "bt_mesh_node_cert_based_prov_init";

extern void *bt_mesh_ext_calloc(size_t size);
extern _Noreturn void __assert_func(const char *file, int line,
                                   const char *function,
                                   const char *expression);

int bt_mesh_node_cert_based_prov_init(void)
{
    void *allocated = bt_mesh_ext_calloc(80);
    records_list = allocated;

    if (allocated == NULL) {
        __assert_func(assertion_file, 239, assertion_function,
                      assertion_expression);
    }

    return 0;
}
