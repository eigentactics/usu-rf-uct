/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *bt_mesh_ext_prov_link_get_pb_remote_data(void *link);
extern void *bt_mesh_ext_alloc_buf(size_t size);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_ext_model_msg_init(void *buf, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_mem(void *buf, const void *data, size_t len);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint32_t tag);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *buf, const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

struct bt_mesh_send_cb_s {
    void (*start)(uint16_t, int, void *);
    void (*end)(int, void *);
};
extern const struct bt_mesh_send_cb_s rpr_pdu_send_cb;
extern const char *bt_hex(const void *buf, size_t len);

int rpr_cli_pdu_send(void *link, const uint8_t *pdu)
{
    if (link == NULL || pdu == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint8_t *data = (uint8_t *)bt_mesh_ext_prov_link_get_pb_remote_data(link);
    if (data == NULL) {
        bt_mesh_lib_log_error("No PB-Remote client data provided");
        return -22;
    }

    uint16_t pdu_len = *(const uint16_t *)(pdu + 4);
    void *buf = bt_mesh_ext_alloc_buf((uint16_t)(pdu_len + 11U));
    if (buf == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    *(data + 12) = (uint8_t)(*(data + 12) + 1);
    uint8_t pdu_type = **(const uint8_t * const *)pdu;
    *(data + 14) = pdu_type;
    bt_mesh_lib_log_info("RP PDU Send, type 0x%02x, %s, outbound %d", pdu_type, bt_hex(*(const void * const *)pdu, *(const uint16_t *)(pdu + 4)), *(data + 12));

    bt_mesh_ext_model_msg_init(buf, 0x805d);
    bt_mesh_ext_buf_simple_add_u8(buf, *(data + 12));
    bt_mesh_ext_buf_simple_add_mem(buf, *(const void * const *)pdu, *(const uint16_t *)(pdu + 4));

    const uint8_t *cfg = bt_mesh_ext_config_get();
    void *ctx = bt_mesh_ext_calloc(*(cfg + 42));
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free_buf(buf);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xfffe);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0xff);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 1);
    bt_mesh_ext_msg_ctx_set_net_idx(ctx, *(const uint16_t *)(data + 8));
    bt_mesh_ext_msg_ctx_set_addr(ctx, *(const uint16_t *)(data + 10));

    int err = bt_mesh_ext_model_send(*(void * const *)data, ctx, buf, &rpr_pdu_send_cb, link);
    if (err != 0) {
        bt_mesh_lib_log_warn("RprCliPduSnd:%s:%d", bt_hex(*(void **)buf, *(uint16_t *)((uint8_t *)buf + 4)), err);
    }

    bt_mesh_ext_free_buf(ctx);
    bt_mesh_ext_free_buf(buf);
    return err;
}
