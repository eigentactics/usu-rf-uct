/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_prov_link_get_pb_remote_uuid(void *link);
extern void bt_mesh_ext_prov_link_set_pb_remote_timeout(void *link, uint32_t timeout);
extern void bt_mesh_ext_prov_link_set_pb_remote_nppi(void *link, uint32_t nppi);
extern void bt_mesh_ext_prov_link_set_pb_remote_pub_key(void *link, uint32_t pub_key);
extern void bt_mesh_ext_prov_link_set_pb_remote_cbd(void *link, uint32_t cbd);
extern void bt_mesh_ext_prov_link_set_pb_remote_reset(void *link, uint32_t reset);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void bt_mesh_ext_prov_link_set_pb_remote_data(void *link, void *data);
extern void bt_mesh_ext_prov_link_set_pb_remote_send(void *link, void *cb);
extern void bt_mesh_ext_prov_link_set_bit(void *link, int bit);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern int rpr_srv_nppi_pdu_send(void *link, void *buf);

void bt_mesh_rpr_srv_nppi_link_open(void *model, uint32_t nppi)
{
    void *(*get_link)(void) = (void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4];
    void *link = get_link();
    void *link_uuid = bt_mesh_ext_prov_link_get_pb_remote_uuid(link);
    const void *(*get_dev_uuid)(void) = (const void *(*)(void))bt_mesh_ext_funcs_get()[12 / 4];
    memcpy(link_uuid, get_dev_uuid(), 16);

    bt_mesh_ext_prov_link_set_pb_remote_timeout(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_nppi(link, nppi);
    bt_mesh_ext_prov_link_set_pb_remote_pub_key(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_cbd(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_reset(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_data(link, bt_mesh_ext_model_get_user_data(model));
    bt_mesh_ext_prov_link_set_pb_remote_send(link, (void *)rpr_srv_nppi_pdu_send);
    bt_mesh_ext_prov_link_set_bit(link, 3);
    bt_mesh_ext_prov_link_set_bit(link, 12);
    bt_mesh_lib_log_info("RprLnkOpenNppi:%d", nppi);
}
