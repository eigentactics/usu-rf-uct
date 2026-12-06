/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint32_t tag);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *buf, const void *cb, void *cb_data);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_nppi_provision(uint32_t nppi, uint16_t addr, const void *dev_key, uint32_t flag);

struct bt_mesh_send_cb_s {
    void (*start)(uint16_t, int, void *);
    void (*end)(int, void *);
};
extern const struct bt_mesh_send_cb_s rpr_pdu_report_cb;
extern const char *bt_hex(const void *buf, size_t len);

/* rpr.c.o inlines bt_mesh_rpr_state_2_str (.LC29-.LC33, .LC38). */
static const char *rpr_state_str(uint8_t state)
{
    switch (state) {
    case 0: return "Idle";
    case 1: return "Opening";
    case 2: return "Active";
    case 3: return "Outbound Packet Transfer";
    case 4: return "Closing";
    default: return "Unknown state";
    }
}

void rpr_pdu_report_sent(int err, void *cb_data)
{
    uint8_t *srv = (uint8_t *)cb_data;
    if (srv == NULL) {
        bt_mesh_lib_log_error("No PB-Remote Server user data provided");
        return;
    }

    if (err != 0) {
        bt_mesh_lib_log_error("Failed to send RP PDU Report (err %d)", err);
    }

    bt_mesh_ext_mutex_lock(*(void **)(srv + 124));
    uint8_t *node = *(uint8_t **)(srv + 112);
    if (node != NULL) {
        void *next = *(void **)node;
        *(void **)(srv + 112) = next;
        if (*(uint8_t **)(srv + 116) == node) {
            *(void **)(srv + 116) = next;
        }
        bt_mesh_ext_mutex_unlock(*(void **)(srv + 124));

        bt_mesh_lib_log_info("RprPduReportSentState:%s:%p", rpr_state_str(*(srv + 64)), node);
        const uint8_t *cfg = bt_mesh_ext_config_get();
        void *ctx = bt_mesh_ext_calloc(*(cfg + 42));
        if (ctx == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return;
        }

        bt_mesh_ext_msg_ctx_set_net_idx(ctx, *(const uint16_t *)(srv + 90));
        bt_mesh_ext_msg_ctx_set_addr(ctx, *(const uint16_t *)(srv + 92));
        bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xfffe);
        bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0xff);
        bt_mesh_ext_msg_ctx_set_send_tag(ctx, 1);

        int send_err = bt_mesh_ext_model_send(*(void * const *)srv, ctx, *(void **)(node + 8), &rpr_pdu_report_cb, srv);
        if (send_err == 0) {
            uint8_t flag = *(node + 4);
            *(srv + 111) = (uint8_t)((*(srv + 111) & ~3U) | (((flag << 1) | 1U) & 3U));
        } else {
            uint8_t *nbuf = *(uint8_t **)(node + 8);
            bt_mesh_lib_log_warn("RprSnd:%s:Fail:%d", bt_hex(*(void **)nbuf, *(uint16_t *)(nbuf + 4)), send_err);
        }

        bt_mesh_ext_free(ctx);
        bt_mesh_ext_free_buf(*(void **)(node + 8));
        bt_mesh_ext_free(node);
        return;
    }

    bt_mesh_ext_mutex_unlock(*(void **)(srv + 124));
    bt_mesh_lib_log_info("RprPduReportSentState:%s:%p", rpr_state_str(*(srv + 64)), (void *)NULL);

    *(srv + 111) &= (uint8_t)(~1U);
    uint8_t nppi_type = *(srv + 94);
    if (nppi_type <= 2U && *(srv + 108) == 8U) {
        uint8_t *nppi = *(uint8_t **)(srv + 96);
        if (nppi == NULL) {
            bt_mesh_lib_log_error("No NPPI data found");
            return;
        }
        bt_mesh_nppi_provision(nppi_type, *(const uint16_t *)(nppi + 24), nppi + 26, 1);
        bt_mesh_ext_free(*(void **)(srv + 96));
        *(void **)(srv + 96) = NULL;
    }
}
