/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_prov_link_set_expect(void *link, uint32_t expect);
extern void bt_mesh_ext_prov_link_set_pb_remote_pub_key(void *link, uint32_t val);
extern uint32_t bt_mesh_ext_prov_link_get_pb_remote_pub_key(void *link);
extern uint32_t bt_mesh_ext_prov_link_get_auth_method(void *link);
extern uint32_t bt_mesh_ext_prov_buf_headroom(void);
extern void *bt_mesh_ext_alloc_buf(size_t size);
extern void bt_mesh_ext_prov_buf_init(void *buf, uint32_t type);
extern void bt_mesh_ext_buf_simple_add_mem(void *buf, const void *data, size_t len);
extern int bt_mesh_ext_prov_send(void *link, void *buf);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern const char *bt_hex(const void *buf, size_t len);

int bt_mesh_rpr_srv_send_prov_pdu(uint32_t type, const uint8_t *data, uint32_t len)
{
    void *(*get_link)(void) = (void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4];
    void *link = get_link();

    switch (type) {
    case 0:
        bt_mesh_ext_prov_link_set_expect(link, 1);
        break;
    case 2:
        bt_mesh_ext_prov_link_set_pb_remote_pub_key(link, data[1]);
        break;
    case 3:
        if (bt_mesh_ext_prov_link_get_pb_remote_pub_key(link) != 0) {
            if (bt_mesh_ext_prov_link_get_auth_method(link) == 3) {
                bt_mesh_ext_prov_link_set_expect(link, 4);
            }
        } else {
            bt_mesh_ext_prov_link_set_expect(link, 3);
        }
        break;
    case 5:
    case 6:
        bt_mesh_ext_prov_link_set_expect(link, type);
        break;
    case 7:
        bt_mesh_ext_prov_link_set_expect(link, 8);
        break;
    default:
        bt_mesh_lib_log_error("Unknown Provisioning PDU 0x%02x", type);
        return -22;
    }

    uint32_t headroom = bt_mesh_ext_prov_buf_headroom();
    void *buf = bt_mesh_ext_alloc_buf((uint16_t)(headroom + len + 1U));
    if (buf == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_prov_buf_init(buf, type);
    if (data != NULL && len != 0) {
        bt_mesh_ext_buf_simple_add_mem(buf, data, len);
    }

    bt_mesh_lib_log_info("Prov PDU, type 0x%02x, data %s", type, bt_hex(*(void **)buf, *(uint16_t *)((uint8_t *)buf + 4)));
    int err = bt_mesh_ext_prov_send(link, buf);
    bt_mesh_ext_free_buf(buf);
    return err;
}
