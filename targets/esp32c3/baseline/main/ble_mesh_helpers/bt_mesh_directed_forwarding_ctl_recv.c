/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct fsm_slist {
    void *head;
    void *tail;
};

struct net_buf_simple_state {
    uint16_t offset;
    uint16_t len;
};

struct bt_mesh_uar {
    uint16_t len_present : 1;
    uint16_t range_start : 15;
    uint8_t range_length;
};

struct disc_table_param {
    void *sub;
    uint16_t orig;
    uint8_t orig_dep_cnt;
    uint8_t is_orig_owner;
    uint16_t dep_orig;
    uint8_t dep_orig_cnt;
    uint8_t disc_id;
    uint32_t lifetime_ms;
    uint8_t flags;
    uint8_t metric;
    uint16_t dst;
    uint16_t prev_hop;
    uint16_t bearer;
};

struct fixed_fwd_info {
    uint8_t orig_dep;
    uint8_t dst_dep;
    uint16_t bearer;
};

struct dep_node_update_info {
    uint8_t add;
    uint8_t pad;
    uint16_t orig;
    uint16_t uar_flags;
    uint8_t selem_p1;
    uint8_t pad2;
};

struct ctl_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *buf;
};

typedef void *(*sub_ptr_fn)(void *);
typedef void (*sub_void_fn)(void *);
typedef uint32_t (*sub_u32_fn)(void *);
typedef int32_t (*sub_i32_fn)(void *);
typedef uint32_t (*proxy_u16_fn)(uint32_t, uint32_t);

extern void *fsm_mutex;
extern struct fsm_slist fsm_list;
extern const uint8_t path_echo_reply_send_cb[];

extern void path_monitor_timeout(void);
extern void power_up_monitor_timeout(void);
extern void path_discovery_retry_timeout(void);
extern void path_use_timeout(void);

extern int __assert_func(const char *file, int line, const char *func, const char *expr);
extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern uint32_t bt_mesh_ext_net_rx_get_recv_cred(void *rx);
extern uint32_t bt_mesh_ext_net_rx_get_recv_dst(void *rx);
extern uint32_t bt_mesh_ext_net_rx_get_recv_ttl(void *rx);
extern int32_t bt_mesh_ext_net_rx_get_recv_rssi(void *rx);
extern uint32_t bt_mesh_ext_net_rx_get_net_if(void *rx);
extern uint32_t bt_mesh_ext_net_rx_get_addr(void *rx);
extern void *bt_mesh_ext_net_rx_get_sub(void *rx);
extern uint32_t bt_mesh_ext_primary_addr(void);
extern void *bt_mesh_ext_elem_find(uint32_t addr);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void bt_mesh_ext_buf_simple_save(void *buf, void *state);
extern void bt_mesh_ext_buf_simple_restore(void *buf, void *state);
extern uint32_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint32_t bt_mesh_ext_buf_simple_pull_be16(void *buf);
extern void *bt_mesh_ext_buf_simple_pull_mem(void *buf, uint32_t len);
extern void bt_mesh_ext_buf_simple_add_be16(void *buf, uint32_t val);
extern uint32_t bt_mesh_raw_uar_size_be(void *data);
extern uint32_t bt_mesh_raw_uar_len_present_be(void *data);
extern uint32_t bt_mesh_raw_uar_range_start_be(void *data);
extern uint32_t bt_mesh_raw_uar_range_length(void *data);
extern uint32_t bt_mesh_raw_uar_selem_count_be(void *data);
extern uint32_t bt_mesh_uar_range_start(void *uar);
extern uint32_t bt_mesh_uar_selem_count(void *uar);
extern int bt_mesh_addr_in_uar(void *uar, uint32_t addr);
extern int32_t bt_mesh_default_rssi_threshold_get(void);
extern int32_t bt_mesh_rssi_margin_get(void);
extern uint32_t bt_mesh_subnet_bridge_state_get(void);
extern uint32_t bt_mesh_subnet_bridge_match(void *sub, uint32_t addr);
extern uint32_t bt_mesh_directed_proxy_server_match(void *sub, uint32_t addr);
extern uint32_t bt_mesh_direct_ctl_net_transmit_get(void);
extern void bt_mesh_ext_rand(void *buf, uint32_t len);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern int bt_mesh_timer_alloc(void *timer, void (*cb)(void));
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern uint32_t bt_mesh_timer_remaining_get(void *timer);
extern void bt_mesh_timer_cancel(void *timer);
extern void bt_mesh_timer_submit(void *timer, uint32_t ms);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint32_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint32_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint32_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *ctx, uint32_t cred);
extern void bt_mesh_ext_net_tx_set_sub(void *tx, void *sub);
extern void bt_mesh_ext_net_tx_set_ctx(void *tx, void *ctx);
extern void bt_mesh_ext_net_tx_set_src(void *tx, uint32_t src);
extern void bt_mesh_ext_net_tx_set_xmit(void *tx, uint32_t xmit);
extern int bt_mesh_ext_ctl_send(void *tx, uint32_t op, void *data, uint32_t len, const void *cb, void *cb_data);
extern const char *bt_hex(const void *buf, uint32_t len);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

extern void *add_discovery_table_entry(void *param);
extern void *add_forwarding_table_entry(void *sub, void *orig_uar, void *dst_uar, void *fixed_info);
extern void remove_forwarding_table_entry(void *entry);
extern int forwarding_table_entry_path_match(void *entry, uint32_t orig, uint32_t dst);
extern void *find_path_origin_fsm(void *sub, uint32_t dst);
extern void path_origin_fsm_loop(void *fsm, uint32_t event);
extern int find_and_add_dependent_node(void *entry, uint32_t uar, uint32_t uar_type, uint32_t op_type, uint8_t *dep_added);
extern int find_and_remove_dependent_node(void *entry, uint32_t uar, uint32_t uar_type);
extern int send_dep_node_update(void *sub, void *info);
extern int send_path_reply(void *disc_entry, void *buf);
extern int send_path_cfm(void *fwd_entry, void *buf);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

static uint32_t path_lifetime_ms(uint32_t code)
{
    switch (code & 3U) {
    case 2U:
        return 0x5265c00U;
    case 3U:
        return 0x337f9800U;
    case 1U:
        return 0x6ddd00U;
    default:
        return 0xafc80U;
    }
}

static int valid_unicast(uint32_t addr)
{
    return ((uint16_t)(addr - 1U) <= 0xfffcU) && (addr != 0xfffbU);
}

static uint8_t *fsm_action_init_part_0(void *sub, uint16_t dst)
{
    uint8_t *fsm = (uint8_t *)bt_mesh_ext_calloc(48);
    if (!fsm) {
        bt_mesh_lib_log_error("%s, Out of memory", "fsm_action_init");
        return (uint8_t *)0;
    }

    if (bt_mesh_timer_alloc(fsm + 32, path_monitor_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", "fsm_action_init");
        bt_mesh_ext_free(fsm);
        return (uint8_t *)0;
    }

    if (bt_mesh_timer_alloc(fsm + 36, power_up_monitor_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", "fsm_action_init");
        bt_mesh_timer_free(fsm + 32);
        bt_mesh_ext_free(fsm);
        return (uint8_t *)0;
    }

    if (bt_mesh_timer_alloc(fsm + 40, path_discovery_retry_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", "fsm_action_init");
        bt_mesh_timer_free(fsm + 36);
        bt_mesh_timer_free(fsm + 32);
        bt_mesh_ext_free(fsm);
        return (uint8_t *)0;
    }

    bt_mesh_lib_log_info("FsmInit:Dst:%04x", dst);
    bt_mesh_ext_timer_set_user_data(*(void **)(fsm + 32), fsm);
    bt_mesh_ext_timer_set_user_data(*(void **)(fsm + 36), fsm);
    bt_mesh_ext_timer_set_user_data(*(void **)(fsm + 40), fsm);

    uint32_t flags = *(const uint32_t *)bt_mesh_ext_config_get();
    if (!(flags & (1U << 22))) {
        if (bt_mesh_timer_alloc(fsm + 44, path_use_timeout)) {
            bt_mesh_lib_log_error("%s, Out of timer", "fsm_action_init");
            bt_mesh_timer_free(fsm + 40);
            bt_mesh_timer_free(fsm + 36);
            bt_mesh_timer_free(fsm + 32);
            bt_mesh_ext_free(fsm);
            return (uint8_t *)0;
        }
        bt_mesh_ext_timer_set_user_data(*(void **)(fsm + 44), fsm);
    }

    *(uint32_t *)(fsm + 8) = 11;
    *(void **)(fsm + 12) = sub;
    *(uint16_t *)(fsm + 30) = dst;
    fsm[24] = 0;

    bt_mesh_ext_r_mutex_lock(fsm_mutex);
    *(void **)fsm = (void *)0;
    if (!fsm_list.tail) {
        fsm_list.tail = fsm;
        fsm_list.head = fsm;
    } else {
        *(void **)fsm_list.tail = fsm;
        fsm_list.tail = fsm;
    }
    bt_mesh_ext_r_mutex_unlock(fsm_mutex);

    return fsm;
}

static void remove_discovery_table_entry_part_0(uint8_t *entry)
{
    bt_mesh_lib_log_info("RmDisc:Src:%04x:Dst:%04x", *(uint16_t *)(entry + 16), *(uint16_t *)(entry + 34));

    bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(500))(*(void **)(entry + 4)));

    uint8_t **list = (uint8_t **)((sub_ptr_fn)slot_fn(504))(*(void **)(entry + 4));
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

    bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(500))(*(void **)(entry + 4)));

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

    ((sub_void_fn)slot_fn(496))(*(void **)(entry + 4));
    bt_mesh_ext_free(entry);
}

static void remove_same_forwarding_table_entry_isra_0(uint8_t *entry)
{
    void *sub = *(void **)(entry + 4);
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "remove_same_forwarding_table_entry");
        return;
    }

    bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
    uint8_t *cur = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
    while (cur) {
        uint8_t *next = *(uint8_t **)cur;
        if (!(cur[16] & 1U) &&
            *(uint16_t *)(cur + 24) == *(uint16_t *)(entry + 24) &&
            *(uint16_t *)(cur + 36) == *(uint16_t *)(entry + 36) &&
            cur[48] != entry[48]) {
            remove_forwarding_table_entry(cur);
        }
        cur = next;
    }
    bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));
}

int bt_mesh_directed_forwarding_ctl_recv(uint32_t ctl_op, void *rx, uint8_t *buf)
{
    struct net_buf_simple_state state;
    uint16_t buf_len;

    switch (ctl_op) {
    case 11: {
        uint32_t cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint32_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
        uint32_t ttl = bt_mesh_ext_net_rx_get_recv_ttl(rx);
        int32_t rssi = bt_mesh_ext_net_rx_get_recv_rssi(rx);
        uint32_t net_if = bt_mesh_ext_net_rx_get_net_if(rx);
        uint32_t rx_addr = bt_mesh_ext_net_rx_get_addr(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (net_if & 253U) {
            bt_mesh_lib_log_warn("Path Request from unexpected net_if %d", net_if);
            return -22;
        }
        if (cred != 2U) {
            bt_mesh_lib_log_warn("Path Request uses invalid credentials %d", cred);
            return -22;
        }
        if (ttl != 0U) {
            bt_mesh_lib_log_error("Invalid TTL 0x%02x", ttl);
            return -22;
        }
        if (dst != 0xfffbU) {
            bt_mesh_lib_log_error("Invalid DST 0x%04x", dst);
            return -22;
        }
        buf_len = *(uint16_t *)(buf + 4);
        if (buf_len <= 6U) {
            bt_mesh_lib_log_error("Too short Path Request (len %d)", buf_len);
            return -22;
        }

        int32_t thr = bt_mesh_default_rssi_threshold_get() + bt_mesh_rssi_margin_get();
        if (rssi < thr) {
            bt_mesh_lib_log_warn("Too weak rssi %d for Path Request", rssi);
            return 0;
        }

        bt_mesh_lib_log_info("Receive Path Request from 0x%04x", rx_addr);
        uint32_t u8 = bt_mesh_ext_buf_simple_pull_u8(buf);
        if (u8 & 1U) {
            bt_mesh_lib_log_error("Prohibited field");
            return -22;
        }
        uint32_t lane_cnt = (u8 >> 4) & 7U;
        uint32_t fwd_num = bt_mesh_ext_buf_simple_pull_u8(buf);
        uint32_t metric = bt_mesh_ext_buf_simple_pull_u8(buf);

        if (lane_cnt != ((sub_u32_fn)slot_fn(436))(sub)) {
            bt_mesh_lib_log_warn("Unsupported path metric type 0x%02x", lane_cnt);
            return 0;
        }

        uint32_t target = bt_mesh_ext_buf_simple_pull_be16(buf);
        if (!valid_unicast(target)) {
            bt_mesh_lib_log_error("Invalid dst 0x%04x in Path Request", target);
            return -22;
        }

        struct bt_mesh_uar orig_uar = {0};
        struct bt_mesh_uar dep_orig_uar = {0};

        uint32_t uar_sz = bt_mesh_raw_uar_size_be(*(void **)buf);
        buf_len = *(uint16_t *)(buf + 4);
        if (buf_len < uar_sz) {
            bt_mesh_lib_log_error("Not enough buffer for path origin (len %d)", buf_len);
            return -22;
        }
        orig_uar.len_present = bt_mesh_raw_uar_len_present_be(*(void **)buf) & 1U;
        orig_uar.range_start = bt_mesh_raw_uar_range_start_be(*(void **)buf);
        if (orig_uar.len_present) {
            uint32_t rlen = bt_mesh_raw_uar_range_length(*(void **)buf);
            orig_uar.range_length = (uint8_t)rlen;
            if (rlen <= 1U) {
                bt_mesh_lib_log_error("Invalid path origin range_length %x", rlen);
                return -22;
            }
            if ((int32_t)(orig_uar.range_start + rlen) >= 0x8000) {
                bt_mesh_lib_log_error("Invalid path origin unicast address 0x%04x or length %d", orig_uar.range_start, rlen);
                return -22;
            }
        }
        bt_mesh_ext_buf_simple_pull_mem(buf, uar_sz);

        uint32_t dep_sz = 0;
        if ((int8_t)u8 < 0) {
            buf_len = *(uint16_t *)(buf + 4);
            if (buf_len <= 1U) {
                bt_mesh_lib_log_error("Too short dependent origin (len %d)", buf_len);
                return -22;
            }
            dep_sz = bt_mesh_raw_uar_size_be(*(void **)buf);
            buf_len = *(uint16_t *)(buf + 4);
            if (buf_len < dep_sz) {
                bt_mesh_lib_log_error("Not enough buffer for dependent origin (len %d)", buf_len);
                return -22;
            }
            dep_orig_uar.len_present = bt_mesh_raw_uar_len_present_be(*(void **)buf) & 1U;
            dep_orig_uar.range_start = bt_mesh_raw_uar_range_start_be(*(void **)buf);
            if (dep_orig_uar.len_present) {
                uint32_t rlen = bt_mesh_raw_uar_range_length(*(void **)buf);
                dep_orig_uar.range_length = (uint8_t)rlen;
                if (rlen <= 1U) {
                    bt_mesh_lib_log_error("Invalid dependent path origin length %d", rlen);
                    return -22;
                }
                if ((int32_t)(dep_orig_uar.range_start + rlen) >= 0x8000) {
                    bt_mesh_lib_log_error("Invalid dependent path origin unicast address 0X%04x or length %d", dep_orig_uar.range_start, rlen);
                    return -22;
                }
            }
        }
        bt_mesh_ext_buf_simple_pull_mem(buf, dep_sz);

        uint32_t orig_start = bt_mesh_uar_range_start(&orig_uar);
        uint8_t *fwd_entry = (uint8_t *)0;

        if (!sub) {
            bt_mesh_lib_log_error("%s, Invalid parameter", "find_forwarding_table_entry_with_path_req");
            if (!((sub_u32_fn)slot_fn(368))((void *)0)) {
                goto check_configs;
            }
            bt_mesh_uar_range_start(&orig_uar);
            bt_mesh_lib_log_error("%s, Invalid parameter", "find_disc_table_entry_with_path_req");
            bt_mesh_lib_log_error("%s, Invalid parameter", "get_disc_table_entry_num");
            orig_start = 0;
            goto check_disc_count;
        }

        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
        uint8_t *cur_fwd = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
        while (cur_fwd) {
            if (!(cur_fwd[16] & 1U) &&
                *(uint16_t *)(cur_fwd + 24) == orig_start &&
                forwarding_table_entry_path_match(cur_fwd, orig_start, target)) {
                fwd_entry = cur_fwd;
                break;
            }
            cur_fwd = *(uint8_t **)cur_fwd;
        }
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));

        if (fwd_entry) {
            uint8_t cur_num = fwd_entry[48];
            /* df.c.o +0x146a..0x147e, +0x1a30: the request is stale (dropped) when its
             * forwarding number is up to 127 behind the entry's, or more than 127 ahead. */
            if (fwd_num != cur_num) {
                int stale = (fwd_num < cur_num) ? ((int32_t)(cur_num - fwd_num) <= 127)
                                                : ((int32_t)(fwd_num - cur_num) > 127);
                if (stale) {
                    bt_mesh_lib_log_warn("Old forward number 0x%02x received, current 0x%02x", fwd_num, cur_num);
                    return 0;
                }
            }
        }

        if (((sub_u32_fn)slot_fn(368))(sub)) {
            orig_start = bt_mesh_uar_range_start(&orig_uar);
            goto search_disc_list;
        }

    check_configs: {
        int proxy_or_bridge = 0;
        if (((*(const uint32_t *)bt_mesh_ext_config_get()) & (1U << 14)) && (((sub_u32_fn)slot_fn(392))(sub) == 1U)) {
            proxy_or_bridge = 1;
        }
        if (!proxy_or_bridge && ((*(const uint32_t *)bt_mesh_ext_config_get()) & 128U) && (((sub_u32_fn)slot_fn(376))(sub) == 1U)) {
            proxy_or_bridge = 1;
        }
        if (!proxy_or_bridge && ((*(const uint32_t *)bt_mesh_ext_config_get()) & (1U << 19)) && (bt_mesh_subnet_bridge_state_get() == 1U)) {
            proxy_or_bridge = 1;
        }

        if (!proxy_or_bridge) {
            if (!bt_mesh_ext_elem_find(target)) {
                bt_mesh_lib_log_warn("All directed functionalities disabled, dst 0x%04x", target);
                return 0;
            }
        } else if (!bt_mesh_ext_elem_find(target)) {
            uint8_t m1 = 0;
            uint32_t m2 = 0;
            uint32_t m3 = 0;
            if (((*(const uint32_t *)bt_mesh_ext_config_get()) & (1U << 14)) && (((sub_u32_fn)slot_fn(392))(sub) == 1U)) {
                proxy_u16_fn fn256 = (proxy_u16_fn)slot_fn(256);
                m1 = (uint8_t)fn256(bt_mesh_ext_sub_get_net_idx(sub), target);
            }
            if (((*(const uint32_t *)bt_mesh_ext_config_get()) & 128U) && (((sub_u32_fn)slot_fn(376))(sub) == 1U)) {
                m2 = bt_mesh_directed_proxy_server_match(sub, target);
            }
            if (((*(const uint32_t *)bt_mesh_ext_config_get()) & (1U << 19)) && (bt_mesh_subnet_bridge_state_get() == 1U)) {
                m3 = bt_mesh_subnet_bridge_match(sub, target);
            }
            if (((uint8_t)(m1 | m2) == 0U) && (m3 == 0U)) {
                bt_mesh_lib_log_warn("Directed friend & proxy both mismatch, dst 0x%04x", target);
                return 0;
            }
        }

        orig_start = bt_mesh_uar_range_start(&orig_uar);
        if (!sub) {
            bt_mesh_lib_log_error("%s, Invalid parameter", "find_disc_table_entry_with_path_req");
            bt_mesh_lib_log_error("%s, Invalid parameter", "get_disc_table_entry_num");
            orig_start = 0;
            goto check_disc_count;
        }
    }

    search_disc_list:
        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(500))(sub));
        uint8_t *disc = *(uint8_t **)((sub_ptr_fn)slot_fn(504))(sub);
        while (disc) {
            if (*(uint16_t *)(disc + 16) == orig_start && disc[23] == fwd_num) {
                break;
            }
            disc = *(uint8_t **)disc;
        }

        if (disc) {
            bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(500))(sub));
            if (metric >= disc[32]) {
                bt_mesh_lib_log_warn("Too large path metric 0x%02x", metric);
                return 0;
            }
            *(uint16_t *)(disc + 36) = (uint16_t)rx_addr;
            disc[32] = (uint8_t)metric;
            *(uint16_t *)(disc + 38) = (uint16_t)(net_if ? 2U : 1U);
            goto update_disc_metric;
        }

        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(500))(sub));

    check_disc_count: {
        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(500))(sub));
        uint8_t *cnt_it = *(uint8_t **)((sub_ptr_fn)slot_fn(504))(sub);
        uint32_t cnt = 0;
        while (cnt_it) {
            cnt = (cnt + 1U) & 0xffU;
            cnt_it = *(uint8_t **)cnt_it;
        }
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(500))(sub));

        if (((sub_u32_fn)slot_fn(468))(sub) == cnt) {
            bt_mesh_lib_log_warn("No free discovery table entry (max %d)", ((sub_u32_fn)slot_fn(468))(sub));
            return 0;
        }

        struct disc_table_param param = {0};
        param.sub = sub;
        param.orig = (uint16_t)bt_mesh_uar_range_start(&orig_uar);
        param.orig_dep_cnt = (uint8_t)bt_mesh_uar_selem_count(&orig_uar);
        param.is_orig_owner = (uint8_t)((u8 >> 7) & 1U);
        uint32_t dep_cnt = 0;
        if ((int8_t)u8 < 0) {
            param.dep_orig = (uint16_t)bt_mesh_uar_range_start(&dep_orig_uar);
            dep_cnt = bt_mesh_uar_selem_count(&dep_orig_uar);
        }
        param.dep_orig_cnt = (uint8_t)dep_cnt;
        param.disc_id = (uint8_t)fwd_num;
        param.lifetime_ms = path_lifetime_ms((u8 >> 2) & 3U);
        param.flags = (uint8_t)(((u8 >> 1) & 1U) << 3 | lane_cnt);
        param.metric = (uint8_t)metric;
        param.dst = (uint16_t)target;
        param.prev_hop = (uint16_t)rx_addr;
        param.bearer = (uint16_t)(net_if ? 2U : 1U);

        disc = (uint8_t *)add_discovery_table_entry(&param);
        if (disc && fwd_entry && fwd_entry[48] == fwd_num) {
            *(void **)(disc + 12) = fwd_entry;
        }
        if (!disc) {
            bt_mesh_lib_log_error("Failed to add discovery table entry");
            return -5;
        }

        uint32_t disc_timeout = ((u8 >> 1) & 1U) ? 30000U : 5000U;
        bt_mesh_lib_log_info("Start Path Discovery timer, %ldms", disc_timeout);
        bt_mesh_timer_submit(*(void **)(disc + 44), disc_timeout);
        metric = disc[32];
    }

    update_disc_metric: {
        uint8_t path_metric = (uint8_t)(metric + 1U);
        if (fwd_entry && fwd_entry[48] == fwd_num) {
            path_metric = (uint8_t)(path_metric + fwd_entry[50]);
        }
        disc[56] = path_metric;

        uint32_t is_target = 0;
        if (bt_mesh_ext_elem_find(target)) {
            is_target = 1;
            goto schedule_path_reply;
        }

        if (((*(const uint32_t *)bt_mesh_ext_config_get()) & (1U << 14)) && (((sub_u32_fn)slot_fn(392))(sub) == 1U)) {
            proxy_u16_fn fn256 = (proxy_u16_fn)slot_fn(256);
            if (fn256(bt_mesh_ext_sub_get_net_idx(sub), target)) {
                is_target = 1;
                goto schedule_path_reply;
            }
        }
        if (((*(const uint32_t *)bt_mesh_ext_config_get()) & 128U) && (((sub_u32_fn)slot_fn(376))(sub) == 1U)) {
            if (bt_mesh_directed_proxy_server_match(sub, target)) {
                is_target = 1;
                goto schedule_path_reply;
            }
        }
        if (((*(const uint32_t *)bt_mesh_ext_config_get()) & (1U << 19)) && (bt_mesh_subnet_bridge_state_get() == 1U)) {
            is_target = bt_mesh_subnet_bridge_match(sub, target);
            if (is_target) {
                goto schedule_path_reply;
            }
        }
        goto submit_req_tx_timer;

    schedule_path_reply:
        bt_mesh_lib_log_info("Path target with dst 0x%04x", target);
        int32_t reply_wait = 500;
        if ((int16_t)target <= 0) {
            int32_t r = 0;
            bt_mesh_ext_rand(&r, 4);
            reply_wait += r % 500;
        }
        bt_mesh_lib_log_info("Start Path Reply Delay timer, %ldms", reply_wait);
        bt_mesh_timer_submit(*(void **)(disc + 52), (uint32_t)reply_wait);
        is_target = 1;

    submit_req_tx_timer:
        if (bt_mesh_timer_remaining_get(*(void **)(disc + 60)) != 0U) {
            return 0;
        }
        if (((sub_u32_fn)slot_fn(368))(sub) == 1U) {
            if (is_target && ((uint16_t)(target - 0x8000U) > 0x7effU)) {
                return 0;
            }
            int32_t r = 0;
            bt_mesh_ext_rand(&r, 4);
            int32_t delay = (r % 30) + 150;
            bt_mesh_lib_log_info("Start Path Request Delay timer, %ldms", delay);
            bt_mesh_timer_submit(*(void **)(disc + 60), (uint32_t)delay);
        }
        return 0;
    }
    }

    case 12: {
        uint32_t cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint32_t net_if = bt_mesh_ext_net_rx_get_net_if(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (net_if & 253U) {
            bt_mesh_lib_log_warn("Path Reply from unexpected net_if %d", net_if);
            return -22;
        }
        if (cred != 2U) {
            bt_mesh_lib_log_warn("Path Reply uses invalid credentials %d", cred);
            return -22;
        }
        buf_len = *(uint16_t *)(buf + 4);
        if (buf_len <= 3U) {
            bt_mesh_lib_log_error("Too short Path Reply (len %d)", buf_len);
            return -22;
        }

        bt_mesh_lib_log_info("Receive Path Reply from 0x%04x", bt_mesh_ext_net_rx_get_addr(rx));
        bt_mesh_ext_buf_simple_save(buf, &state);

        uint32_t u8 = bt_mesh_ext_buf_simple_pull_u8(buf);
        if (u8 & 31U) {
            bt_mesh_lib_log_error("Prohibited value set, len %u", *(uint16_t *)(buf + 4));
            return -22;
        }
        uint32_t orig = bt_mesh_ext_buf_simple_pull_be16(buf);
        uint32_t disc_id = bt_mesh_ext_buf_simple_pull_u8(buf);

        struct bt_mesh_uar dep_orig_uar = {0};
        struct bt_mesh_uar dep_dst_uar = {0};

        uint32_t sz = 0;
        if ((int8_t)u8 < 0) {
            sz = bt_mesh_raw_uar_size_be(*(void **)buf);
            buf_len = *(uint16_t *)(buf + 4);
            if (buf_len < sz) {
                bt_mesh_lib_log_error("Not enough buffer for Path Target (len %d)", buf_len);
                return -22;
            }
            dep_orig_uar.len_present = bt_mesh_raw_uar_len_present_be(*(void **)buf) & 1U;
            dep_orig_uar.range_start = bt_mesh_raw_uar_range_start_be(*(void **)buf);
            if (dep_orig_uar.len_present) {
                dep_orig_uar.range_length = (uint8_t)bt_mesh_raw_uar_range_length(*(void **)buf);
            }
        }
        bt_mesh_ext_buf_simple_pull_mem(buf, sz);

        uint32_t dst_dep_present = (u8 >> 6) & 1U;
        uint32_t sz2 = 0;
        if (dst_dep_present) {
            buf_len = *(uint16_t *)(buf + 4);
            if (buf_len <= 1U) {
                bt_mesh_lib_log_error("Too short Dependent Target (len %d)", buf_len);
                return -22;
            }
            sz2 = bt_mesh_raw_uar_size_be(*(void **)buf);
            buf_len = *(uint16_t *)(buf + 4);
            if (buf_len < sz2) {
                bt_mesh_lib_log_error("Not enough buffer for dependent target (len %d)", buf_len);
                return -22;
            }
            dep_dst_uar.len_present = bt_mesh_raw_uar_len_present_be(*(void **)buf) & 1U;
            dep_dst_uar.range_start = bt_mesh_raw_uar_range_start_be(*(void **)buf);
            if (dep_dst_uar.len_present) {
                dep_dst_uar.range_length = (uint8_t)bt_mesh_raw_uar_range_length(*(void **)buf);
            }
        }
        bt_mesh_ext_buf_simple_pull_mem(buf, sz2);

        uint32_t bearer = net_if ? 2U : 1U;
        struct bt_mesh_uar *dep_orig_ptr = ((int8_t)u8 < 0) ? &dep_orig_uar : (struct bt_mesh_uar *)0;
        struct bt_mesh_uar *dep_dst_ptr = dst_dep_present ? &dep_dst_uar : (struct bt_mesh_uar *)0;

        if (!sub) {
            bt_mesh_lib_log_error("%s, Invalid parameter", "find_disc_table_entry_with_path_reply");
            bt_mesh_lib_log_warn("Discovery table entry not found, ignore Path Reply");
            return 0;
        }

        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(500))(sub));
        uint8_t *disc = *(uint8_t **)((sub_ptr_fn)slot_fn(504))(sub);
        while (disc) {
            if (*(uint16_t *)(disc + 16) == orig && disc[23] == disc_id) {
                uint16_t d_dst = *(uint16_t *)(disc + 34);
                if ((uint16_t)(d_dst - 0x8000U) <= 0x7effU) {
                    break;
                }
                if ((int16_t)d_dst > 0) {
                    if (dep_orig_ptr && bt_mesh_addr_in_uar(dep_orig_ptr, d_dst)) {
                        break;
                    }
                    if (dep_dst_ptr && bt_mesh_addr_in_uar(dep_dst_ptr, d_dst)) {
                        break;
                    }
                }
            }
            disc = *(uint8_t **)disc;
        }

        if (!disc) {
            bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(500))(sub));
            bt_mesh_lib_log_warn("Discovery table entry not found, ignore Path Reply");
            return 0;
        }

        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(500))(sub));
        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
        uint8_t *fwd = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
        while (fwd) {
            if (*(uint16_t *)(fwd + 24) == orig && fwd[48] == disc_id) {
                break;
            }
            fwd = *(uint8_t **)fwd;
        }
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));

        if (!fwd) {
            struct fixed_fwd_info fixed = {0};
            fixed.orig_dep = (uint8_t)((u8 >> 7) & 1U);
            fixed.dst_dep = (uint8_t)dst_dep_present;
            fixed.bearer = (uint16_t)bearer;

            fwd = (uint8_t *)add_forwarding_table_entry(disc, dep_orig_ptr, dep_dst_ptr, &fixed);
            if (!fwd) {
                bt_mesh_lib_log_error("Failed to add forward table entry");
                return -5;
            }
            remove_same_forwarding_table_entry_isra_0(fwd);
            uint32_t lt = *(uint32_t *)(disc + 28);
            bt_mesh_lib_log_info("Start Path Lifetime timer, %ldms", lt);
            bt_mesh_timer_submit(*(void **)(fwd + 56), lt);
        } else {
            uint8_t *old_fwd = *(uint8_t **)(disc + 12);
            if (old_fwd && old_fwd != fwd) {
                bt_mesh_lib_log_error("Different forwarding table entries (%p, %p)", (void *)old_fwd, (void *)fwd);
                return -5;
            }
            ((sub_void_fn)slot_fn(532))(sub);
            if (*(uint16_t *)(fwd + 24) != bt_mesh_ext_primary_addr()) {
                *(uint16_t *)(fwd + 52) |= *(uint16_t *)(disc + 38);
            }
            *(uint16_t *)(fwd + 54) |= (uint16_t)bearer;
            if (bt_mesh_timer_remaining_get(*(void **)(disc + 44)) != 0U && disc[40] == 0U) {
                fwd[49] = fwd[50];
                fwd[50] = (uint8_t)(fwd[50] + 1U);
            }
        }

        if (!*(void **)(disc + 12)) {
            *(void **)(disc + 12) = fwd;
        }
        if (bt_mesh_timer_remaining_get(*(void **)(disc + 44)) != 0U && disc[40] != 0U) {
            bt_mesh_lib_log_warn("Not the first received Path Reply");
            return 0;
        }
        disc[40] = 1;

        if (orig == bt_mesh_ext_primary_addr()) {
            bt_mesh_lib_log_info("Path lane established");
            if ((u8 >> 5) & 1U) {
                uint8_t *dfwd = *(uint8_t **)(disc + 12);
                dfwd[16] |= 2U;
                if (send_path_cfm(fwd, (void *)0)) {
                    bt_mesh_lib_log_error("Reply received, failed to send Path Confirmation");
                }
            }
            if (bt_mesh_timer_remaining_get(*(void **)(fwd + 60)) == 0U) {
                uint32_t pct = ((int8_t)u8 < 0) ? ((sub_u32_fn)slot_fn(552))(sub) : ((sub_u32_fn)slot_fn(560))(sub);
                if (pct) {
                    uint32_t lt = *(uint32_t *)(disc + 28);
                    pct = ((int8_t)u8 < 0) ? ((sub_u32_fn)slot_fn(552))(sub) : ((sub_u32_fn)slot_fn(560))(sub);
                    uint32_t echo_ms = (uint32_t)(((int32_t)(pct * lt)) / 100);
                    if (echo_ms >= 1U && echo_ms <= 0xfffffffeU) {
                        bt_mesh_lib_log_info("Start Path Echo timer, %ldms", echo_ms);
                        bt_mesh_timer_submit(*(void **)(fwd + 60), echo_ms);
                    }
                }
            }
            if (bt_mesh_timer_remaining_get(*(void **)(disc + 44)) != 0U) {
                bt_mesh_timer_cancel(*(void **)(disc + 44));
                bt_mesh_timer_submit(*(void **)(disc + 44), 0U);
            }
            return 0;
        }

        bt_mesh_ext_buf_simple_restore(buf, &state);
        int err = send_path_reply(disc, buf);
        if (err) {
            bt_mesh_lib_log_error("Received, failed to send Path Reply");
            remove_forwarding_table_entry(fwd);
            if (*(void **)(disc + 4)) {
                remove_discovery_table_entry_part_0(disc);
            } else {
                bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
            }
        }
        return err;
    }

    case 13: {
        uint32_t cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint32_t net_if = bt_mesh_ext_net_rx_get_net_if(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (net_if & 253U) {
            bt_mesh_lib_log_warn("Path Confirmation from unexpected net_if %d", net_if);
            return -22;
        }
        if (cred != 2U) {
            bt_mesh_lib_log_warn("Path Confirmation uses invalid credentials %d", cred);
            return -22;
        }
        buf_len = *(uint16_t *)(buf + 4);
        if (buf_len != 4U) {
            bt_mesh_lib_log_error("Mismatch Path Confirmation (len %d)", buf_len);
            return -22;
        }

        bt_mesh_lib_log_info("Receive Path Confirmation from 0x%04x", bt_mesh_ext_net_rx_get_addr(rx));
        bt_mesh_ext_buf_simple_save(buf, &state);

        uint32_t orig = bt_mesh_ext_buf_simple_pull_be16(buf);
        uint32_t dst = bt_mesh_ext_buf_simple_pull_be16(buf);

        if (!sub) {
            bt_mesh_lib_log_error("%s, Invalid parameter", "find_forwarding_table_entry_with_path_cfm");
            bt_mesh_lib_log_warn("Forward table entry not found, ignore Path Confirmation");
            return 0;
        }

        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
        uint8_t *fwd = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
        while (fwd) {
            if (!(fwd[16] & 1U) &&
                *(uint16_t *)(fwd + 24) == orig &&
                *(uint16_t *)(fwd + 36) == dst) {
                break;
            }
            fwd = *(uint8_t **)fwd;
        }
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));

        if (!fwd) {
            bt_mesh_lib_log_warn("Forward table entry not found, ignore Path Confirmation");
            return 0;
        }

        if ((fwd[16] & 2U) && (dst == bt_mesh_ext_primary_addr())) {
            bt_mesh_lib_log_warn("Path target with backward path validated");
            return 0;
        }

        uint8_t *p8 = *(uint8_t **)(fwd + 8);
        if (!p8) {
            bt_mesh_lib_log_warn("Empty discovery table entry, path origin 0x%04x, forward number 0x%02x", orig, fwd[48]);
            return -5;
        }
        if (p8[41]) {
            bt_mesh_lib_log_info("Path Confirmation has already been sent");
            return 0;
        }
        if (!(fwd[16] & 2U)) {
            fwd[16] |= 2U;
        }
        ((sub_void_fn)slot_fn(532))(sub);

        if (dst == bt_mesh_ext_primary_addr()) {
            return 0;
        }

        bt_mesh_ext_buf_simple_restore(buf, &state);
        int err = send_path_cfm(fwd, buf);
        if (err) {
            bt_mesh_lib_log_error("Confirmation received, failed to send Path Confirmation");
        }
        return err;
    }

    case 14: {
        uint32_t cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint32_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
        uint32_t ttl = bt_mesh_ext_net_rx_get_recv_ttl(rx);
        uint32_t net_if = bt_mesh_ext_net_rx_get_net_if(rx);
        uint32_t rx_addr = bt_mesh_ext_net_rx_get_addr(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (net_if & 253U) {
            bt_mesh_lib_log_warn("Path Echo Request from unexpected net_if %d", net_if);
            return -22;
        }
        if (cred != 2U) {
            bt_mesh_lib_log_warn("Path Echo Request uses invalid credentials %d", cred);
            return -22;
        }
        if (ttl != 127U) {
            bt_mesh_lib_log_warn("Path Echo Request uses invalid TTL %d", ttl);
            return -22;
        }
        buf_len = *(uint16_t *)(buf + 4);
        if (buf_len != 0U) {
            bt_mesh_lib_log_error("Mismatch Path Echo Request (len %d)", buf_len);
            return -22;
        }
        if (!valid_unicast(dst)) {
            bt_mesh_lib_log_warn("Invalid dst 0x%04x of Path Echo Request", dst);
            return -22;
        }

        bt_mesh_lib_log_info("Receive Path Echo Request from 0x%04x", rx_addr);
        if (!sub) {
            bt_mesh_lib_log_error("%s, Invalid parameter", "find_forwarding_table_entry_with_path_echo_req");
            bt_mesh_lib_log_warn("Forward table entry not found, ignore Path Echo Request");
            return 0;
        }

        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
        uint8_t *fwd = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
        while (fwd) {
            if (!(fwd[16] & 1U) &&
                *(uint16_t *)(fwd + 24) == rx_addr &&
                *(uint16_t *)(fwd + 36) == dst) {
                break;
            }
            fwd = *(uint8_t **)fwd;
        }
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));

        if (!fwd) {
            bt_mesh_lib_log_warn("Forward table entry not found, ignore Path Echo Request");
            return 0;
        }

        uint8_t raw_buf[2] = {0};
        struct ctl_buf sbuf;
        sbuf.data = raw_buf;
        sbuf.len = 0;
        sbuf.size = 2;
        sbuf.buf = raw_buf;

        if (!*(void **)(fwd + 4)) {
            bt_mesh_lib_log_error("%s, Invalid parameter", "send_path_echo_reply");
            bt_mesh_lib_log_error("Failed to send Path Echo Reply");
            return -22;
        }

        bt_mesh_ext_buf_simple_add_be16(&sbuf, dst);

        void *ctx = bt_mesh_ext_calloc(*(const uint8_t *)(bt_mesh_ext_config_get() + 42));
        if (!ctx) {
            bt_mesh_lib_log_error("%s, Out of memory", "send_path_echo_reply");
            bt_mesh_lib_log_error("Failed to send Path Echo Reply");
            return -12;
        }

        void *tx = bt_mesh_ext_calloc(*(const uint8_t *)(bt_mesh_ext_config_get() + 38));
        if (!tx) {
            bt_mesh_lib_log_error("%s, Out of memory", "send_path_echo_reply");
            bt_mesh_ext_free(ctx);
            bt_mesh_lib_log_error("Failed to send Path Echo Reply");
            return -12;
        }

        bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xffffU);
        bt_mesh_ext_msg_ctx_set_addr(ctx, *(uint16_t *)(fwd + 24));
        bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 127U);
        bt_mesh_ext_msg_ctx_set_send_cred(ctx, fwd[16] & 2U);

        bt_mesh_ext_net_tx_set_sub(tx, *(void **)(fwd + 4));
        bt_mesh_ext_net_tx_set_ctx(tx, ctx);
        bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());
        bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

        int err = bt_mesh_ext_ctl_send(tx, 15U, sbuf.data, sbuf.len, path_echo_reply_send_cb, fwd);
        bt_mesh_ext_free(ctx);
        bt_mesh_ext_free(tx);
        if (err) {
            bt_mesh_lib_log_error("Failed to send Path Echo Reply");
        }
        return err;
    }

    case 15: {
        uint32_t cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint32_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
        uint32_t net_if = bt_mesh_ext_net_rx_get_net_if(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (net_if & 253U) {
            bt_mesh_lib_log_warn("Path Echo Reply from unexpected net_if %d", net_if);
            return -22;
        }
        if (cred & 253U) {
            bt_mesh_lib_log_warn("Path Echo Reply uses invalid credentials %d", cred);
            return -22;
        }
        buf_len = *(uint16_t *)(buf + 4);
        if (buf_len != 2U) {
            bt_mesh_lib_log_error("Mismatch Path Echo Reply (len %d)", buf_len);
            return -22;
        }

        uint32_t orig = bt_mesh_ext_buf_simple_pull_be16(buf);
        if (!valid_unicast(orig)) {
            bt_mesh_lib_log_error("Invalid dst 0x%04x in Path Echo Reply", orig);
            return -22;
        }

        bt_mesh_lib_log_info("Receive Path Echo Reply from 0x%04x", bt_mesh_ext_net_rx_get_addr(rx));
        if (!sub) {
            bt_mesh_lib_log_error("%s, Invalid parameter", "find_forwarding_table_entry_with_path_echo_reply");
            bt_mesh_lib_log_warn("Forward table entry not found, ignore Path Echo Reply");
            return 0;
        }

        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
        uint8_t *fwd = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
        while (fwd) {
            if (!(fwd[16] & 1U) &&
                *(uint16_t *)(fwd + 24) == dst &&
                *(uint16_t *)(fwd + 36) == orig) {
                if ((cred == 2U) == ((fwd[16] & 2U) != 0U)) {
                    break;
                }
            }
            fwd = *(uint8_t **)fwd;
        }
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));

        if (!fwd) {
            bt_mesh_lib_log_warn("Forward table entry not found, ignore Path Echo Reply");
            return 0;
        }

        if (bt_mesh_timer_remaining_get(*(void **)(fwd + 64)) == 0U) {
            bt_mesh_lib_log_warn("Inactive timer, ignore Path Echo Reply");
            return 0;
        }

        bt_mesh_timer_cancel(*(void **)(fwd + 64));
        path_origin_fsm_loop(*(void **)(fwd + 12), 6U);

        uint32_t pct;
        if ((int16_t)orig > 0) {
            pct = ((sub_u32_fn)slot_fn(552))(sub);
            if (!pct) {
                return 0;
            }
            uint32_t lt = path_lifetime_ms(((sub_u32_fn)slot_fn(444))(sub));
            pct = ((sub_u32_fn)slot_fn(552))(sub);
            uint32_t ms = (uint32_t)(((uint64_t)(pct * lt) * 0x51eb851fULL) >> 37);
            if (ms >= 1U && ms <= 0xfffffffeU) {
                bt_mesh_lib_log_info("Start Path Echo timer, %ldms", ms);
                bt_mesh_timer_submit(*(void **)(fwd + 60), ms);
            }
        } else {
            pct = ((sub_u32_fn)slot_fn(560))(sub);
            if (!pct) {
                return 0;
            }
            uint32_t lt = path_lifetime_ms(((sub_u32_fn)slot_fn(444))(sub));
            pct = ((sub_u32_fn)slot_fn(560))(sub);
            uint32_t ms = (uint32_t)(((uint64_t)(pct * lt) * 0x51eb851fULL) >> 37);
            if (ms >= 1U && ms <= 0xfffffffeU) {
                bt_mesh_lib_log_info("Start Path Echo timer, %ldms", ms);
                bt_mesh_timer_submit(*(void **)(fwd + 60), ms);
            }
        }
        return 0;
    }

    case 16: {
        uint32_t cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint32_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
        uint32_t ttl = bt_mesh_ext_net_rx_get_recv_ttl(rx);
        uint32_t net_if = bt_mesh_ext_net_rx_get_net_if(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (net_if & 253U) {
            bt_mesh_lib_log_warn("Dependent Node Update from unexpected net_if %d", net_if);
            return -22;
        }
        if (cred != 2U) {
            bt_mesh_lib_log_warn("Dependent Node Update uses invalid credentials %d", cred);
            return -22;
        }
        if (ttl != 0U) {
            bt_mesh_lib_log_warn("Dependent Node Update uses invalid TTL %d", ttl);
            return -22;
        }
        if (dst != 0xfffbU) {
            bt_mesh_lib_log_warn("Dependent Node Update uses invalid DST %d", dst);
            return -22;
        }
        buf_len = *(uint16_t *)(buf + 4);
        if ((uint16_t)(buf_len - 5U) > 1U) {
            bt_mesh_lib_log_error("Mismatch Dependent Node Update (len %d)", buf_len);
            return -22;
        }

        bt_mesh_lib_log_info("Receive Dependent Node Update from 0x%04x", bt_mesh_ext_net_rx_get_addr(rx));
        uint32_t u8 = bt_mesh_ext_buf_simple_pull_u8(buf);
        uint32_t orig = bt_mesh_ext_buf_simple_pull_be16(buf);
        uint32_t uar_sz = bt_mesh_raw_uar_size_be(*(void **)buf);
        buf_len = *(uint16_t *)(buf + 4);
        if (uar_sz != buf_len) {
            bt_mesh_lib_log_warn("Invalid dependent node:%s", bt_hex(*(void **)buf, buf_len));
            return -22;
        }

        uint32_t start = bt_mesh_raw_uar_range_start_be(*(void **)buf);
        uint32_t selem = bt_mesh_raw_uar_selem_count_be(*(void **)buf);
        if (selem != 0U && ((int32_t)(start + selem) > 0x7ffe)) {
            bt_mesh_lib_log_error("Invalid dependent node unicast address range (0x%04x, %d)", start, selem + 1U);
            return -22;
        }

        /* df.c.o +0x6ec: retail goes straight to funcs[536](sub); rx->sub is
         * always set for a received control message. */
        uint8_t dep_added = 0;
        int res = 0;
        int8_t add_flag = (int8_t)u8;

        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
        uint8_t *fwd = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
        while (fwd) {
            if (!(fwd[16] & 1U)) {
                if (*(uint16_t *)(fwd + 24) == orig) {
                    if (add_flag < 0) {
                        res = find_and_add_dependent_node(fwd, start, selem, 1U, &dep_added);
                        fwd = *(uint8_t **)fwd;
                        continue;
                    } else {
                        res = find_and_remove_dependent_node(fwd, start, 1U);
                        fwd = *(uint8_t **)fwd;
                        continue;
                    }
                } else if (*(uint16_t *)(fwd + 36) == orig) {
                    if (add_flag < 0) {
                        if (fwd[16] & 2U) {
                            res = find_and_add_dependent_node(fwd, start, selem, 0U, &dep_added);
                            fwd = *(uint8_t **)fwd;
                            continue;
                        }
                    } else {
                        res = find_and_remove_dependent_node(fwd, start, 0U);
                        fwd = *(uint8_t **)fwd;
                        continue;
                    }
                }
            }
            fwd = *(uint8_t **)fwd;
        }
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));

        if (res != 0) {
            if (!sub) {
                bt_mesh_lib_log_warn("Update FDT update_id failed");
            } else {
                ((sub_void_fn)slot_fn(532))(sub);
            }
        } else if (!dep_added) {
            return 0;
        }

        struct dep_node_update_info info = {0};
        info.add = (uint8_t)((u8 >> 7) & 1U);
        info.orig = (uint16_t)orig;
        info.uar_flags = (uint16_t)((start << 1) | (selem != 0U ? 1U : 0U));
        info.selem_p1 = (uint8_t)(selem + 1U);
        int send_err = send_dep_node_update(sub, &info);
        if (send_err) {
            bt_mesh_lib_log_error("Received, failed to send Dependent Node Update");
        }
        return send_err;
    }

    case 17: {
        uint32_t cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint32_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
        uint32_t ttl = bt_mesh_ext_net_rx_get_recv_ttl(rx);
        uint32_t net_if = bt_mesh_ext_net_rx_get_net_if(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (net_if & 253U) {
            bt_mesh_lib_log_warn("Path Request Solicitation from unexpected net_if %d", net_if);
            return -22;
        }
        if (cred != 2U) {
            bt_mesh_lib_log_warn("Path Request Solicitation uses invalid credentials %d", cred);
            return -22;
        }
        buf_len = *(uint16_t *)(buf + 4);
        if (buf_len <= 1U || (buf_len & 1U)) {
            bt_mesh_lib_log_error("Mismatch Path Request Solicitation (len %d)", buf_len);
            return -22;
        }
        if (dst != 0xfffbU) {
            bt_mesh_lib_log_error("Path Request Solicitation uses Invalid DST  %d", dst);
            return -22;
        }
        if (ttl != 127U) {
            bt_mesh_lib_log_error("Path Request Solicitation uses Invalid TTL  %d", ttl);
            return -22;
        }

        bt_mesh_lib_log_info("Receive Path Request Solicitation from 0x%04x", bt_mesh_ext_net_rx_get_addr(rx));
        bt_mesh_ext_buf_simple_save(buf, &state);

        bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(536))(sub));
        uint8_t *fwd = *(uint8_t **)((sub_ptr_fn)slot_fn(540))(sub);
        uint32_t removed = 0;
        while (fwd) {
            uint8_t *next_fwd = *(uint8_t **)fwd;
            if (!(fwd[16] & 1U)) {
                if (*(uint16_t *)(fwd + 24) == bt_mesh_ext_primary_addr()) {
                    while (*(uint16_t *)(buf + 4) != 0U) {
                        uint32_t req_dst = bt_mesh_ext_buf_simple_pull_be16(buf);
                        if (((uint16_t)(req_dst - 1U) >= 0xfffdU) || req_dst == 0xfffbU) {
                            bt_mesh_lib_log_error("Invalid addr 0x%04x in the addr list", req_dst);
                            return -22;
                        }
                        if (*(uint16_t *)(fwd + 36) == req_dst) {
                            void *fsm = *(void **)(fwd + 12);
                            remove_forwarding_table_entry(fwd);
                            path_origin_fsm_loop(fsm, 9U);
                            removed = 1;
                        }
                    }
                }
            }
            bt_mesh_ext_buf_simple_restore(buf, &state);
            fwd = next_fwd;
        }
        bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(536))(sub));

        if (!removed) {
            bt_mesh_lib_log_warn("No entry found, ignore Path Req Solicitation");
            return 0;
        }

        if (!sub) {
            bt_mesh_lib_log_warn("Update FDT update_id failed");
        } else {
            ((sub_void_fn)slot_fn(532))(sub);
        }

        bt_mesh_ext_buf_simple_restore(buf, &state);
        while (*(uint16_t *)(buf + 4) != 0U) {
            uint32_t req_dst = bt_mesh_ext_buf_simple_pull_be16(buf);
            if (!find_path_origin_fsm(sub, req_dst)) {
                uint8_t *fsm = fsm_action_init_part_0(sub, (uint16_t)req_dst);
                if (!fsm) {
                    bt_mesh_lib_log_error("Solicitation, failed to create path origin fsm, dst 0x%04x", req_dst);
                    return -5;
                }
                *(uint32_t *)(fsm + 4) = 0;
                path_origin_fsm_loop(fsm, 0U);
            } else {
                bt_mesh_lib_log_error("%s, Already in list", "fsm_action_init");
                bt_mesh_lib_log_error("Solicitation, failed to create path origin fsm, dst 0x%04x", req_dst);
                return -5;
            }
        }
        return 0;
    }

    default:
        __assert_func("", 4785, "", "");
        bt_mesh_lib_log_error("", "");
        bt_mesh_ext_free(rx);
        bt_mesh_lib_log_error("");
        return -12;
    }
}
