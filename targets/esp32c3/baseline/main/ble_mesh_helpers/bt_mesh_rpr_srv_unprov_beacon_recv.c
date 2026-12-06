/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t rpr_srv_match_info[18];
extern void *bt_mesh_ext_comp_get(void);
extern uint32_t bt_mesh_ext_comp_get_elem_count(void *comp);
extern void *bt_mesh_ext_comp_get_elem(void *comp, uint8_t idx);
extern void *bt_mesh_ext_model_find(void *elem, uint16_t id);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_buf_simple_pull_mem(void *buf, uint32_t len);
extern uint16_t bt_mesh_ext_buf_simple_pull_be16(void *buf);
extern uint32_t bt_mesh_ext_buf_simple_pull_be32(void *buf);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern uint32_t bt_mesh_ext_timer_remaining_get(void *timer);
extern void bt_mesh_ext_timer_cancel(void *timer);
extern void *bt_mesh_ext_config_get(void);
extern void bt_mesh_rpr_srv_send_link_open(void *srv, uint8_t timeout);
extern const char *bt_hex(const void *buf, size_t len);
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_debug(const char *fmt, ...);

int bt_mesh_rpr_srv_unprov_beacon_recv(void *buf, uint8_t adv_type, const uint8_t *addr, int8_t rssi)
{
    uint16_t len = *(uint16_t *)((uint8_t *)buf + 4);
    if ((len & (uint16_t)~4U) != 18) {
        bt_mesh_lib_log_info("Malformed Unprovisioned Device Beacon (len %d)", len);
        return -22;
    }

    void *comp = bt_mesh_ext_comp_get();
    if (!comp) {
        bt_mesh_lib_log_error("Invalid device composition");
        return -22;
    }

    const uint8_t *uuid = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, 16);
    uint16_t oob = bt_mesh_ext_buf_simple_pull_be16(buf);
    uint32_t uri_hash = (*(uint16_t *)((uint8_t *)buf + 4) != 0) ? bt_mesh_ext_buf_simple_pull_be32(buf) : 0;

    if (rpr_srv_match_info[1] != 0) {
        if (memcmp(uuid + rpr_srv_match_info[0], rpr_srv_match_info + 2, rpr_srv_match_info[1]) != 0) {
            bt_mesh_lib_log_debug("Device not expected,uuid %s", bt_hex(uuid, 16));
            return 0;
        }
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

        bt_mesh_ext_mutex_lock(*(void **)(srv + 4));
        if (srv[16] != 0 && bt_mesh_ext_timer_remaining_get(*(void **)(srv + 24)) != 0 && srv[19] == 0) {
            for (uint32_t i = 0; i < *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32); i++) {
                uint8_t *dev = *(uint8_t **)(srv + 48) + i * 24;
                if (memcmp(dev + 2, uuid, 16) == 0) {
                    goto unlock_scan;
                }
            }
            if (srv[16] == 2) {
                if (memcmp(srv + 32, uuid, 16) != 0) {
                    goto unlock_scan;
                }
            } else if (srv[16] == 1) {
                if (srv[32] == srv[17]) {
                    goto unlock_scan;
                }
            }

            uint32_t zero_uuid[4];
            volatile uint32_t *zp = zero_uuid;
            zp[0] = 0;
            zp[1] = 0;
            zp[2] = 0;
            zp[3] = 0;

            uint8_t *empty_dev = NULL;
            for (uint32_t i = 0; i < *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32); i++) {
                uint8_t *dev = *(uint8_t **)(srv + 48) + i * 24;
                if (memcmp(dev + 2, zero_uuid, 16) == 0) {
                    empty_dev = dev;
                    break;
                }
            }
            if (!empty_dev) {
                bt_mesh_lib_log_error("Remote Provisioning Scan item is full!");
            } else {
                empty_dev[1] = (uint8_t)rssi;
                memcpy(empty_dev + 2, uuid, 16);
                *(uint16_t *)(empty_dev + 18) = oob;
                if (uri_hash != 0) {
                    *(uint32_t *)(empty_dev + 20) = uri_hash;
                }
                if (srv[16] == 1) {
                    srv[32] += 1;
                }
            }
        }
    unlock_scan:
        bt_mesh_ext_mutex_unlock(*(void **)(srv + 4));

        bt_mesh_ext_mutex_lock(*(void **)(srv + 8));
        for (uint32_t i = 0; i < *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 34); i++) {
            uint8_t *ext = *(uint8_t **)(srv + 52) + i * 172;
            if (memcmp(ext + 137, uuid, 16) == 0) {
                if (ext != NULL && ext[5] != 0 && bt_mesh_ext_timer_remaining_get(*(void **)(ext + 164)) != 0) {
                    ext[136] = 1;
                    ext[153] = 1;
                    *(uint16_t *)(ext + 154) = oob;
                    if (uri_hash != 0) {
                        *(uint32_t *)(ext + 156) = uri_hash;
                    }
                }
                break;
            }
        }
        bt_mesh_ext_mutex_unlock(*(void **)(srv + 8));

        if (srv[95] != 0 && memcmp(srv + 65, uuid, 16) == 0) {
            if (((*(const uint32_t *)bt_mesh_ext_config_get()) & (adv_type == 19 ? 1U : 0U)) != 0 ||
                (((~*(const uint32_t *)bt_mesh_ext_config_get()) & (adv_type == 0 ? 1U : 0U)) != 0)) {
                *(uint32_t *)(srv + 104) = 2;
                srv[83] = addr[0];
                srv[84] = addr[1];
                srv[85] = addr[2];
                srv[86] = addr[3];
                srv[87] = addr[4];
                srv[88] = addr[5];
                srv[89] = addr[6];
            } else if (((*(const uint32_t *)bt_mesh_ext_config_get()) & (adv_type == 16 ? 1U : 0U)) != 0 ||
                       (((*(const uint32_t *)bt_mesh_ext_config_get()) & 1U) == 0 && adv_type == 3)) {
                *(uint32_t *)(srv + 104) = 1;
            } else {
                bt_mesh_lib_log_error("Invalid adv type 0x%04x", adv_type);
                return -22;
            }

            srv[95] = 0;
            bt_mesh_ext_timer_cancel(*(void **)(srv + 120));
            int32_t rem = (int32_t)bt_mesh_ext_timer_remaining_get(*(void **)(srv + 120));
            bt_mesh_rpr_srv_send_link_open(srv, (uint8_t)(rem / 1000));
        }
    }

    return 0;
}
