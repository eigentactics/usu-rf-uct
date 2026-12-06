/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern const void *bt_mesh_ext_config_get(void);
extern const uintptr_t *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_prov_link_get_pb_remote_data(void *link);
extern void __assert_func(const char *file, int line, const char *func, const char *expr);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

void *find_rpr_cli_pbr_link(void *cli, uint32_t addr)
{
    for (uint32_t i = 0; ; i++) {
        const uint8_t *cfg = (const uint8_t *)bt_mesh_ext_config_get();
        uint16_t max_links = *(const uint16_t *)(cfg + 30);
        if (i >= max_links) {
            return NULL;
        }

        void *(*get_link)(uint8_t) = (void *(*)(uint8_t))bt_mesh_ext_funcs_get()[584 / 4];
        void *link = get_link((uint8_t)i);
        if (link == NULL) {
            __assert_func("", 1363, "", "");
            return NULL;
        }

        const uint8_t *data = (const uint8_t *)bt_mesh_ext_prov_link_get_pb_remote_data(link);
        if (data != NULL && (uint32_t)*(const uint16_t *)(data + 10) == addr) {
            if (cli == NULL || *(void * const *)data == cli) {
                bt_mesh_lib_log_debug("FndRprLink:%i:Dst:%04x", i, addr);
                return link;
            }
        }
    }
}
