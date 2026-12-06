/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

extern void *find_rpr_srv_with_condition(const void *cond, void *pred);
extern bool find_rpr_srv_with_condition_uuid(const void *srv, const void *uuid);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern const char *bt_hex(const void *buf, size_t len);

int bt_mesh_rpr_srv_store_nppi_data(const void *uuid, const void *dev_uuid, uint16_t net_idx,
                                    uint8_t flags, uint32_t iv_index, uint16_t addr,
                                    const void *dev_key)
{
    uint8_t *srv = (uint8_t *)find_rpr_srv_with_condition(uuid, (void *)find_rpr_srv_with_condition_uuid);
    if (srv == NULL) {
        bt_mesh_lib_log_error("Remote Provisioning Server not exists");
        return -19;
    }

    uint8_t *nppi_data = (uint8_t *)bt_mesh_ext_calloc(44);
    if (nppi_data == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    memcpy(nppi_data, dev_uuid, 16);
    *(uint16_t *)(nppi_data + 16) = net_idx;
    *(uint8_t *)(nppi_data + 18) = flags;
    *(uint32_t *)(nppi_data + 20) = iv_index;
    *(uint16_t *)(nppi_data + 24) = addr;
    memcpy(nppi_data + 26, dev_key, 16);

    *(void **)(srv + 96) = nppi_data;
    bt_mesh_lib_log_info("NpiDataStore:%s", bt_hex(nppi_data, 44));
    return 0;
}
