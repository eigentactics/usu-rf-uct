/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_config_get(void);
extern int bt_mesh_ext_r_mutex_lock(void *mutex);
extern int bt_mesh_ext_r_mutex_unlock(void *mutex);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern int bt_mesh_directed_proxy_server_unicast_match(void *sub, uint16_t addr, uint8_t *flag);
extern int bt_mesh_subnet_bridge_unicast_match(void *sub, uint16_t orig, uint16_t target, uint8_t *flag);
extern void *add_forwarding_table_entry(void *disc, void *a1, void *uar, void *a3);
extern void bt_mesh_timer_submit(void *timer, uint32_t timeout);
extern int send_path_reply(void *disc, void *a1);
extern void remove_forwarding_table_entry(void *entry);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_free(void *ptr);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));

static void remove_discovery_table_entry_part_0(uint8_t *disc)
{
    bt_mesh_lib_log_info("RmDisc:Src:%04x:Dst:%04x", *(uint16_t *)(disc + 16), *(uint16_t *)(disc + 34));
    void **funcs = (void **)bt_mesh_ext_funcs_get();
    void *(*get_mutex)(void *) = (void *(*)(void *))funcs[500 / 4];
    bt_mesh_ext_r_mutex_lock(get_mutex(*(void **)(disc + 4)));

    funcs = (void **)bt_mesh_ext_funcs_get();
    void **(*get_list)(void *) = (void **(*)(void *))funcs[504 / 4];
    void **list = get_list(*(void **)(disc + 4));
    void *head = list[0];
    if (head != NULL) {
        void *prev = NULL;
        void *cur = head;
        while (cur != disc) {
            prev = cur;
            cur = *(void **)cur;
            if (!cur) {
                break;
            }
        }
        if (cur == disc) {
            void *next = *(void **)disc;
            void *tail = list[1];
            if (prev == NULL) {
                list[0] = next;
            } else {
                *(void **)prev = next;
            }
            if (disc == tail) {
                list[1] = prev;
            }
            *(void **)disc = NULL;
        }
    }

    funcs = (void **)bt_mesh_ext_funcs_get();
    get_mutex = (void *(*)(void *))funcs[500 / 4];
    bt_mesh_ext_r_mutex_unlock(get_mutex(*(void **)(disc + 4)));
    bt_mesh_timer_free(disc + 44);
    bt_mesh_timer_free(disc + 48);
    bt_mesh_timer_free(disc + 52);
    bt_mesh_timer_free(disc + 60);

    uint8_t *fsm = *(uint8_t **)(disc + 8);
    if (fsm) {
        *(uint32_t *)(fsm + 16) = 0;
        bt_mesh_lib_log_debug("ClrFsmDisc:%p", (void *)fsm);
    }
    uint8_t *fwd = *(uint8_t **)(disc + 12);
    if (fwd) {
        *(uint32_t *)(fwd + 8) = 0;
        bt_mesh_lib_log_debug("ClrFwDisc:%p", (void *)fwd);
    }

    funcs = (void **)bt_mesh_ext_funcs_get();
    void (*sub_cb)(void *) = (void (*)(void *))funcs[496 / 4];
    sub_cb(*(void **)(disc + 4));
    bt_mesh_ext_free(disc);
}

static void remove_same_forwarding_table_entry_isra_0(uint8_t *entry)
{
    void *sub = *(void **)(entry + 4);
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "remove_same_forwarding_table_entry");
        return;
    }

    void **funcs = (void **)bt_mesh_ext_funcs_get();
    void *(*get_mutex)(void *) = (void *(*)(void *))funcs[536 / 4];
    bt_mesh_ext_r_mutex_lock(get_mutex(*(void **)(entry + 4)));

    funcs = (void **)bt_mesh_ext_funcs_get();
    void **(*get_list)(void *) = (void **(*)(void *))funcs[540 / 4];
    void *cur = get_list(*(void **)(entry + 4))[0];
    while (cur != NULL) {
        void *next = *(void **)cur;
        uint8_t *c = (uint8_t *)cur;
        if ((c[16] & 1) == 0 &&
            *(uint16_t *)(c + 24) == *(uint16_t *)(entry + 24) &&
            *(uint16_t *)(c + 36) == *(uint16_t *)(entry + 36) &&
            c[48] != entry[48]) {
            remove_forwarding_table_entry(cur);
        }
        cur = next;
    }

    funcs = (void **)bt_mesh_ext_funcs_get();
    get_mutex = (void *(*)(void *))funcs[536 / 4];
    bt_mesh_ext_r_mutex_unlock(get_mutex(*(void **)(entry + 4)));
}

void path_reply_delay_timeout(void *timer)
{
    bt_mesh_lib_log_info("Path Reply Delay timer expired");
    uint8_t *disc = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!disc) {
        __assert_func("", 1632, "", "");
    }

    uint8_t *fwd = *(uint8_t **)(disc + 12);
    if (fwd) {
        void *sub = *(void **)(disc + 4);
        if (sub) {
            void **funcs = (void **)bt_mesh_ext_funcs_get();
            void (*fn)(void *) = (void (*)(void *))funcs[532 / 4];
            fn(sub);
        } else {
            bt_mesh_lib_log_warn("Update FDT update_id failed");
        }

        uint8_t *f = *(uint8_t **)(disc + 12);
        uint16_t sec_hop = *(uint16_t *)(disc + 38);
        uint8_t b50 = f[50];
        f[49] = b50;
        *(uint16_t *)(f + 52) |= sec_hop;
        f[50] = (uint8_t)(b50 + 1);
    } else {
        void **funcs = (void **)bt_mesh_ext_funcs_get();
        void *(*get_mutex)(void *) = (void *(*)(void *))funcs[536 / 4];
        bt_mesh_ext_r_mutex_lock(get_mutex(*(void **)(disc + 4)));

        funcs = (void **)bt_mesh_ext_funcs_get();
        void **(*get_list)(void *) = (void **(*)(void *))funcs[540 / 4];
        void *cur = get_list(*(void **)(disc + 4))[0];
        while (cur != NULL) {
            uint8_t *c = (uint8_t *)cur;
            if ((c[16] & 1) == 0 &&
                *(uint16_t *)(c + 24) == *(uint16_t *)(disc + 16) &&
                c[48] == disc[23]) {
                break;
            }
            cur = *(void **)cur;
        }

        funcs = (void **)bt_mesh_ext_funcs_get();
        get_mutex = (void *(*)(void *))funcs[536 / 4];
        bt_mesh_ext_r_mutex_unlock(get_mutex(*(void **)(disc + 4)));

        if (cur != NULL) {
            fwd = (uint8_t *)cur;
        } else {
            uint8_t uar[4] = {0, 0, 0, 0};
            uint8_t dep_flag = 0;
            void *dep_uar = NULL;
            if (*(int16_t *)(disc + 34) > 0) {
                uint8_t match = 0;
                uint32_t cfg = *(uint32_t *)bt_mesh_ext_config_get();
                if (cfg & (1u << 14)) {
                    funcs = (void **)bt_mesh_ext_funcs_get();
                    uint8_t (*fn260)(uint16_t, uint16_t, uint8_t *) = (uint8_t (*)(uint16_t, uint16_t, uint8_t *))funcs[260 / 4];
                    uint16_t net_idx = bt_mesh_ext_sub_get_net_idx(*(void **)(disc + 4));
                    match = fn260(net_idx, *(uint16_t *)(disc + 34), &dep_flag);
                }
                cfg = *(uint32_t *)bt_mesh_ext_config_get();
                if (cfg & (1u << 7)) {
                    match |= (uint8_t)bt_mesh_directed_proxy_server_unicast_match(*(void **)(disc + 4), *(uint16_t *)(disc + 34), &dep_flag);
                }
                cfg = *(uint32_t *)bt_mesh_ext_config_get();
                if (cfg & (1u << 19)) {
                    match |= (uint8_t)bt_mesh_subnet_bridge_unicast_match(*(void **)(disc + 4), *(uint16_t *)(disc + 16), *(uint16_t *)(disc + 34), &dep_flag);
                }
                if (match != 0) {
                    uint16_t d = *(uint16_t *)(disc + 34);
                    uint16_t hdr = (uint16_t)((d << 1) | (dep_flag != 0));
                    uar[0] = (uint8_t)(hdr & 0xffu);
                    uar[1] = (uint8_t)(hdr >> 8);
                    uar[2] = (hdr & 1u) ? (uint8_t)(dep_flag + 1u) : 0;
                    dep_uar = uar;
                }
            }
            fwd = (uint8_t *)add_forwarding_table_entry(disc, NULL, dep_uar, NULL);
            if (!fwd) {
                bt_mesh_lib_log_error("Failed to add forward table entry");
                return;
            }
        }

        *(void **)(disc + 12) = fwd;
        remove_same_forwarding_table_entry_isra_0(fwd);
        bt_mesh_lib_log_info("Start Path Lifetime timer, %ldms", *(uint32_t *)(disc + 28));
        bt_mesh_timer_submit(*(void **)(fwd + 56), *(uint32_t *)(disc + 28));
    }

    if (send_path_reply(disc, NULL)) {
        bt_mesh_lib_log_error("Timeout, failed to send Path Reply");
        remove_forwarding_table_entry(*(void **)(disc + 12));
        if (*(void **)(disc + 4)) {
            remove_discovery_table_entry_part_0(disc);
        } else {
            bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
        }
    }
}
