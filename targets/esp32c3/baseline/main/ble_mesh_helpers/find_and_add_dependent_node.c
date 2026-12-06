/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef uint32_t (*sub_u32_fn)(void *);

extern uint32_t get_dependent_node_list_size(void *entry, uint32_t type);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern int bt_mesh_addr_in_uar(const void *uar, uint32_t addr);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

static void *load_fn(uint32_t offset)
{
    void *fn;
    memcpy(&fn, bt_mesh_ext_funcs_get() + offset, sizeof(fn));
    return fn;
}

int find_and_add_dependent_node(uint8_t *entry, uint32_t addr, uint32_t len, uint32_t type, uint8_t *dep_added)
{
    if (!entry || !dep_added) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return 0;
    }

    uint8_t **list = (uint8_t **)(entry + (type ? 28 : 40));
    uint32_t list_size = get_dependent_node_list_size(entry, type);

    bt_mesh_ext_mutex_lock(*(void **)(entry + 20));
    uint8_t *cur = list[0];
    while (cur) {
        if (bt_mesh_addr_in_uar(cur + 4, addr)) {
            bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
            bt_mesh_lib_log_warn("Addr:%04x:Exists:Ori:%d)", addr, type);
            *dep_added = 0;
            return 0;
        }
        cur = *(uint8_t **)cur;
    }

    *dep_added = 1;
    sub_u32_fn get_max_deps = (sub_u32_fn)load_fn(516);
    if (list_size >= get_max_deps(*(void **)(entry + 4))) {
        bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
        bt_mesh_lib_log_error("Dependent nodes list is full");
        return 0;
    }

    uint8_t *node = (uint8_t *)bt_mesh_ext_calloc(8);
    if (!node) {
        bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return 0;
    }

    node[6] = (uint8_t)(len + 1);
    *(void **)node = (void *)0;
    *(uint16_t *)(node + 4) = (uint16_t)((addr << 1) | (len != 0 ? 1U : 0U));

    if (!list[1]) {
        list[1] = node;
        list[0] = node;
    } else {
        *(uint8_t **)list[1] = node;
        list[1] = node;
    }

    bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
    bt_mesh_lib_log_info("AddDepN:Addr:%04x:Selm:%d", addr, len);
    return 1;
}
