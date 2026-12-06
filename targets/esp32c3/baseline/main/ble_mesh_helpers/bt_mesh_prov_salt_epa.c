/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_sg {
    const uint8_t *data;
    size_t len;
};

extern int bt_mesh_ext_aes_cmac(const uint8_t key[16],
                               const struct bt_mesh_sg *sg,
                               size_t sg_count,
                               uint8_t mac[16]);

int bt_mesh_prov_salt_epa(const uint8_t confirmation_salt[32],
                          const uint8_t random_provisioner[32],
                          const uint8_t random_device[32],
                          uint8_t provisioning_salt[16])
{
    const uint8_t key[16] = {0};
    const struct bt_mesh_sg sg[3] = {
        {confirmation_salt, 32},
        {random_provisioner, 32},
        {random_device, 32},
    };

    return bt_mesh_ext_aes_cmac(key, sg, 3, provisioning_salt);
}
