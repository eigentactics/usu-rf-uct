/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern bool bt_mesh_addr_in_parsed_uar(uint16_t range_start, uint8_t selem_count, uint16_t addr);
extern bool path_dst_match(const uint8_t *entry, const uint8_t *filter);

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static void *load_ptr(const uint8_t *p)
{
    void *v;
    memcpy(&v, p, sizeof(v));
    return v;
}

void *find_path_entry(void *subnet, const uint8_t *filter)
{
    void *(*get_mutex)(void *);
    void **(*get_list)(void *);
    uint8_t *entry;

    bt_mesh_lib_log_debug("FindPathEntry:Bmsk:%02x:Fix:%02x:Src:%04x:Dst:%04x", filter[0], filter[1], load_u16(filter + 2), load_u16(filter + 6));

    memcpy(&get_mutex, bt_mesh_ext_funcs_get() + 536, sizeof(get_mutex));
    bt_mesh_ext_r_mutex_lock(get_mutex(subnet));

    memcpy(&get_list, bt_mesh_ext_funcs_get() + 540, sizeof(get_list));
    entry = (uint8_t *)(*get_list(subnet));

    while (entry != NULL) {
        uint8_t flags = filter[0];

        if ((flags & 1U) != 0U) {
            if (filter[1] != (uint8_t)(load_u32(entry + 16) & 1U)) {
                entry = (uint8_t *)load_ptr(entry);
                continue;
            }
        }

        if ((flags & 2U) != 0U) {
            uint16_t f_orig = load_u16(filter + 2);
            uint16_t e_orig = load_u16(entry + 24);
            if (f_orig != e_orig) {
                if ((flags & 4U) == 0U ||
                    !bt_mesh_addr_in_parsed_uar(f_orig, filter[4], e_orig)) {
                    entry = (uint8_t *)load_ptr(entry);
                    continue;
                }
            }
        } else if ((flags & 4U) != 0U) {
            if (!bt_mesh_addr_in_parsed_uar(load_u16(filter + 2), filter[4], load_u16(entry + 24))) {
                entry = (uint8_t *)load_ptr(entry);
                continue;
            }
        }

        if (path_dst_match(entry, filter)) {
            break;
        }

        entry = (uint8_t *)load_ptr(entry);
    }

    memcpy(&get_mutex, bt_mesh_ext_funcs_get() + 536, sizeof(get_mutex));
    bt_mesh_ext_r_mutex_unlock(get_mutex(subnet));

    if (entry != NULL) {
        bt_mesh_lib_log_info("FndPathEntry:Fn:%p", entry);
    }

    return entry;
}
