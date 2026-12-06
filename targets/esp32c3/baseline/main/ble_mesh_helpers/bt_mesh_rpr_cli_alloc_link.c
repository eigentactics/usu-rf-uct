/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern const void *bt_mesh_ext_config_get(void);
extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_prov_link_get_pb_remote_data(void *link);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern uint32_t bt_mesh_ext_msg_ctx_get_net_idx(void *ctx);
extern uint32_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern void *bt_mesh_ext_prov_link_get_prot_timer(void *link);
extern int bt_mesh_ext_timer_init(void *timer, void (*cb)(void *));
extern void *bt_mesh_ext_prov_link_get_pb_remote_uuid(void *link);
extern void bt_mesh_ext_prov_link_set_pb_remote_timeout(void *link, uint32_t timeout);
extern void bt_mesh_ext_prov_link_set_pb_remote_nppi(void *link, uint32_t nppi);
extern int bt_mesh_ext_timer_submit(void *timer, uint32_t ms);
extern void bt_mesh_ext_prov_link_set_pb_remote_data(void *link, void *data);
extern void bt_mesh_ext_prov_link_set_pb_remote_send(void *link, void *cb);
extern void bt_mesh_ext_prov_link_set_pb_remote_close(void *link, void *cb);
extern void bt_mesh_ext_prov_link_set_bit(void *link, int bit);
extern uint32_t bt_mesh_ext_prov_link_get_pb_remote_timeout(void *link);
extern uint32_t bt_mesh_ext_prov_link_get_pb_remote_nppi(void *link);
extern void __assert_func(const char *file, int line, const char *func, const char *expr);
extern void rpr_cli_link_open_timeout(void *work);
extern int rpr_cli_pdu_send(void *link, void *buf);
extern void rpr_cli_link_close_cb(void *link, uint32_t reason);
extern const char *bt_hex(const void *buf, size_t len);

int bt_mesh_rpr_cli_alloc_link(void *cli, void *ctx, const void *uuid, uint32_t timeout, uint32_t nppi)
{
    void *link = NULL;
    for (uint32_t i = 0; ; i++) {
        const uint8_t *cfg = (const uint8_t *)bt_mesh_ext_config_get();
        uint16_t max_links = *(const uint16_t *)(cfg + 30);
        if (i >= max_links) {
            bt_mesh_lib_log_info("Current PB-Remote links reach max limit");
            return -19;
        }

        void *(*get_link)(uint8_t) = (void *(*)(uint8_t))bt_mesh_ext_funcs_get()[584 / 4];
        link = get_link((uint8_t)i);
        if (link == NULL) {
            __assert_func("", 1287, "", "");
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return -12;
        }

        if (bt_mesh_ext_prov_link_get_pb_remote_data(link) == NULL) {
            break;
        }
    }

    uint8_t *data = (uint8_t *)bt_mesh_ext_calloc(16);
    if (data == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    *(void **)(data + 0) = cli;
    *(void **)(data + 4) = link;
    *(uint16_t *)(data + 8) = (uint16_t)bt_mesh_ext_msg_ctx_get_net_idx(ctx);
    uint16_t addr = (uint16_t)bt_mesh_ext_msg_ctx_get_addr(ctx);
    *(uint16_t *)(data + 12) = 0;
    *(uint16_t *)(data + 10) = addr;
    bt_mesh_lib_log_info("AllocRprLink:%p:For:%04x", link, addr);

    if (uuid != NULL) {
        void *timer = bt_mesh_ext_prov_link_get_prot_timer(link);
        if (bt_mesh_ext_timer_init(timer, rpr_cli_link_open_timeout) != 0) {
            bt_mesh_ext_free(data);
            bt_mesh_lib_log_error("RprLinkTmrInitFail");
            return -5;
        }
        uint32_t ms = timeout * 1000U;
        memcpy(bt_mesh_ext_prov_link_get_pb_remote_uuid(link), uuid, 16);
        bt_mesh_ext_prov_link_set_pb_remote_timeout(link, timeout);
        bt_mesh_ext_prov_link_set_pb_remote_nppi(link, 3);
        bt_mesh_ext_timer_submit(bt_mesh_ext_prov_link_get_prot_timer(link), ms + 2000U);
        bt_mesh_lib_log_info("AllocLinkForUid:%s:WithTmO:%d", bt_hex(uuid, 16), ms + 2000U);
    } else {
        void *(*get_node)(uint32_t) = (void *(*)(uint32_t))bt_mesh_ext_funcs_get()[44 / 4];
        void *node = get_node(bt_mesh_ext_msg_ctx_get_addr(ctx));
        if (node == NULL) {
            uint32_t missing_addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
            bt_mesh_lib_log_error("Node 0x%04x not exists, cannot start NPPI 0x%02x", missing_addr, nppi);
            bt_mesh_ext_free(data);
            return -19;
        }
        void *link_uuid = bt_mesh_ext_prov_link_get_pb_remote_uuid(link);
        const void *(*get_uuid)(void *) = (const void *(*)(void *))bt_mesh_ext_funcs_get()[88 / 4];
        memcpy(link_uuid, get_uuid(node), 16);
        bt_mesh_ext_prov_link_set_pb_remote_timeout(link, 0);
        bt_mesh_ext_prov_link_set_pb_remote_nppi(link, nppi);
    }

    bt_mesh_ext_prov_link_set_pb_remote_data(link, data);
    bt_mesh_ext_prov_link_set_pb_remote_send(link, (void *)rpr_cli_pdu_send);
    bt_mesh_ext_prov_link_set_pb_remote_close(link, (void *)rpr_cli_link_close_cb);
    bt_mesh_ext_prov_link_set_bit(link, 11);

    uint16_t stored_addr = *(const uint16_t *)(data + 10);
    uintptr_t link0 = ((uintptr_t (*)(uint8_t))bt_mesh_ext_funcs_get()[584 / 4])(0);
    uint32_t to = bt_mesh_ext_prov_link_get_pb_remote_timeout(link);
    uint32_t nppi_val = bt_mesh_ext_prov_link_get_pb_remote_nppi(link);
    bt_mesh_lib_log_info("PBR Link allocated for 0x%04x, index %d, timeout %ds, NPPI %u", stored_addr, (uintptr_t)link - link0, to, nppi_val);
    return 0;
}
