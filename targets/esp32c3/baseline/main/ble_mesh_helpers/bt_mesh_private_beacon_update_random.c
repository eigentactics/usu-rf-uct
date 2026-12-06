/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void bt_mesh_ext_rand(void *buf, size_t len);
extern uint32_t bt_mesh_ext_net_get_sub_count(void);
extern uint32_t bt_mesh_ext_net_get_sub_net_idx(uint8_t idx);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern int memcmp(const void *s1, const void *s2, size_t n);
extern void *memcpy(void *dst, const void *src, size_t n);
extern const char *bt_hex(const void *buf, size_t len);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void bt_mesh_ext_set_random_addr(uint8_t *addr);
extern int bt_mesh_ext_set_static_addr(uint8_t *addr);

extern uint8_t addr[6] __asm__("addr.0");

int bt_mesh_private_beacon_update_random(void *sub)
{
    uint8_t random[13] = {0};
    uint32_t i = 0;

    bt_mesh_ext_rand(random, 13u);

    while (i < bt_mesh_ext_net_get_sub_count()) {
        uint8_t slot = (uint8_t)i;
        if (bt_mesh_ext_net_get_sub_net_idx(slot) != 0xffffu) {
            const void *(*subnet_random)(uint8_t) = *(const void *(* const *)(uint8_t))(bt_mesh_ext_funcs_get() + 600);
            if (memcmp(subnet_random(slot), random, 13u) == 0) {
                bt_mesh_ext_rand(random, 13u);
                i = 1u;
                continue;
            }
        }
        i++;
    }

    {
        void *(*beacon_random)(void *) = *(void *(* const *)(void *))(bt_mesh_ext_funcs_get() + 648);
        memcpy(beacon_random(sub), random, 13u);
    }
    {
        const void *(*beacon_random)(void *) = *(const void *(* const *)(void *))(bt_mesh_ext_funcs_get() + 648);
        bt_mesh_lib_log_debug("Updated Random filed of Private Beacon, %s", bt_hex(beacon_random(sub), 13u));
    }

    addr[1] = random[0];
    addr[2] = random[1];
    addr[3] = random[2];
    addr[4] = random[3];
    addr[5] = random[4];

    bt_mesh_ext_set_random_addr(addr);
    return bt_mesh_ext_set_static_addr(addr);
}
