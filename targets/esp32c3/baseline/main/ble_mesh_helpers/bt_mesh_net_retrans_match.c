/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;

struct bt_mesh_uar {
    uint16_t len_present : 1;
    uint16_t range_start : 15;
    uint8_t range_length;
};

extern uint32_t bt_mesh_ext_net_rx_get_net_if(void *rx);
extern uint32_t bt_mesh_ext_net_rx_get_recv_cred(void *rx);
extern uint16_t bt_mesh_ext_net_rx_get_recv_dst(void *rx);
extern uint16_t bt_mesh_ext_net_rx_get_addr(void *rx);
extern void *bt_mesh_ext_net_rx_get_sub(void *rx);
extern uint32_t bt_mesh_ext_net_rx_get_recv_tag(void *rx);
extern const uint32_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_relay_get(void);
extern uint32_t bt_mesh_ext_gatt_proxy_get(void);
extern uint32_t bt_mesh_private_gatt_proxy_state_get(void);
extern uint32_t bt_mesh_on_demand_private_gatt_proxy_get(void);
extern uint32_t bt_mesh_ext_friend_get(void);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void *bt_mesh_find_forwarding_table_entry(void *sub, uint16_t src, uint16_t dst,
                                                 uint32_t a3, uint32_t a4, uint32_t a5);
extern int bt_mesh_directed_update_dependent_node(void *sub, uint32_t a1, uint16_t addr, uint32_t cnt);
extern void *bt_mesh_find_path_origin_fsm(void *sub, uint16_t dst);
extern void bt_mesh_create_path_origin_fsm(void *sub, uint16_t dst, uint32_t fixed, void *uar);
extern uint32_t bt_mesh_directed_proxy_server_unicast_match(void *sub, uint16_t src, uint8_t *len_out);
extern uint32_t bt_mesh_subnet_bridge_unicast_match(void *sub, uint16_t src, uint16_t dst, uint8_t *len_out);
extern uint16_t bt_mesh_uar_range_start(void *uar);
extern uint32_t bt_mesh_uar_elem_count(void *uar);
extern uint32_t bt_mesh_tag_immutable_cred(uint32_t tag);
extern uint32_t traffic_to_be_bridged(void *rx);
extern uint32_t dependent_node_listed(void *entry, void *rx);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

static void find_and_create_path_origin_fsm_for_dependent_nodes(void *rx, uint32_t cred)
{
    struct bt_mesh_uar uar = {0};
    uint16_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
    uint16_t src = bt_mesh_ext_net_rx_get_addr(rx);
    void *sub = bt_mesh_ext_net_rx_get_sub(rx);

    if (bt_mesh_find_path_origin_fsm(sub, dst) != NULL) {
        return;
    }

    if (cred == 2u) {
        if ((bt_mesh_ext_config_get()[0] & (1u << 7)) == 0u) {
            return;
        }
        if (!bt_mesh_directed_proxy_server_unicast_match(sub, src, &uar.range_length)) {
            return;
        }
    } else if (cred == 3u) {
        if ((bt_mesh_ext_config_get()[0] & (1u << 19)) == 0u) {
            return;
        }
        if (!bt_mesh_subnet_bridge_unicast_match(sub, src, dst, &uar.range_length)) {
            return;
        }
        {
            uint16_t (*get_net_idx)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 660);
            sub = bt_mesh_ext_subnet_get(get_net_idx(sub));
        }
    } else {
        if ((bt_mesh_ext_config_get()[0] & (1u << 14)) == 0u) {
            return;
        }
        {
            uint32_t (*fn260)(uint16_t, uint16_t, uint8_t *) = *(uint32_t (* const *)(uint16_t, uint16_t, uint8_t *))(bt_mesh_ext_funcs_get() + 260);
            uint16_t net_idx = bt_mesh_ext_sub_get_net_idx(sub);
            if (!fn260(net_idx, src, &uar.range_length)) {
                return;
            }
        }
    }

    uar.len_present = (uar.range_length != 0u) ? 1u : 0u;
    uar.range_start = src;
    if (uar.range_length != 0u) {
        uar.range_length++;
    }

    if (dst != 0xfffbu && sub != NULL) {
        bt_mesh_create_path_origin_fsm(sub, dst, 1u, &uar);
    }
}

static uint32_t check_proxy_states(void)
{
    if ((bt_mesh_ext_config_get()[0] & (1u << 7)) != 0u &&
        bt_mesh_ext_gatt_proxy_get() == 1u) {
        return 1u;
    }
    if ((bt_mesh_ext_config_get()[1] & (1u << 2)) != 0u &&
        bt_mesh_private_gatt_proxy_state_get() == 1u) {
        return 1u;
    }
    if ((bt_mesh_ext_config_get()[1] & (1u << 0)) != 0u &&
        bt_mesh_on_demand_private_gatt_proxy_get() != 0u) {
        return 1u;
    }
    return 0u;
}

uint32_t bt_mesh_net_retrans_match(void *rx, uint8_t *out_cred, uint8_t *out_tag)
{
    uint32_t net_if = bt_mesh_ext_net_rx_get_net_if(rx);

    if (net_if == 0u) {
        uint32_t ret_flags = 0u;
        uint32_t recv_cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint16_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
        uint16_t src = bt_mesh_ext_net_rx_get_addr(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (recv_cred == 0u) {
            if ((bt_mesh_ext_config_get()[0] & (1u << 12)) != 0u) {
                if (bt_mesh_ext_relay_get() == 1u) {
                    *out_cred = 0u;
                    *out_tag |= 8u;
                    ret_flags = 1u;
                }
            }

            if (check_proxy_states() != 0u) {
                ret_flags = (uint8_t)(ret_flags | 2u);
                *out_cred = 0u;
            }

            if ((bt_mesh_ext_config_get()[0] & (1u << 21)) == 0u ||
                (bt_mesh_ext_config_get()[0] & (1u << 19)) == 0u ||
                traffic_to_be_bridged(rx) == 0u) {
                return ret_flags;
            }

            {
                uint16_t (*get_bidx)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 660);
                void *bsub = bt_mesh_ext_subnet_get(get_bidx(sub));
                uint32_t (*is_bridged)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 360);
                if (is_bridged(bsub) != 1u) {
                    return ret_flags;
                }
            }

            if (dst > 0xfffdu) {
                *out_cred = 0u;
                return 3u;
            }

            {
                uint16_t rdst = bt_mesh_ext_net_rx_get_recv_dst(rx);
                void *rsub = bt_mesh_ext_net_rx_get_sub(rx);
                void *entry;

                if ((bt_mesh_ext_config_get()[0] & (1u << 19)) != 0u) {
                    uint16_t (*get_bidx)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 660);
                    rsub = bt_mesh_ext_subnet_get(get_bidx(rsub));
                }

                entry = bt_mesh_find_forwarding_table_entry(rsub, bt_mesh_ext_primary_addr(), rdst, 0u, 0u, 0u);
                if (entry == NULL) {
                    find_and_create_path_origin_fsm_for_dependent_nodes(rx, 3u);
                    *out_cred = 0u;
                    return 3u;
                }
                if (dependent_node_listed(entry, rx) != 0u) {
                    *out_cred = 2u;
                    return *(const alias_u16 *)((const uint8_t *)entry + 54) & 3u;
                }
                {
                    uint16_t (*get_bidx)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 660);
                    void *bsub = bt_mesh_ext_subnet_get(get_bidx(sub));
                    if (bt_mesh_directed_update_dependent_node(bsub, 1u, src, 1u) != 0) {
                        bt_mesh_lib_log_error("Failed to update dependent node, addr 0x%04x", src);
                    }
                    *out_cred = 0u;
                    return 3u;
                }
            }
        } else if (recv_cred == 1u) {
            if ((bt_mesh_ext_config_get()[0] & (1u << 14)) == 0u) {
                return 0u;
            }
            if (bt_mesh_ext_friend_get() != 1u) {
                return 0u;
            }
            if ((bt_mesh_ext_config_get()[0] & (1u << 21)) == 0u) {
                *out_cred = 0u;
                return 3u;
            }
            {
                uint32_t (*fn392)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 392);
                if (fn392(sub) != 1u) {
                    *out_cred = 0u;
                    return 3u;
                }
            }
            if (dst > 0xfffdu) {
                *out_cred = 0u;
                return 3u;
            }
            {
                uint16_t rdst = bt_mesh_ext_net_rx_get_recv_dst(rx);
                void *rsub = bt_mesh_ext_net_rx_get_sub(rx);
                void *entry;

                (void)bt_mesh_ext_config_get();
                entry = bt_mesh_find_forwarding_table_entry(rsub, bt_mesh_ext_primary_addr(), rdst, 0u, 0u, 0u);
                if (entry == NULL) {
                    find_and_create_path_origin_fsm_for_dependent_nodes(rx, 1u);
                    *out_cred = 0u;
                    return 3u;
                }
                if (dependent_node_listed(entry, rx) != 0u) {
                    *out_cred = 2u;
                    return *(const alias_u16 *)((const uint8_t *)entry + 54) & 3u;
                }
                {
                    void *(*fn264)(uint16_t, uint16_t, uint32_t, uint32_t) = *(void *(* const *)(uint16_t, uint16_t, uint32_t, uint32_t))(bt_mesh_ext_funcs_get() + 264);
                    uint16_t net_idx = bt_mesh_ext_sub_get_net_idx(sub);
                    void *frnd = fn264(net_idx, src, 1u, 1u);
                    if (frnd == NULL) {
                        bt_mesh_lib_log_error("No friend found, lpn addr 0x%04x", src);
                        *out_cred = 0u;
                        return 3u;
                    }
                    {
                        uint16_t (*fn216)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 216);
                        uint16_t uar_addr = fn216(frnd);
                        uint32_t (*fn220)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 220);
                        uint32_t uar_cnt = fn220(frnd);
                        if (bt_mesh_directed_update_dependent_node(sub, 1u, uar_addr, uar_cnt) != 0) {
                            bt_mesh_lib_log_error("Failed to update dependent node, lpn addr 0x%04x", src);
                        }
                        *out_cred = 0u;
                        return 3u;
                    }
                }
            }
        } else if (recv_cred == 2u) {
            if ((bt_mesh_ext_config_get()[0] & (1u << 21)) == 0u) {
                return 0u;
            }
            {
                uint32_t (*fn368)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 368);
                if (fn368(sub) == 1u) {
                    void *rsub = bt_mesh_ext_net_rx_get_sub(rx);
                    uint16_t rsrc = bt_mesh_ext_net_rx_get_addr(rx);
                    uint16_t rdst = bt_mesh_ext_net_rx_get_recv_dst(rx);
                    void *entry = bt_mesh_find_forwarding_table_entry(rsub, rsrc, rdst, 1u, 0u, 0u);
                    if (entry != NULL) {
                        *out_cred = 2u;
                        *out_tag |= 8u;
                        return *(const alias_u16 *)((const uint8_t *)entry + 54) & 3u;
                    }
                }
            }

            if ((bt_mesh_ext_config_get()[0] & (1u << 7)) != 0u &&
                bt_mesh_ext_gatt_proxy_get() == 1u) {
                uint32_t (*fn376)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 376);
                if (fn376(sub) == 1u) {
                    void *rsub = bt_mesh_ext_net_rx_get_sub(rx);
                    uint16_t rsrc = bt_mesh_ext_net_rx_get_addr(rx);
                    uint16_t prim = bt_mesh_ext_primary_addr();
                    void *entry = bt_mesh_find_forwarding_table_entry(rsub, rsrc, prim, 0u, 0u, 0u);
                    if (entry != NULL && dependent_node_listed(entry, rx) != 0u) {
                        *out_cred = 0u;
                        return 2u;
                    }
                }
            }

            if ((bt_mesh_ext_config_get()[0] & (1u << 19)) == 0u ||
                traffic_to_be_bridged(rx) == 0u) {
                return 0u;
            }

            {
                uint16_t (*get_bidx)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 660);
                void *bsub = bt_mesh_ext_subnet_get(get_bidx(sub));
                uint32_t (*is_bridged)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 360);
                if (is_bridged(bsub) != 1u) {
                    return 0u;
                }
            }

            {
                uint16_t rdst = bt_mesh_ext_net_rx_get_recv_dst(rx);
                void *rsub = bt_mesh_ext_net_rx_get_sub(rx);
                void *entry;

                if ((bt_mesh_ext_config_get()[0] & (1u << 19)) != 0u) {
                    uint16_t (*get_bidx)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 660);
                    rsub = bt_mesh_ext_subnet_get(get_bidx(rsub));
                }

                entry = bt_mesh_find_forwarding_table_entry(rsub, bt_mesh_ext_primary_addr(), rdst, 0u, 0u, 0u);
                if (entry == NULL) {
                    find_and_create_path_origin_fsm_for_dependent_nodes(rx, 3u);
                    *out_cred = 0u;
                    return 3u;
                }
                if (dependent_node_listed(entry, rx) != 0u) {
                    void *rsub2 = bt_mesh_ext_net_rx_get_sub(rx);
                    uint16_t rsrc2 = bt_mesh_ext_net_rx_get_addr(rx);
                    uint16_t rdst2 = bt_mesh_ext_net_rx_get_recv_dst(rx);
                    void *ent2 = bt_mesh_find_forwarding_table_entry(rsub2, rsrc2, rdst2, 1u, 0u, 0u);
                    if (ent2 == NULL) {
                        return 0u;
                    }
                    *out_cred = 2u;
                    return *(const alias_u16 *)((const uint8_t *)ent2 + 54) & 3u;
                }
                if (bt_mesh_directed_update_dependent_node(sub, 1u, src, 0u) != 0) {
                    bt_mesh_lib_log_error("Failed to update dependent node, addr 0x%04x", src);
                }
                *out_cred = 0u;
                return 3u;
            }
        }
        return 0u;
    }

    if (net_if == 2u) {
        uint32_t recv_cred = bt_mesh_ext_net_rx_get_recv_cred(rx);
        uint16_t dst = bt_mesh_ext_net_rx_get_recv_dst(rx);
        uint16_t src = bt_mesh_ext_net_rx_get_addr(rx);
        void *sub = bt_mesh_ext_net_rx_get_sub(rx);

        if (recv_cred == 0u) {
            if (check_proxy_states() == 0u) {
                return 0u;
            }
            if ((bt_mesh_ext_config_get()[0] & (1u << 21)) == 0u ||
                (bt_mesh_ext_config_get()[0] & (1u << 7)) == 0u) {
                *out_cred = 0u;
                return 3u;
            }
            if (bt_mesh_ext_gatt_proxy_get() != 1u) {
                *out_cred = 0u;
                return 3u;
            }
            {
                uint32_t (*fn376)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 376);
                uint32_t pstate = fn376(sub);
                uint32_t (*fn400)(void *);
                void *rsub;
                uint32_t tag;

                if (pstate != 1u) {
                    *out_cred = 0u;
                    return 3u;
                }
                fn400 = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 400);
                rsub = bt_mesh_ext_net_rx_get_sub(rx);
                if (fn400(rsub) != pstate) {
                    *out_cred = 0u;
                    return 3u;
                }
                tag = bt_mesh_ext_net_rx_get_recv_tag(rx);
                if (bt_mesh_tag_immutable_cred(tag) != 0u) {
                    *out_cred = 0u;
                    return 3u;
                }
            }
            if (dst > 0xfffdu) {
                *out_cred = 0u;
                return 3u;
            }
            {
                uint16_t rdst = bt_mesh_ext_net_rx_get_recv_dst(rx);
                void *rsub = bt_mesh_ext_net_rx_get_sub(rx);
                void *entry;

                (void)bt_mesh_ext_config_get();
                entry = bt_mesh_find_forwarding_table_entry(rsub, bt_mesh_ext_primary_addr(), rdst, 0u, 0u, 0u);
                if (entry == NULL) {
                    find_and_create_path_origin_fsm_for_dependent_nodes(rx, 2u);
                    *out_cred = 0u;
                    return 3u;
                }
                if (dependent_node_listed(entry, rx) != 0u) {
                    *out_cred = 2u;
                    return *(const alias_u16 *)((const uint8_t *)entry + 54) & 3u;
                }
                {
                    void *(*fn408_a)(void *) = *(void *(* const *)(void *))(bt_mesh_ext_funcs_get() + 408);
                    uint16_t range_start = bt_mesh_uar_range_start(fn408_a(sub));
                    void *(*fn408_b)(void *) = *(void *(* const *)(void *))(bt_mesh_ext_funcs_get() + 408);
                    uint8_t elem_cnt = (uint8_t)bt_mesh_uar_elem_count(fn408_b(sub));

                    if (range_start == 0u) {
                        if (bt_mesh_directed_proxy_server_unicast_match(sub, src, &elem_cnt) == 0u) {
                            bt_mesh_lib_log_error("error proxy address 0x%04x elem_num %d", 0, elem_cnt);
                            return 3u;
                        }
                        elem_cnt = (uint8_t)(elem_cnt + 1u);
                        range_start = src;
                    }

                    if (bt_mesh_directed_update_dependent_node(sub, 1u, range_start, elem_cnt) != 0) {
                        bt_mesh_lib_log_error("Failed to update dependent node, proxy client uar 0x%04x, %d", range_start, elem_cnt);
                    }
                    *out_cred = 0u;
                    return 3u;
                }
            }
        } else if (recv_cred == 2u) {
            if ((bt_mesh_ext_config_get()[0] & (1u << 21)) == 0u) {
                return 0u;
            }
            {
                uint32_t (*fn368)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 368);
                if (fn368(sub) == 1u) {
                    void *rsub = bt_mesh_ext_net_rx_get_sub(rx);
                    uint16_t rsrc = bt_mesh_ext_net_rx_get_addr(rx);
                    uint16_t rdst = bt_mesh_ext_net_rx_get_recv_dst(rx);
                    void *entry = bt_mesh_find_forwarding_table_entry(rsub, rsrc, rdst, 1u, 0u, 0u);
                    if (entry != NULL) {
                        *out_cred = 2u;
                        return *(const alias_u16 *)((const uint8_t *)entry + 54) & 3u;
                    }
                }
            }

            if ((bt_mesh_ext_config_get()[0] & (1u << 19)) == 0u ||
                traffic_to_be_bridged(rx) == 0u) {
                return 0u;
            }

            {
                uint16_t (*get_bidx)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 660);
                void *bsub = bt_mesh_ext_subnet_get(get_bidx(sub));
                uint32_t (*is_bridged)(void *) = *(uint32_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 360);
                if (is_bridged(bsub) != 1u) {
                    return 0u;
                }
            }

            {
                uint16_t rdst = bt_mesh_ext_net_rx_get_recv_dst(rx);
                void *rsub = bt_mesh_ext_net_rx_get_sub(rx);
                void *entry;

                if ((bt_mesh_ext_config_get()[0] & (1u << 19)) != 0u) {
                    uint16_t (*get_bidx)(void *) = *(uint16_t (* const *)(void *))(bt_mesh_ext_funcs_get() + 660);
                    rsub = bt_mesh_ext_subnet_get(get_bidx(rsub));
                }

                entry = bt_mesh_find_forwarding_table_entry(rsub, bt_mesh_ext_primary_addr(), rdst, 0u, 0u, 0u);
                if (entry == NULL) {
                    uint16_t rdst2 = bt_mesh_ext_net_rx_get_recv_dst(rx);
                    void *rsub2 = bt_mesh_ext_net_rx_get_sub(rx);
                    if (bt_mesh_find_path_origin_fsm(rsub2, rdst2) == NULL && rdst2 != 0xfffbu) {
                        bt_mesh_create_path_origin_fsm(rsub2, rdst2, 0u, NULL);
                    }
                    *out_cred = 0u;
                    return 3u;
                }
                if (dependent_node_listed(entry, rx) != 0u) {
                    void *rsub2 = bt_mesh_ext_net_rx_get_sub(rx);
                    uint16_t rsrc2 = bt_mesh_ext_net_rx_get_addr(rx);
                    uint16_t rdst2 = bt_mesh_ext_net_rx_get_recv_dst(rx);
                    void *ent2 = bt_mesh_find_forwarding_table_entry(rsub2, rsrc2, rdst2, 1u, 0u, 0u);
                    if (ent2 == NULL) {
                        return 0u;
                    }
                    *out_cred = 2u;
                    return *(const alias_u16 *)((const uint8_t *)ent2 + 54) & 3u;
                }
                if (bt_mesh_directed_update_dependent_node(sub, 1u, src, 0u) != 0) {
                    bt_mesh_lib_log_error("Failed to update dependent node, addr 0x%04x", src);
                }
                *out_cred = 0u;
                return 3u;
            }
        }
        return 0u;
    }

    return 0u;
}
