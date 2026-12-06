/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple_state {
    uint16_t offset;
    uint16_t len;
};

extern void *bt_mesh_ext_comp_get(void);
extern uint32_t bt_mesh_ext_comp_get_elem_count(void *comp);
extern void *bt_mesh_ext_comp_get_elem(void *comp, uint8_t idx);
extern void *bt_mesh_ext_model_find(void *elem, uint16_t id);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void bt_mesh_ext_buf_simple_save(void *buf, struct net_buf_simple_state *state);
extern void bt_mesh_ext_buf_simple_restore(void *buf, struct net_buf_simple_state *state);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern int bt_mesh_ext_s1(const void *in, void *out);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void *bt_mesh_ext_buf_simple_pull_mem(void *buf, uint32_t len);
extern void *bt_mesh_ext_config_get(void);
extern uint32_t bt_mesh_ext_timer_remaining_get(void *timer);
extern void bt_mesh_ext_timer_cancel(void *timer);
extern uint32_t bt_mesh_ext_get_be32(const void *ptr);
extern void *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_buf_simple_add_mem(void *buf, const void *data, uint32_t len);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void send_rpr_ext_scan_report(void *model, void *ctx, uint8_t status,
                                     const uint8_t *uuid, uint32_t a4,
                                     uint32_t a5, void *ext_scan);
extern const char *bt_hex(const void *buf, size_t len);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_warn(const char *fmt, ...);
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int bt_mesh_lib_log_debug(const char *fmt, ...);

int bt_mesh_rpr_srv_extended_scan(void *buf, int adv_type, uint8_t *found)
{
    (void)adv_type;
    void *comp = bt_mesh_ext_comp_get();
    if (!comp) {
        bt_mesh_lib_log_error("Invalid device composition");
        return -22;
    }

    for (uint32_t elem_idx = 0; elem_idx < bt_mesh_ext_comp_get_elem_count(comp); elem_idx++) {
        void *elem = bt_mesh_ext_comp_get_elem(comp, (uint8_t)elem_idx);
        void *model = bt_mesh_ext_model_find(elem, 4);
        if (!model) {
            continue;
        }
        uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
        if (!srv) {
            bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
            continue;
        }

        bt_mesh_ext_mutex_lock(*(void **)(srv + 8));
        struct net_buf_simple_state state = {0};
        bt_mesh_ext_buf_simple_save(buf, &state);

        uint32_t uri_hash[4];
        volatile uint32_t *up = uri_hash;
        up[0] = 0;
        up[1] = 0;
        up[2] = 0;
        up[3] = 0;

        uint8_t *uri_buf = NULL;
        uint16_t total_len = *(uint16_t *)((uint8_t *)buf + 4);
        if (total_len > 2) {
            const uint8_t *data = *(const uint8_t **)buf;
            int32_t limit = (int32_t)total_len - 2;
            uint16_t pos = 0;
            while ((int32_t)pos < limit) {
                uint8_t l = data[pos];
                uint8_t t = data[pos + 1];
                if (t == 36) {
                    uri_buf = (uint8_t *)bt_mesh_ext_calloc(l);
                    if (!uri_buf) {
                        bt_mesh_lib_log_error("%s, Out of memory", "rpr_ext_scan_handle_adv_data");
                        goto done_pull;
                    }
                    strncpy((char *)uri_buf, (const char *)(data + pos + 2), (uint32_t)l - 1U);
                    if (bt_mesh_ext_s1(uri_buf, uri_hash) != 0) {
                        bt_mesh_lib_log_error("Generate hash failed");
                        bt_mesh_ext_free(uri_buf);
                        goto done_pull;
                    }
                    if (*(uint16_t *)((uint8_t *)buf + 4) == 0) {
                        bt_mesh_ext_free(uri_buf);
                        goto done_pull;
                    }
                    goto pull_loop;
                }
                pos = (uint16_t)((uint32_t)pos + 1U + (uint32_t)l);
            }
        } else if (total_len == 0) {
            goto done_pull;
        }

    pull_loop:
        while (*(uint16_t *)((uint8_t *)buf + 4) != 0) {
            uint8_t ad_len = bt_mesh_ext_buf_simple_pull_u8(buf);
            uint16_t rem_len = *(uint16_t *)((uint8_t *)buf + 4);
            if (rem_len < ad_len) {
                bt_mesh_lib_log_debug("Malformed data for extended scan:%s", bt_hex(*(void **)buf, rem_len));
                goto done_pull;
            }
            uint8_t ad_type = bt_mesh_ext_buf_simple_pull_u8(buf);
            if (ad_len == 1) {
                continue;
            }
            uint8_t data_len = (uint8_t)(ad_len - 1U);
            void *ad_data = bt_mesh_ext_buf_simple_pull_mem(buf, data_len);
            uint32_t is_short_name = (ad_type == 8) ? 1U : 0U;

            for (uint32_t i = 0; i < *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 34); i++) {
                uint8_t *ext = *(uint8_t **)(srv + 52) + i * 172;
                if (ext[5] == 0) {
                    continue;
                }
                uint8_t *ext_bug = *(uint8_t **)(srv + 52) + i * 344;
                if (ext_bug[136] == 0) {
                    continue;
                }
                if (found) {
                    *found = 1;
                }
                if (ext[4] & 1U) {
                    continue;
                }
                if (bt_mesh_ext_timer_remaining_get(*(void **)(ext + 164)) == 0) {
                    continue;
                }
                uint8_t cnt = ext[5];
                if (cnt == 0) {
                    continue;
                }
                uint32_t j = 0;
                for (; j < cnt; j++) {
                    uint8_t req = ext[8 + j * 8];
                    if (req == ad_type || (is_short_name && req == 9)) {
                        break;
                    }
                }
                if (j == cnt) {
                    continue;
                }
                if (*(uint32_t *)(ext + 156) != 0) {
                    if (!uri_buf) {
                        continue;
                    }
                    uint32_t h = bt_mesh_ext_get_be32(uri_hash);
                    if (h != *(uint32_t *)(ext + 156)) {
                        bt_mesh_lib_log_warn("Mismatch URI Hash 0x%08lx, expected 0x%08lx", h, *(uint32_t *)(ext + 156));
                        continue;
                    }
                    if (ext[153] == 0) {
                        ext[153] = 1;
                    }
                }
                void *ad_buf = bt_mesh_ext_alloc_buf(data_len);
                *(void **)(ext + 12 + j * 8) = ad_buf;
                if (is_short_name && ext[8 + j * 8] == 9) {
                    ext[8 + j * 8] = 8;
                }
                if (!ad_buf) {
                    bt_mesh_lib_log_error("%s, Out of memory", "rpr_ext_scan_handle_adv_data");
                    if (uri_buf) {
                        bt_mesh_ext_free(uri_buf);
                    }
                    goto done_pull;
                }
                bt_mesh_ext_buf_simple_add_mem(ad_buf, ad_data, data_len);
                uint8_t cur_cnt = ext[5];
                uint32_t k = 0;
                for (; k < cur_cnt; k++) {
                    if (!*(void **)(ext + 12 + k * 8)) {
                        break;
                    }
                }
                if (k == cur_cnt) {
                    ext[4] |= 1U;
                }
            }
        }

        if (uri_buf) {
            bt_mesh_ext_free(uri_buf);
        }
    done_pull:
        bt_mesh_ext_buf_simple_restore(buf, &state);

        for (uint32_t i = 0; i < *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 34); i++) {
            uint8_t *ext = *(uint8_t **)(srv + 52) + i * 172;
            if (ext[5] == 0) {
                continue;
            }
            if (bt_mesh_ext_timer_remaining_get(*(void **)(ext + 164)) == 0) {
                continue;
            }
            if ((ext[4] & 1U) == 0) {
                continue;
            }
            bt_mesh_lib_log_info("Remote Provisioning Extended Scan complete, uuid %s", bt_hex(ext + 137, 16));
            bt_mesh_ext_timer_cancel(*(void **)(ext + 164));

            uint8_t ctx_sz = *((const uint8_t *)bt_mesh_ext_config_get() + 42);
            void *ctx = bt_mesh_ext_calloc(ctx_sz);
            if (!ctx) {
                bt_mesh_lib_log_error("%s, Out of memory", __func__);
                bt_mesh_ext_mutex_unlock(*(void **)(srv + 8));
                return -12;
            }
            bt_mesh_ext_msg_ctx_set_net_idx(ctx, *(uint16_t *)(ext + 170));
            bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xfffe);
            bt_mesh_ext_msg_ctx_set_addr(ctx, *(uint16_t *)(ext + 168));
            bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0xff);
            send_rpr_ext_scan_report(model, ctx, 0, ext + 137, 0, 0, ext);
            bt_mesh_ext_free(ctx);
        }

        bt_mesh_ext_mutex_unlock(*(void **)(srv + 8));
    }

    return 0;
}
