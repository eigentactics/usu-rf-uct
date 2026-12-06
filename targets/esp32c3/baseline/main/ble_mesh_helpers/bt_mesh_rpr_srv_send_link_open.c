/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern const uint32_t *bt_mesh_ext_config_get(void);
extern int bt_mesh_ext_prov_link_test_bit(void *link, int bit);
extern void *bt_mesh_ext_prov_link_get_pb_remote_uuid(void *link);
extern void *bt_mesh_ext_prov_link_get_link_id(void *link);
extern void bt_mesh_ext_rand(void *buf, size_t len);
extern void bt_mesh_ext_prov_link_set_pb_remote_timeout(void *link, uint32_t timeout);
extern void bt_mesh_ext_prov_link_set_pb_remote_nppi(void *link, uint32_t nppi);
extern void bt_mesh_ext_prov_link_set_pb_remote_pub_key(void *link, uint32_t val);
extern void bt_mesh_ext_prov_link_set_pb_remote_csp(void *link, uint32_t val);
extern void bt_mesh_ext_prov_link_set_pb_remote_cbd(void *link, uint32_t val);
extern void bt_mesh_ext_prov_link_set_pb_remote_reset(void *link, uint32_t val);
extern void bt_mesh_ext_prov_link_set_pb_remote_data(void *link, void *data);
extern void bt_mesh_ext_prov_link_set_pb_remote_send(void *link, void *cb);
extern void bt_mesh_ext_prov_link_set_pb_remote_close(void *link, void *cb);
extern void bt_mesh_ext_prov_link_set_next_xact_id(void *link, uint32_t val);
extern void bt_mesh_ext_prov_link_set_bit(void *link, int bit);
extern void bt_mesh_ext_prov_link_clear_bit(void *link, int bit);
extern int bt_mesh_ext_prov_bearer_ctl_send(void *link, uint32_t op, const void *data, size_t len);
extern void *bt_mesh_ext_prov_link_get_addr(void *link);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern int rpr_srv_pdu_send(void *link, void *buf);
extern void rpr_srv_link_close_cb(void *link, uint32_t reason);
extern const char *bt_hex(const void *buf, size_t len);

int bt_mesh_rpr_srv_send_link_open(void *srv_arg, uint32_t timeout)
{
    uint8_t *srv = (uint8_t *)srv_arg;
    void *link = ((void *(*)(void))bt_mesh_ext_funcs_get()[4 / 4])();

    if (srv == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    int err = bt_mesh_ext_prov_link_test_bit(link, 3);
    const uint8_t *srv_uuid = srv + 65;
    if (err != 0) {
        int cmp = memcmp(bt_mesh_ext_prov_link_get_pb_remote_uuid(link), srv_uuid, 16);
        if (cmp == 0) {
            bt_mesh_lib_log_warn("Link is active");
            return 0;
        }
        bt_mesh_lib_log_error("Link is busy");
        return -16;
    }

    bt_mesh_ext_rand(bt_mesh_ext_prov_link_get_link_id(link), 4);
    memcpy(bt_mesh_ext_prov_link_get_pb_remote_uuid(link), srv_uuid, 16);
    bt_mesh_ext_prov_link_set_pb_remote_timeout(link, timeout);
    bt_mesh_ext_prov_link_set_pb_remote_nppi(link, 3);
    bt_mesh_ext_prov_link_set_pb_remote_pub_key(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_csp(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_cbd(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_reset(link, 0);
    bt_mesh_ext_prov_link_set_pb_remote_data(link, NULL);
    bt_mesh_ext_prov_link_set_pb_remote_send(link, (void *)rpr_srv_pdu_send);
    bt_mesh_ext_prov_link_set_pb_remote_close(link, (void *)rpr_srv_link_close_cb);
    bt_mesh_ext_prov_link_set_next_xact_id(link, (uint32_t)bt_mesh_ext_funcs_get()[24 / 4]);
    bt_mesh_ext_prov_link_set_bit(link, 13);

    uint32_t bearer = *(const uint32_t *)(srv + 104);
    uint32_t link_id_val = *(const uint32_t *)bt_mesh_ext_prov_link_get_link_id(link);
    bt_mesh_lib_log_info("PB-Remote, bearer 0x%02x, uuid %s, id 0x%08lx, timeout %ds", bearer, bt_hex(srv_uuid, 16), link_id_val, timeout);

    if (*(const uint32_t *)(srv + 104) & 1U) {
        if (bt_mesh_ext_config_get()[0] & 2U) {
            void (*fn)(int, int, void *) = (void (*)(int, int, void *))bt_mesh_ext_funcs_get()[280 / 4];
            void *lid = bt_mesh_ext_prov_link_get_link_id(link);
            fn(0, 1, lid);
        }

        int send_err = bt_mesh_ext_prov_bearer_ctl_send(link, 0, srv_uuid, 16);
        if (send_err != 0) {
            bt_mesh_lib_log_error("RprLnkOpenSendErr:%d", send_err);
            if (bt_mesh_ext_config_get()[0] & 2U) {
                void (*fn)(int, int, void *) = (void (*)(int, int, void *))bt_mesh_ext_funcs_get()[280 / 4];
                void *lid = bt_mesh_ext_prov_link_get_link_id(link);
                fn(1, 1, lid);
            }
            if ((*(const uint32_t *)(srv + 104) & 3U) == 0) {
                bt_mesh_lib_log_error("Unknown bearer %d", *(const uint32_t *)(srv + 104));
                return -22;
            }
            bt_mesh_ext_prov_link_set_next_xact_id(link, (uint32_t)bt_mesh_ext_funcs_get()[0]);
            bt_mesh_ext_prov_link_clear_bit(link, 13);
            return send_err;
        }
    } else {
        if ((bt_mesh_ext_config_get()[0] & 8U) == 0 ||
            (bt_mesh_ext_config_get()[1] & 32U) == 0 ||
            (*(const uint32_t *)(srv + 104) & 2U) == 0) {
            bt_mesh_lib_log_warn("RprLnkOpenFailed");
            return -22;
        }

        int (*fn1)(const void *, uint16_t) = (int (*)(const void *, uint16_t))bt_mesh_ext_funcs_get()[288 / 4];
        if (fn1(srv + 83, 0x1827) != 0) {
            bt_mesh_lib_log_error("failed to create connection to %s", bt_hex(srv + 84, 6));
            return -22;
        }

        int (*fn2)(void *, const void *) = (int (*)(void *, const void *))bt_mesh_ext_funcs_get()[596 / 4];
        if (fn2(link, srv + 83) != 0) {
            bt_mesh_lib_log_error("Can't store conn for UUID %s", bt_hex(srv_uuid, 16));
            return -22;
        }

        bt_mesh_lib_log_info("GattLnkOpened:%s", bt_hex(srv + 84, 6));
        uint8_t *addr = (uint8_t *)bt_mesh_ext_prov_link_get_addr(link);
        addr[0] = srv[83];
        addr[1] = srv[84];
        addr[2] = srv[85];
        addr[3] = srv[86];
        addr[4] = srv[87];
        addr[5] = srv[88];
        addr[6] = srv[89];
    }

    if ((*(const uint32_t *)(srv + 104) & 3U) == 0) {
        bt_mesh_lib_log_error("Unknown bearer %d", *(const uint32_t *)(srv + 104));
        return -22;
    }

    bt_mesh_ext_prov_link_set_bit(link, 3);
    bt_mesh_ext_prov_link_set_bit(link, 11);
    return 0;
}
