/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct rpr_ext_scan_report_data {
    uint8_t status;
    uint8_t uuid[16];
    uint8_t has_oob;
    uint16_t oob;
    struct net_buf_simple *adv;
};

_Static_assert(offsetof(struct net_buf_simple, len) == 4, "buffer layout");
_Static_assert(offsetof(struct rpr_ext_scan_report_data, uuid) == 1, "UUID offset");
_Static_assert(offsetof(struct rpr_ext_scan_report_data, has_oob) == 17, "OOB flag offset");
_Static_assert(offsetof(struct rpr_ext_scan_report_data, oob) == 18, "OOB offset");
_Static_assert(offsetof(struct rpr_ext_scan_report_data, adv) == 20, "advertising buffer offset");
_Static_assert(sizeof(struct rpr_ext_scan_report_data) == 24, "report size");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *);
extern void *bt_mesh_ext_buf_simple_pull_mem(struct net_buf_simple *, size_t);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *);
extern struct net_buf_simple *bt_mesh_ext_alloc_buf(size_t);
extern void *bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *,
                                           const void *, size_t);
extern void bt_mesh_ext_free_buf(struct net_buf_simple *);
extern void rpr_client_recv(struct bt_mesh_model *, struct bt_mesh_msg_ctx *,
                            const void *, size_t);
extern void bt_mesh_lib_log_error(const char *, ...);

/* Use a separate C name so GCC emits the external memcpy call. */
extern void *rpr_report_copy(void *, const void *, size_t) __asm__("memcpy");

/*
 * The disassembly identifies .LC12 and .LC13 but does not contain their
 * bytes. Supply those exact NUL-terminated strings under these names
 * when linking to preserve both diagnostic calls.
 */

void rpr_ext_scan_report(struct bt_mesh_model *model,
                         struct bt_mesh_msg_ctx *ctx,
                         struct net_buf_simple *buf)
{
    const uint16_t len = buf->len;
    struct rpr_ext_scan_report_data report = {0};

    if (len != 17 && len < 19) {
        bt_mesh_lib_log_error("Invalid RP Extended Scan Report (len %d)", (int)len);
        return;
    }

    report.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    const void *uuid = bt_mesh_ext_buf_simple_pull_mem(buf, sizeof report.uuid);
    rpr_report_copy(report.uuid, uuid, sizeof report.uuid);

    if (buf->len != 0) {
        report.has_oob = 1;
        report.oob = bt_mesh_ext_buf_simple_pull_le16(buf);

        const uint16_t remaining = buf->len;
        if (remaining != 0) {
            report.adv = bt_mesh_ext_alloc_buf(remaining);
            if (report.adv == NULL) {
                bt_mesh_lib_log_error("%s, Out of memory", __func__);
                return;
            }

            bt_mesh_ext_buf_simple_add_mem(report.adv, buf->data, buf->len);
        }
    }

    rpr_client_recv(model, ctx, &report, sizeof report);
    bt_mesh_ext_free_buf(report.adv);
}
