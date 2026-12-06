/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

extern const uint8_t rpr_ext_scan_report_cb[];
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern uint8_t bt_mesh_ext_msg_ctx_get_send_tag(void *ctx);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint8_t tag);
extern void *bt_mesh_ext_prov_get(void);
extern void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_ext_model_msg_init(void *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_mem(void *buf, const void *data, uint32_t len);
extern void bt_mesh_ext_buf_simple_add_le16(void *buf, uint16_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *msg, const void *cb, void *cb_data);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

void send_rpr_ext_scan_report(void *model, void *ctx, uint8_t status,
                              const uint8_t *uuid, uint32_t a4,
                              uint32_t a5, uint8_t *ext_scan)
{
    if (!bt_mesh_ext_model_get_user_data(model)) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    uint8_t tag = bt_mesh_ext_msg_ctx_get_send_tag(ctx);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, (uint8_t)(tag | 1U));

    if (!uuid) {
        if (!bt_mesh_ext_prov_get()) {
            bt_mesh_lib_log_error("No provisioning context provided");
            return;
        }
        uint8_t ad_len = 0;
        const char *local_name = NULL;
        const char *uri_str = NULL;
        if (a4 != 0 && a5 != 0) {
            const uint8_t *ad_types = (const uint8_t *)(uintptr_t)a5;
            for (uint32_t i = 0; i < a4; i++) {
                uint8_t t = ad_types[i];
                if (t == 9) {
                    typedef const char *(*fn116_t)(void);
                    local_name = (*(fn116_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 116))();
                    ad_len = (uint8_t)(ad_len + 2 + strlen(local_name));
                } else if (t == 36) {
                    typedef const char *(*fn20_t)(void);
                    if ((*(fn20_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 20))() != NULL) {
                        uri_str = (*(fn20_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 20))();
                        ad_len = (uint8_t)(ad_len + 2 + strlen(uri_str));
                    }
                }
            }
        }

        void *msg = bt_mesh_ext_alloc_buf((uint16_t)(ad_len + 29));
        if (!msg) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return;
        }

        bt_mesh_ext_model_msg_init(msg, 0x8057);
        bt_mesh_ext_buf_simple_add_u8(msg, status);

        typedef const uint8_t *(*fn12_t)(void);
        const uint8_t *own_uuid = (*(fn12_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 12))();
        bt_mesh_ext_buf_simple_add_mem(msg, own_uuid, 16);

        typedef uint16_t (*fn16_t)(void);
        uint16_t own_oob = (*(fn16_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 16))();
        bt_mesh_ext_buf_simple_add_le16(msg, own_oob);

        if (local_name) {
            bt_mesh_ext_buf_simple_add_u8(msg, (uint8_t)(strlen(local_name) + 1));
            bt_mesh_ext_buf_simple_add_u8(msg, 9);
            bt_mesh_ext_buf_simple_add_mem(msg, local_name, strlen(local_name));
        }
        if (uri_str) {
            bt_mesh_ext_buf_simple_add_u8(msg, (uint8_t)(strlen(uri_str) + 1));
            bt_mesh_ext_buf_simple_add_u8(msg, 36);
            bt_mesh_ext_buf_simple_add_mem(msg, uri_str, strlen(uri_str));
        }

        bt_mesh_ext_model_send(model, ctx, msg, NULL, NULL);
        bt_mesh_ext_free_buf(msg);
        return;
    }

    if (status == 3) {
        uint8_t msg_data[31];
        struct net_buf_simple msg = {
            .data = msg_data,
            .len = 0,
            .size = 31,
            .__buf = msg_data,
        };
        bt_mesh_ext_model_msg_init(&msg, 0x8057);
        bt_mesh_ext_buf_simple_add_u8(&msg, 3);
        bt_mesh_ext_buf_simple_add_mem(&msg, uuid, 16);
        bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL);
        return;
    }

    if (!ext_scan) {
        bt_mesh_lib_log_error("No Extended Scan provided");
        return;
    }

    uint8_t cnt = ext_scan[5];
    uint8_t ad_len = 0;
    if (cnt != 0) {
        for (uint32_t i = 0; i < cnt; i++) {
            uint8_t *ad_buf = *(uint8_t **)(ext_scan + 12 + i * 8);
            if (ad_buf) {
                ad_len = (uint8_t)(ad_len + 2 + *(uint16_t *)(ad_buf + 4));
            }
        }
    }

    void *msg = bt_mesh_ext_alloc_buf((uint16_t)(ad_len + 29));
    if (!msg) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return;
    }

    bt_mesh_ext_model_msg_init(msg, 0x8057);
    bt_mesh_ext_buf_simple_add_u8(msg, 0);
    bt_mesh_ext_buf_simple_add_mem(msg, ext_scan + 137, 16);

    if (ext_scan[153] != 0) {
        bt_mesh_ext_buf_simple_add_le16(msg, *(uint16_t *)(ext_scan + 154));
        if (ad_len != 0 && ext_scan[5] != 0) {
            for (uint32_t i = 0; i < ext_scan[5]; i++) {
                uint8_t *ad_buf = *(uint8_t **)(ext_scan + 12 + i * 8);
                if (ad_buf) {
                    bt_mesh_ext_buf_simple_add_u8(msg, (uint8_t)(*(uint16_t *)(ad_buf + 4) + 1));
                    bt_mesh_ext_buf_simple_add_u8(msg, ext_scan[8 + i * 8]);
                    bt_mesh_ext_buf_simple_add_mem(msg, *(void **)ad_buf, *(uint16_t *)(ad_buf + 4));
                }
            }
        }
    }

    bt_mesh_ext_model_send(model, ctx, msg, rpr_ext_scan_report_cb, ext_scan);
    bt_mesh_ext_free_buf(msg);
}
