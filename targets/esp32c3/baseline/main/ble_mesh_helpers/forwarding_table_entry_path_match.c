/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int bt_mesh_addr_in_parsed_uar(uint16_t uar_hdr, uint8_t len, uint32_t addr);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern int bt_mesh_addr_in_uar(const void *uar, uint32_t addr);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

int forwarding_table_entry_path_match(uint8_t *entry, uint32_t orig, uint32_t dst)
{
    bt_mesh_lib_log_debug("FndFw:Src:%04x:Dst:%04x:WithSrc:%04x:Dst:%04x", *(uint16_t *)(entry + 24), *(uint16_t *)(entry + 36), orig, dst);

    if (bt_mesh_addr_in_parsed_uar(*(uint16_t *)(entry + 24), *(uint8_t *)(entry + 26), orig)) {
        int res = bt_mesh_addr_in_parsed_uar(*(uint16_t *)(entry + 36), *(uint8_t *)(entry + 38), dst);
        if (res) {
            return res;
        }
        bt_mesh_ext_mutex_lock(*(void **)(entry + 20));
        uint8_t *node = *(uint8_t **)(entry + 40);
        while (node) {
            res = bt_mesh_addr_in_uar(node + 4, dst);
            if (res) {
                bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
                bt_mesh_lib_log_debug("FndDstInDstDepLst");
                return res;
            }
            node = *(uint8_t **)node;
        }
        bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
        return 0;
    }

    bt_mesh_ext_mutex_lock(*(void **)(entry + 20));
    uint8_t *node = *(uint8_t **)(entry + 28);
    while (node) {
        if (bt_mesh_addr_in_uar(node + 4, orig)) {
            int res = bt_mesh_addr_in_parsed_uar(*(uint16_t *)(entry + 36), *(uint8_t *)(entry + 38), dst);
            if (res) {
                bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
                bt_mesh_lib_log_debug("FndDstInSrcDepLst");
                return res;
            }
            break;
        }
        node = *(uint8_t **)node;
    }

    if (*(void **)(entry + 40)) {
        node = *(uint8_t **)(entry + 28);
        while (node) {
            if (bt_mesh_addr_in_uar(node + 4, orig)) {
                uint8_t *node2 = *(uint8_t **)(entry + 40);
                while (node2) {
                    int res = bt_mesh_addr_in_uar(node2 + 4, dst);
                    if (res) {
                        bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
                        bt_mesh_lib_log_debug("FndDstInDstDepLst");
                        return res;
                    }
                    node2 = *(uint8_t **)node2;
                }
                break;
            }
            node = *(uint8_t **)node;
        }
    }

    bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
    return 0;
}
