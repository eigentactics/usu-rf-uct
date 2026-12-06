/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uintptr_t abi_word;
typedef abi_word (*link_callback)(abi_word);
typedef abi_word (*complete_callback)(abi_word, abi_word, abi_word, abi_word,
                                      abi_word, abi_word, abi_word, abi_word);

typedef abi_word alias_word __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef link_callback alias_link_callback __attribute__((__may_alias__));
typedef complete_callback alias_complete_callback __attribute__((__may_alias__));

extern const void *bt_mesh_ext_prov_link_get_pb_remote_data(abi_word);
extern const void *bt_mesh_ext_funcs_get(void);
extern abi_word bt_mesh_ext_prov_link_get_pb_remote_nppi(abi_word);
extern abi_word bt_mesh_ext_prov_link_get_pb_remote_uuid(abi_word);
extern void bt_mesh_lib_log_info(const char *, ...);
extern abi_word bt_mesh_lib_log_error(const char *, ...);

abi_word bt_mesh_rpr_cli_prov_complete(abi_word link, abi_word arg1,
                                      abi_word arg2)
{
    const unsigned char *data =
        bt_mesh_ext_prov_link_get_pb_remote_data(link);

    if (!data)
        return bt_mesh_lib_log_error("No PB-Remote client data provided");

    bt_mesh_lib_log_info("RprCliProvCmp:Link:%p:Idx:%d:NetIdx:%d", link, arg1, arg2);

    const unsigned char *table = bt_mesh_ext_funcs_get();
    complete_callback complete =
        *(const volatile alias_complete_callback *)(table + 716);
    abi_word field_10 = *(const volatile alias_u16 *)(data + 10);
    abi_word field_0 = *(const volatile alias_word *)(data + 0);

    abi_word nppi = bt_mesh_ext_prov_link_get_pb_remote_nppi(link);
    abi_word uuid = bt_mesh_ext_prov_link_get_pb_remote_uuid(link);

    table = bt_mesh_ext_funcs_get();
    link_callback get_100 =
        *(const volatile alias_link_callback *)(table + 100);
    abi_word result_100 = get_100(link);

    table = bt_mesh_ext_funcs_get();
    link_callback get_96 =
        *(const volatile alias_link_callback *)(table + 96);
    abi_word result_96 = get_96(link);

    return complete(field_0, field_10, nppi, arg1, uuid,
                    result_100, result_96, arg2);
}
