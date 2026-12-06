/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void *bt_mesh_ext_buf_simple_pull_mem(void *buf, uint32_t len);
extern const char *bt_mesh_rpr_state_2_str(uint8_t state);
extern const char *bt_mesh_nppi_2_str(uint8_t nppi);
extern uint16_t bt_mesh_ext_msg_ctx_get_net_idx(void *ctx);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern void bt_mesh_ext_free(void *ptr);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_rpr_srv_send_link_open(void *srv, uint8_t timeout);
extern void send_rpr_srv_link_status(void *model, void *ctx, uint8_t status);
extern void bt_mesh_ext_timer_submit(void *timer, uint32_t ms);
extern int bt_mesh_comp128_equals_0(void);
extern void bt_mesh_rpr_srv_nppi_link_open(void *model, uint8_t nppi);
extern void bt_mesh_rpr_srv_send_link_report(void *model, uint8_t status);
extern const char *bt_hex(const void *buf, size_t len);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_warn(const char *fmt, ...);
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int bt_mesh_lib_log_debug(const char *fmt, ...);

void rpr_link_open(void *model, void *ctx, void *buf)
{
    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    uint16_t len = *(uint16_t *)((uint8_t *)buf + 4);
    if ((uint16_t)(len - 16U) >= 2U && len != 1U) {
        bt_mesh_lib_log_error("Invalid Remote Provisioning Link Start (len %d)", len);
        return;
    }

    bt_mesh_lib_log_info("Link Open, state: %s", bt_mesh_rpr_state_2_str(srv[64]));

    const uint8_t *uuid = NULL;
    uint8_t timeout = 0;
    uint8_t nppi = 3;

    if (*(uint16_t *)((uint8_t *)buf + 4) == 1) {
        nppi = bt_mesh_ext_buf_simple_pull_u8(buf);
        if (nppi > 2) {
            bt_mesh_lib_log_error("Invalid NPPI Procedure 0x%02x", nppi);
            return;
        }
        bt_mesh_lib_log_info("Link Open, NPPI: %s", bt_mesh_nppi_2_str(nppi));
    } else {
        uuid = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, 16);
        timeout = 10;
        if (*(uint16_t *)((uint8_t *)buf + 4) != 0) {
            timeout = bt_mesh_ext_buf_simple_pull_u8(buf);
            if ((uint8_t)(timeout - 1U) > 59) {
                bt_mesh_lib_log_error("Invalid Link Open timeout 0x%02x", timeout);
                return;
            }
        }
        bt_mesh_lib_log_info("Link Open, UUID %s, timeout %ds", uuid ? bt_hex(uuid, 16) : "Not Present", timeout);
    }

    uint16_t net_idx = bt_mesh_ext_msg_ctx_get_net_idx(ctx);
    uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);

    uint8_t state = srv[64];
    if ((uint8_t)(state - 1U) <= 1U) {
        if (addr != *(uint16_t *)(srv + 92)) {
            bt_mesh_lib_log_warn("InvAdr:%04x:%04x", *(uint16_t *)(srv + 92), addr);
            goto reject_busy;
        }
        if (net_idx != *(uint16_t *)(srv + 90)) {
            bt_mesh_lib_log_warn("InvNetID:%d:%d", *(uint16_t *)(srv + 90), net_idx);
            goto reject_busy;
        }
        if (uuid) {
            if (srv[94] != 3) {
                bt_mesh_lib_log_warn("InvNppiUidSet:%02x:%s", srv[94], bt_hex(uuid, 16));
                goto reject_busy;
            }
            if (memcmp(srv + 65, uuid, 16) != 0) {
                bt_mesh_lib_log_warn("InvUid:%s:%s", bt_hex(uuid, 16), bt_hex(srv + 65, 16));
                goto reject_busy;
            }
            send_rpr_srv_link_status(model, ctx, 0);
            return;
        } else {
            if (nppi != 3 && nppi != srv[94] && srv[94] != 3) {
                bt_mesh_lib_log_warn("InvNppi:%d:%d", srv[94], nppi);
                goto reject_busy;
            }
            send_rpr_srv_link_status(model, ctx, 0);
            return;
        }
    reject_busy:
        bt_mesh_lib_log_warn("Link open failed, src 0x%04x, net_idx 0x%04x, NPPI %s", addr, net_idx, bt_mesh_nppi_2_str(nppi));
        send_rpr_srv_link_status(model, ctx, 4);
        return;
    }

    if ((uint8_t)(state - 3U) <= 1U) {
        send_rpr_srv_link_status(model, ctx, 2);
        bt_mesh_lib_log_info("InvLnkState:%d", srv[64]);
        return;
    }

    if (state != 0) {
        bt_mesh_lib_log_error("Unknown Link state 0x%02x", state);
        return;
    }

    srv[81] = 0;
    srv[82] = 0;
    srv[94] = 3;
    if (*(void **)(srv + 96) != NULL) {
        bt_mesh_ext_free(*(void **)(srv + 96));
        *(void **)(srv + 96) = NULL;
    }
    *(uint32_t *)(srv + 108) &= 0xfc000000U;
    *(uint16_t *)(srv + 90) = net_idx;
    *(uint16_t *)(srv + 92) = addr;

    if (uuid) {
        memcpy(srv + 65, uuid, 16);
        if ((*(const uint32_t *)bt_mesh_ext_config_get()) & 8U) {
            uint8_t adv_info[7];
            adv_info[0] = 0;
            *(volatile uint32_t *)(adv_info + 1) = 0;
            *(volatile uint16_t *)(adv_info + 5) = 0;

            typedef int (*fn284_t)(const uint8_t *, uint8_t *, uint8_t *, int);
            fn284_t fn284 = *(fn284_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 284);
            if (fn284(uuid, adv_info + 1, adv_info, 0) == 0) {
                if (((*(const uint32_t *)bt_mesh_ext_config_get()) & 1U) && adv_info[0] == 19) {
                    goto gatt_open;
                }
                if (!((*(const uint32_t *)bt_mesh_ext_config_get()) & 1U) && adv_info[0] == 0) {
                gatt_open:
                    srv[84] = adv_info[1];
                    srv[85] = adv_info[2];
                    srv[86] = adv_info[3];
                    srv[87] = adv_info[4];
                    srv[88] = adv_info[5];
                    srv[89] = adv_info[6];
                    *(uint32_t *)(srv + 104) = 2;
                    bt_mesh_lib_log_debug("RprWithGatt");
                    goto do_send_open;
                }
                if (((*(const uint32_t *)bt_mesh_ext_config_get()) & 1U) && adv_info[0] == 16) {
                    goto adv_open;
                }
                if (!((*(const uint32_t *)bt_mesh_ext_config_get()) & 1U) && adv_info[0] == 3) {
                adv_open:
                    *(uint32_t *)(srv + 104) = 1;
                    bt_mesh_lib_log_debug("RprWithAdv");
                do_send_open:
                    if (bt_mesh_rpr_srv_send_link_open(srv, timeout) != 0) {
                        bt_mesh_lib_log_error("Link open failed %s", bt_hex(uuid, 16));
                        memset(srv + 65, 0, 16);
                        send_rpr_srv_link_status(model, ctx, 5);
                        return;
                    }
                    if (srv[16] == 1) {
                        srv[19] = 1;
                    }
                    srv[64] = 1;
                    send_rpr_srv_link_status(model, ctx, 0);
                    return;
                }
                bt_mesh_lib_log_error("Invalid adv type 0x%04x", adv_info[0]);
                return;
            }
        }
        srv[95] = 1;
        srv[64] = 1;
        send_rpr_srv_link_status(model, ctx, 0);
        bt_mesh_ext_timer_submit(*(void **)(srv + 120), (uint32_t)timeout * 1000U);
        if (srv[16] == 1) {
            srv[19] = 1;
        }
        return;
    }

    if (nppi == 2 && bt_mesh_comp128_equals_0() != 0) {
        send_rpr_srv_link_status(model, ctx, 4);
        return;
    }

    typedef const uint8_t *(*fn12_t)(void);
    const uint8_t *own_uuid = (*(fn12_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 12))();
    memcpy(srv + 65, own_uuid, 16);
    srv[94] = nppi;
    srv[64] = 2;
    bt_mesh_rpr_srv_nppi_link_open(model, nppi);
    send_rpr_srv_link_status(model, ctx, 0);
    bt_mesh_rpr_srv_send_link_report(model, 0);
}
