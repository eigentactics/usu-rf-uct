/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*sub_void_fn)(void *);
typedef void *(*sub_ptr_fn)(void *);
typedef uint32_t (*sub_u32_fn)(void *);
typedef void (*store_fn)(uint8_t, uint32_t, uint32_t, void *, uint32_t);

extern void path_lifetime_timeout(void);
extern void path_echo_timeout(void);
extern void path_echo_reply_timeout(void);

extern int bt_mesh_uar_valid(const void *uar);
extern uint32_t bt_mesh_uar_range_start(const void *uar);
extern uint32_t bt_mesh_uar_selem_count(const void *uar);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern int bt_mesh_timer_alloc(void *timer, void (*cb)(void));
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_mutex_create(void *mutex);
extern void bt_mesh_ext_mutex_free(void *mutex);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern uint32_t bt_mesh_ext_primary_addr(void);
extern uint32_t bt_mesh_ext_elem_count(void);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

void *add_forwarding_table_entry(uint8_t *param, uint8_t *orig_uar, uint8_t *dst_uar, uint8_t *fixed_info)
{
    uint8_t data[32] = {0};

    if (*(uint16_t *)(param + 34) == 0) {
        bt_mesh_lib_log_error("Unassigned dst in discovery table entry");
        return (void *)0;
    }

    if (fixed_info && fixed_info[0]) {
        if (!orig_uar) {
            bt_mesh_lib_log_error("Unicast dst is true, but Path Target not present");
            return (void *)0;
        }
        if (fixed_info[1] && !dst_uar) {
            bt_mesh_lib_log_error("Unicast dst and OBO are true, but Dependent Target not present");
            return (void *)0;
        }
    }

    if (orig_uar && !bt_mesh_uar_valid(orig_uar)) {
        bt_mesh_lib_log_error("Invalid Path Target Address Range (0x%04x, %d)", *(uint16_t *)orig_uar >> 1, orig_uar[2]);
        return (void *)0;
    }

    if (dst_uar && !bt_mesh_uar_valid(dst_uar)) {
        bt_mesh_lib_log_error("Invalid Dependent Target Address Range (0x%04x, %d)", *(uint16_t *)dst_uar >> 1, dst_uar[2]);
        return (void *)0;
    }

    uint8_t *entry = (uint8_t *)bt_mesh_ext_calloc(68);
    if (!entry) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return (void *)0;
    }

    if (bt_mesh_timer_alloc(entry + 56, path_lifetime_timeout)) {
        bt_mesh_ext_free(entry);
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        return (void *)0;
    }

    if (bt_mesh_timer_alloc(entry + 60, path_echo_timeout)) {
        bt_mesh_timer_free(entry + 56);
        bt_mesh_ext_free(entry);
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        return (void *)0;
    }

    if (bt_mesh_timer_alloc(entry + 64, path_echo_reply_timeout)) {
        bt_mesh_timer_free(entry + 56);
        bt_mesh_timer_free(entry + 60);
        bt_mesh_ext_free(entry);
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        return (void *)0;
    }

    bt_mesh_ext_timer_set_user_data(*(void **)(entry + 56), entry);
    bt_mesh_ext_timer_set_user_data(*(void **)(entry + 60), entry);
    bt_mesh_ext_timer_set_user_data(*(void **)(entry + 64), entry);

    void *mutex = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[43]);
    *(void **)(entry + 20) = mutex;
    if (!mutex) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_timer_free(entry + 56);
        bt_mesh_timer_free(entry + 60);
        bt_mesh_timer_free(entry + 64);
        bt_mesh_ext_free(mutex);
        bt_mesh_ext_free(entry);
        return (void *)0;
    }

    bt_mesh_ext_mutex_create(mutex);
    *(uint32_t *)(entry + 28) = 0;
    *(uint32_t *)(entry + 32) = 0;
    *(uint32_t *)(entry + 40) = 0;
    *(uint32_t *)(entry + 44) = 0;

    if (*(void **)(param + 4)) {
        ((sub_void_fn)slot_fn(532))(*(void **)(param + 4));
    } else {
        bt_mesh_lib_log_warn("Update FDT update_id failed");
    }

    *(void **)(entry + 8) = param;
    *(void **)(entry + 4) = *(void **)(param + 4);

    if (*(uint16_t *)(param + 16) == bt_mesh_ext_primary_addr()) {
        uint8_t *p8 = *(uint8_t **)(param + 8);
        *(void **)(entry + 12) = p8;
        if (*(void **)(p8 + 20)) {
            *(uint32_t *)(*(uint8_t **)(p8 + 20) + 12) = 0;
        }
        *(void **)(p8 + 20) = entry;
    }

    entry[16] &= (uint8_t)~3U;
    if (fixed_info) {
        uint32_t bit2 = 0;
        if (fixed_info[0] == 0) {
            bit2 = (*(uint16_t *)(param + 16) == bt_mesh_ext_primary_addr()) ? 1U : 0U;
        }
        entry[16] = (uint8_t)((entry[16] & ~4U) | (bit2 << 2));
    } else {
        entry[16] &= (uint8_t)~4U;
    }

    entry[24] = param[16];
    entry[25] = param[17];
    entry[48] = param[23];
    entry[26] = param[18];

    if (fixed_info && *(uint16_t *)(param + 16) == bt_mesh_ext_primary_addr()) {
        *(uint16_t *)(entry + 52) = 0;
    } else {
        *(uint16_t *)(entry + 52) = *(uint16_t *)(param + 38);
    }

    uint8_t *orig_node = (void *)0;
    if (*(uint16_t *)(param + 20) != 0) {
        uint8_t *node = (uint8_t *)bt_mesh_ext_calloc(8);
        if (!node) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            bt_mesh_ext_mutex_free(*(void **)(entry + 20));
            bt_mesh_ext_free(*(void **)(entry + 20));
            *(void **)(entry + 20) = (void *)0;
            bt_mesh_timer_free(entry + 56);
            bt_mesh_timer_free(entry + 60);
            bt_mesh_timer_free(entry + 64);
            bt_mesh_ext_free(node);
            bt_mesh_ext_free(entry);
            return (void *)0;
        }
        orig_node = node;
        uint8_t p22 = param[22];
        node[6] = (uint8_t)(p22 + 1);
        *(uint16_t *)(node + 4) = (uint16_t)((*(uint16_t *)(param + 20) << 1) | (p22 != 0 ? 1U : 0U));
        bt_mesh_ext_mutex_lock(*(void **)(entry + 20));
        *(void **)node = (void *)0;
        uint8_t *tail = *(uint8_t **)(entry + 32);
        if (!tail) {
            *(void **)(entry + 32) = node;
            *(void **)(entry + 28) = node;
        } else {
            *(void **)tail = node;
            *(void **)(entry + 32) = node;
        }
        bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
    }

    int16_t p34 = *(int16_t *)(param + 34);
    uint16_t f54 = 0;
    if (p34 > 0) {
        if (fixed_info) {
            if (orig_uar) {
                *(uint16_t *)(entry + 36) = (uint16_t)bt_mesh_uar_range_start(orig_uar);
            }
            if (fixed_info[0] == 0) {
                entry[38] = 0;
                f54 = *(uint16_t *)(fixed_info + 2);
            } else {
                entry[38] = (uint8_t)bt_mesh_uar_selem_count(orig_uar);
                if (fixed_info[0] != 0 && fixed_info[1] != 0) {
                    goto alloc_dst_dep;
                }
                f54 = *(uint16_t *)(fixed_info + 2);
            }
        } else {
            *(uint16_t *)(entry + 36) = (uint16_t)bt_mesh_ext_primary_addr();
            if (*(int16_t *)(param + 34) <= 0) {
                entry[38] = 0;
                if (dst_uar) {
                    goto alloc_dst_dep;
                }
            } else {
                entry[38] = (uint8_t)(bt_mesh_ext_elem_count() - 1);
                if (dst_uar) {
                    goto alloc_dst_dep;
                }
            }
        }
    } else {
        *(uint16_t *)(entry + 36) = (uint16_t)p34;
        if (fixed_info) {
            if (fixed_info[0] == 0) {
                entry[38] = 0;
                f54 = *(uint16_t *)(fixed_info + 2);
            } else {
                entry[38] = (uint8_t)bt_mesh_uar_selem_count(orig_uar);
                if (fixed_info[0] != 0 && fixed_info[1] != 0) {
                    goto alloc_dst_dep;
                }
                f54 = *(uint16_t *)(fixed_info + 2);
            }
        } else {
            entry[38] = 0;
            if (dst_uar) {
alloc_dst_dep:
                {
                    uint8_t *node = (uint8_t *)bt_mesh_ext_calloc(8);
                    if (!node) {
                        bt_mesh_lib_log_error("%s, Out of memory", __func__);
                        bt_mesh_ext_mutex_free(*(void **)(entry + 20));
                        bt_mesh_ext_free(*(void **)(entry + 20));
                        *(void **)(entry + 20) = (void *)0;
                        bt_mesh_timer_free(entry + 56);
                        bt_mesh_timer_free(entry + 60);
                        bt_mesh_timer_free(entry + 64);
                        bt_mesh_ext_free(orig_node);
                        bt_mesh_ext_free(entry);
                        return (void *)0;
                    }
                    uint32_t sc = bt_mesh_uar_selem_count(dst_uar);
                    *(uint16_t *)(node + 4) = (uint16_t)((*(uint16_t *)(node + 4) & ~1U) | (sc != 0 ? 1U : 0U));
                    uint32_t rs = bt_mesh_uar_range_start(dst_uar);
                    *(uint16_t *)(node + 4) = (uint16_t)((*(uint16_t *)(node + 4) & 1U) | (rs << 1));
                    node[6] = (uint8_t)(bt_mesh_uar_selem_count(dst_uar) + 1);
                    bt_mesh_ext_mutex_lock(*(void **)(entry + 20));
                    *(void **)node = (void *)0;
                    uint8_t *tail = *(uint8_t **)(entry + 44);
                    if (!tail) {
                        *(void **)(entry + 44) = node;
                        *(void **)(entry + 40) = node;
                    } else {
                        *(void **)tail = node;
                        *(void **)(entry + 44) = node;
                    }
                    bt_mesh_ext_mutex_unlock(*(void **)(entry + 20));
                    if (fixed_info) {
                        f54 = *(uint16_t *)(fixed_info + 2);
                    }
                }
            }
        }
    }

    *(uint16_t *)(entry + 54) = f54;
    entry[50] = 1;
    entry[49] = 0;

    bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(*(void **)(param + 4)));
    uint8_t **fwd_list = (uint8_t **)((sub_ptr_fn)slot_fn(540))(*(void **)(param + 4));
    *(void **)entry = (void *)0;
    if (!fwd_list[1]) {
        fwd_list[1] = entry;
        fwd_list[0] = entry;
    } else {
        *(uint8_t **)fwd_list[1] = entry;
        fwd_list[1] = entry;
    }
    bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(*(void **)(param + 4)));

    *(uint32_t *)(data + 0) = 1;
    uint16_t d4 = *(uint16_t *)(data + 4);
    uint8_t len1 = entry[26];
    d4 = (uint16_t)((d4 & 1U) | (*(uint16_t *)(entry + 24) << 1));
    data[6] = len1 ? (uint8_t)(len1 + 1U) : 0U;
    d4 = (uint16_t)((d4 & ~1U) | (len1 != 0 ? 1U : 0U));
    *(uint16_t *)(data + 4) = d4;

    uint16_t d8 = *(uint16_t *)(data + 8);
    uint8_t len2 = entry[38];
    d8 = (uint16_t)((d8 & 1U) | (*(uint16_t *)(entry + 36) << 1));
    data[10] = len2 ? (uint8_t)(len2 + 1U) : 0U;
    d8 = (uint16_t)((d8 & ~1U) | (len2 != 0 ? 1U : 0U));
    *(uint16_t *)(data + 8) = d8;

    uint32_t e16 = *(uint32_t *)(entry + 16);
    uint8_t f28 = data[28];
    f28 = (uint8_t)((f28 & 0xfcU) | (e16 & 1U) | (e16 & 2U));
    f28 = (uint8_t)((f28 & ~4U) | (e16 & 4U));
    data[28] = f28;
    data[29] = entry[48];
    data[30] = entry[50];
    *(uint32_t *)(data + 12) = 0;
    *(uint32_t *)(data + 16) = 0;
    *(uint32_t *)(data + 20) = 0;
    *(uint32_t *)(data + 24) = 0;

    bt_mesh_lib_log_info("DFTChge:Act:%d:Src:%04x:Dst:%04x", 1, *(uint16_t *)(entry + 24), *(uint16_t *)(entry + 36));
    uint8_t cfg86 = bt_mesh_ext_config_get()[86];
    ((store_fn)slot_fn(696))(cfg86, 0, 0, data, 32);
    bt_mesh_lib_log_info("FwEntryAdd:%p:Src:%04x:Dst:%04x:Fn:%d", entry, *(uint16_t *)(entry + 24), *(uint16_t *)(entry + 36), entry[48]);
    return entry;
}
