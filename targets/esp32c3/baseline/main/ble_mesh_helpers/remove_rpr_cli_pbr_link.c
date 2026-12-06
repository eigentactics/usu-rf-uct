/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern void bt_mesh_ext_prov_link_clear_bit(void *link, int bit);
extern void *bt_mesh_ext_prov_link_get_pb_remote_uuid(void *link);
extern void bt_mesh_ext_prov_link_set_pb_remote_timeout(void *link, uint32_t timeout);
extern void bt_mesh_ext_prov_link_set_pb_remote_nppi(void *link, uint32_t nppi);
extern void bt_mesh_ext_prov_link_free_pb_remote_data(void *link);
extern void bt_mesh_ext_prov_link_set_expect(void *link, uint32_t expect);
extern void bt_mesh_ext_prov_link_set_pb_remote_send(void *link, void *cb);
extern void *bt_mesh_ext_prov_link_get_prot_timer(void *link);
extern void bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

void remove_rpr_cli_pbr_link(void *link)
{
    bt_mesh_ext_prov_link_clear_bit(link, 11);
    memset(bt_mesh_ext_prov_link_get_pb_remote_uuid(link), 0, 16);
    bt_mesh_ext_prov_link_set_pb_remote_timeout(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_nppi(link, 3);
    bt_mesh_ext_prov_link_free_pb_remote_data(link);
    bt_mesh_ext_prov_link_set_expect(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_send(link, NULL);
    bt_mesh_ext_timer_free(bt_mesh_ext_prov_link_get_prot_timer(link));
    bt_mesh_lib_log_debug("RmRprLink:%p", link);
}
