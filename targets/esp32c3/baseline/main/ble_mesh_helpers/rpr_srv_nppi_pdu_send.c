/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const void *bt_mesh_ext_prov_link_get_pb_remote_uuid(void *link);
extern int bt_mesh_rpr_srv_send_pdu_report(const void *uuid, uint32_t type, const void *pdu);

int rpr_srv_nppi_pdu_send(void *link, const void *pdu)
{
    const void *uuid = bt_mesh_ext_prov_link_get_pb_remote_uuid(link);
    return bt_mesh_rpr_srv_send_pdu_report(uuid, 255U, pdu);
}
