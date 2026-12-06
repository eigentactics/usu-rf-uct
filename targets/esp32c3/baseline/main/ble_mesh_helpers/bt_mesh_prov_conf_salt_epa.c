/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_sg {
    const void *data;
    size_t len;
};

extern int bt_mesh_ext_hmac_sha_256(const uint8_t key[32],
                                   const struct bt_mesh_sg *sg,
                                   size_t sg_len,
                                   uint8_t mac[32]);

int bt_mesh_prov_conf_salt_epa(const uint8_t conf_inputs[145],
                               uint8_t conf_salt[32])
{
    uint8_t key[32] = {0};
    struct bt_mesh_sg input = {
        .data = conf_inputs,
        .len = 145,
    };

    return bt_mesh_ext_hmac_sha_256(key, &input, 1, conf_salt);
}
