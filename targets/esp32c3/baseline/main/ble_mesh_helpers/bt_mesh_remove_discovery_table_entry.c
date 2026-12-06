/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void *(*sub_ptr_fn)(void *);
typedef void (*sub_void_fn)(void *);

extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

static void *load_fn(uint32_t offset)
{
    void *fn;
    memcpy(&fn, bt_mesh_ext_funcs_get() + offset, sizeof(fn));
    return fn;
}

static void remove_discovery_table_entry_part_0(uint8_t *entry)
{
    bt_mesh_lib_log_info("RmDisc:Src:%04x:Dst:%04x", *(uint16_t *)(entry + 16), *(uint16_t *)(entry + 34));

    sub_ptr_fn get_mutex = (sub_ptr_fn)load_fn(500);
    bt_mesh_ext_r_mutex_lock(get_mutex(*(void **)(entry + 4)));

    sub_ptr_fn get_list = (sub_ptr_fn)load_fn(504);
    uint8_t **list = (uint8_t **)get_list(*(void **)(entry + 4));
    uint8_t *cur = list[0];
    uint8_t *prev = (uint8_t *)0;

    while (cur) {
        if (cur == entry) {
            uint8_t *next = *(uint8_t **)entry;
            uint8_t *tail = list[1];
            if (!prev) {
                list[0] = next;
                if (entry == tail) {
                    list[1] = next;
                }
            } else {
                *(uint8_t **)prev = next;
                if (entry == tail) {
                    list[1] = prev;
                }
            }
            *(void **)entry = (void *)0;
            break;
        }
        prev = cur;
        cur = *(uint8_t **)cur;
    }

    get_mutex = (sub_ptr_fn)load_fn(500);
    bt_mesh_ext_r_mutex_unlock(get_mutex(*(void **)(entry + 4)));

    bt_mesh_timer_free(entry + 44);
    bt_mesh_timer_free(entry + 48);
    bt_mesh_timer_free(entry + 52);
    bt_mesh_timer_free(entry + 60);

    uint8_t *p8 = *(uint8_t **)(entry + 8);
    if (p8) {
        *(uint32_t *)(p8 + 16) = 0;
        bt_mesh_lib_log_debug("ClrFsmDisc:%p", (void *)p8);
    }

    uint8_t *p12 = *(uint8_t **)(entry + 12);
    if (p12) {
        *(uint32_t *)(p12 + 8) = 0;
        bt_mesh_lib_log_debug("ClrFwDisc:%p", (void *)p12);
    }

    sub_void_fn fn496 = (sub_void_fn)load_fn(496);
    fn496(*(void **)(entry + 4));
    bt_mesh_ext_free(entry);
}

int bt_mesh_remove_discovery_table_entry(void *sub)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    sub_ptr_fn get_mutex = (sub_ptr_fn)load_fn(500);
    bt_mesh_ext_r_mutex_lock(get_mutex(sub));

    sub_ptr_fn get_list = (sub_ptr_fn)load_fn(504);
    uint8_t *entry = *(uint8_t **)get_list(sub);
    while (entry) {
        uint8_t *next = *(uint8_t **)entry;
        if (*(void **)(entry + 4)) {
            remove_discovery_table_entry_part_0(entry);
        } else {
            bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
        }
        entry = next;
    }

    get_mutex = (sub_ptr_fn)load_fn(500);
    bt_mesh_ext_r_mutex_unlock(get_mutex(sub));
    return 0;
}
