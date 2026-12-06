/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef unsigned char byte;
typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

extern byte *volatile p_llm_env;
extern byte *volatile bt_rf_coex_hooks_p;
extern const byte sdk_cfg_priv_opts[];

extern const byte *r_sdk_config_get_opts(void);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_llm_cmd_cmp_send(uint32_t, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_llc_start_eco_hack(uint32_t, void *, void *);
extern void r_ke_timer_set(uint32_t, uint32_t, uint32_t);
extern void r_llc_con_move_cbk(void);
extern uint32_t r_lld_con_evt_duration_min_get(uint32_t);
extern uint32_t r_lld_con_evt_sd_evt_time_get(uint32_t, uint16_t *, uint16_t *);
extern void r_sch_plan_set_hack(void *);
extern void r_lld_res_list_peer_update_hack(const void *, uint32_t, uint32_t);
extern uint32_t r_llm_dev_list_search(const void *, uint32_t);
extern void r_lld_white_list_rem(uint32_t, const void *, uint32_t);
extern void r_hci_ble_conhdl_register(uint32_t);
extern uint32_t r_llm_le_evt_mask_check(uint32_t);
extern void *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_hci_send_2_host(void *);
extern void r_ke_msg_free(void *);

/*
 * Both assertions pass .LC0 of llm_init.o as the file (+0x3a..+0x42 and
 * +0x57e..+0x582 load it into a2), exported by the archive rewrite.
 */
extern const char lld_init_end_ind_handler_assert_file[] __asm__("w59_llm_init_LC0");
#define LLD_INIT_ASSERT_FILE lld_init_end_ind_handler_assert_file

/* Use non-builtin C names so the explicit library calls are retained. */
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");

static inline uint32_t rd8(const void *p, size_t off)
{
    return *(const volatile byte *)((const byte *)p + off);
}

static inline uint32_t rd16(const void *p, size_t off)
{
    return *(const volatile u16_alias *)((const byte *)p + off);
}

static inline uint32_t rd32(const void *p, size_t off)
{
    return *(const volatile u32_alias *)((const byte *)p + off);
}

static inline void wr8(void *p, size_t off, uint32_t value)
{
    *(volatile byte *)((byte *)p + off) = (byte)value;
}

static inline void wr16(void *p, size_t off, uint32_t value)
{
    *(volatile u16_alias *)((byte *)p + off) = (uint16_t)value;
}

static inline void wr32(void *p, size_t off, uint32_t value)
{
    *(volatile u32_alias *)((byte *)p + off) = value;
}

static inline byte *rdptr(const void *p, size_t off)
{
    return (byte *)(uintptr_t)rd32(p, off);
}

static inline byte *activity_at(const byte *env, size_t off)
{
    return rdptr(env, 8) + off;
}

typedef void (*coex_state_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*coex_params_fn)(uint32_t, uint32_t, void *);

int lld_init_end_ind_handler(uint16_t msgid, const void *param,
                             uint16_t dest_id, uint16_t src_id)
{
    _Alignas(16) byte scratch[80];
    const byte *ind = param;
    uint32_t id = rd8(ind, 0);
    uint32_t phy_index = rd8(ind, 38);
    uint32_t connected = rd8(ind, 1);

    (void)msgid;
    (void)dest_id;
    (void)src_id;

    if (id >= rd8(r_sdk_config_get_opts(), 13))
        r_assert_param(id, 0, LLD_INIT_ASSERT_FILE, 685);

    size_t activity_off = 68u * id;
    byte *env = p_llm_env;
    byte *activities = rdptr(env, 8);
    byte *activity = activities + activity_off;

    if (rd8(activity, 64) != 5) {
        uint32_t current_id = rd8(ind, 0);
        r_assert_param(id, rd8(activities + 68u * current_id, 64),
                       LLD_INIT_ASSERT_FILE, 930);
        return 0;
    }

    byte *request = rdptr(activity, 0);
    byte *phy = NULL;

    if (request == NULL) {
        r_llm_cmd_cmp_send(0x200e, 0);
        activity = activity_at(p_llm_env, activity_off);
        connected = 0;
        wr8(activity, 64, 0);
        r_ble_log_internal_x1(0x404e01efu, id);
    } else {
        byte *hooks = bt_rf_coex_hooks_p;
        if (hooks != NULL) {
            coex_state_fn notify = (coex_state_fn)(uintptr_t)rd32(hooks, 0);
            if (notify != NULL)
                notify(id, rd8(env, 215) == 2 ? 3u : 1u, 0);
        }

        env = p_llm_env;
        if (connected == 0) {
            wr8(activity_at(env, activity_off), 64, 0);
            r_ble_log_internal_x1(0x404e01eeu, id);
        } else {
            byte *start = scratch + 40;
            const byte *peer_addr = ind + 14;

            call_memcpy(start, ind + 20, 4);
            call_memcpy(start + 4, ind + 44, 3);
            uint32_t interval = rd16(ind, 24);
            phy = request + 16u * phy_index;
            wr16(start, 10, interval);
            wr16(start, 12, rd16(phy, 18));
            uint32_t timeout = rd16(phy, 20);
            wr8(start, 7, 0);
            wr16(start, 14, timeout);
            uint32_t clock_accuracy = rd8(ind, 48);
            wr16(start, 8, 0);
            wr8(start, 21, clock_accuracy);
            call_memcpy(start + 16, env + 29, 5);
            wr8(start, 22, rd8(ind, 49));
            uint32_t start_time = rd32(ind, 28);
            wr16(start, 24, 0);
            wr32(start, 32, start_time);
            uint32_t start_flags = rd8(ind, 39);
            wr32(start, 28, 0);
            wr8(start, 37, 0);
            wr8(start, 36, start_flags);
            wr8(start, 38, rd8(ind, 52));
            r_llc_start_eco_hack(id, start, env + 156);

            env = p_llm_env;
            if (rd8(env, 34) == 0) {
                wr8(env, 34, 1);
                r_ke_timer_set(4, 0, 100u * rd16(sdk_cfg_priv_opts, 16));
            }

            env = p_llm_env;
            uint32_t plan_offset = rd16(ind, 26);
            activity = activity_at(env, activity_off);
            wr32(activity, 20, plan_offset);
            wr32(activity, 16, rd16(ind, 24) << 1);
            uint32_t min_slots = rd16(phy, 22);
            if (min_slots < 2)
                min_slots = 2;
            uint32_t max_slots = rd16(phy, 24);
            wr32(activity, 24, min_slots);
            if (max_slots < min_slots)
                max_slots = min_slots;
            wr32(activity, 28, max_slots);
            wr16(activity, 32, id);

            if (rd8(env, 216) != 0) {
                wr32(activity, 36, (uint32_t)(uintptr_t)r_llc_con_move_cbk);
                wr8(activity, 34, 4);
            } else {
                wr32(activity, 36, 0);
                wr8(activity, 34, 0);
            }

            if (rd8(r_sdk_config_get_opts(), 21) == 1) {
                uint32_t handle = rd8(activity, 32);
                uint32_t old = rd32(activity, 28);
                uint32_t slots = (r_lld_con_evt_duration_min_get(handle) >> 1) / 625u;
                wr32(activity, 28, slots < old ? old : slots);
                old = rd32(activity, 24);
                slots = (r_lld_con_evt_duration_min_get(handle) >> 1) / 625u;
                wr32(activity, 24, slots < old ? old : slots);
            } else if (rd8(r_sdk_config_get_opts(), 21) == 2) {
                if (r_lld_con_evt_sd_evt_time_get(
                        rd8(activity, 32), (uint16_t *)(scratch + 26),
                        (uint16_t *)(scratch + 28)) == 0) {
                    wr32(activity, 28, rd16(scratch, 26));
                    wr32(activity, 24, rd16(scratch, 28));
                }
            }

            r_sch_plan_set_hack(activity + 12);

            activity = activity_at(p_llm_env, activity_off);
            call_memcpy(activity + 4, peer_addr, 6);
            wr8(activity, 65, rd8(ind, 32) & 1u);
            wr8(activity, 64, 9);
            wr8(activity, 40, 0);
            r_ble_log_internal_x1(0x404e01edu, id | 0x900u);

            r_lld_res_list_peer_update_hack(peer_addr, rd8(ind, 32), 1);
            uint32_t dev = r_llm_dev_list_search(peer_addr, rd8(ind, 32));
            if (dev <= 11 && (rd8(p_llm_env, 45u + 10u * dev) & 2u))
                r_lld_white_list_rem(dev, peer_addr, rd8(ind, 32));

            r_hci_ble_conhdl_register(id);

            hooks = bt_rf_coex_hooks_p;
            if (hooks != NULL) {
                coex_state_fn notify = (coex_state_fn)(uintptr_t)rd32(hooks, 0);
                if (notify != NULL)
                    notify(id, 7, 1);

                hooks = bt_rf_coex_hooks_p;
                coex_params_fn set_params =
                    (coex_params_fn)(uintptr_t)rd32(hooks, 4);
                if (set_params != NULL) {
                    byte *data = scratch + 28;
                    env = p_llm_env;
                    interval = rd16(ind, 24);
                    activity = activity_at(env, activity_off);
                    wr16(data, 0, interval);
                    uint32_t latency = rd16(phy, 18);
                    max_slots = rd32(activity, 28);
                    wr8(data, 7, 0);
                    wr8(data, 8, 0);
                    wr16(data, 4, max_slots);
                    wr8(data, 9, 0);
                    wr8(data, 10, 0);
                    wr8(data, 11, 0);
                    wr16(data, 2, latency);
                    wr8(data, 6, 1);
                    set_params(id, 7, data);
                }
            }
        }
    }

    uint32_t status = (byte)((connected ^ 1u) << 1);
    byte *event;
    if (r_llm_le_evt_mask_check(9) != 0) {
        event = r_ke_msg_alloc(0x1104, 0, 62, 32);
        call_memset(event, 0, 32);
        wr8(event, 0, 10);
        wr8(event, 1, status);

        if (connected != 0) {
            wr16(event, 2, id);
            call_memcpy(event + 6, ind + 14, 6);
            if (rd8(request, 1) & 2u)
                call_memcpy(event + 12, ind + 2, 6);
            else
                call_memset(event + 12, 0, 6);

            if (rd8(ind, 32) & 2u)
                call_memcpy(event + 18, ind + 8, 6);
            else
                call_memset(event + 18, 0, 6);

            wr8(event, 5, rd8(ind, 32));
            wr16(event, 24, rd16(ind, 24));
            wr16(event, 26, rd16(phy, 18));
            wr16(event, 28, rd16(phy, 20));
            wr8(event, 30, rd8(ind, 49));
        }
    } else {
        event = r_ke_msg_alloc(0x1104, 0, 62, 20);
        call_memset(event, 0, 20);
        wr8(event, 0, 1);
        wr8(event, 1, status);

        if (connected != 0) {
            wr16(event, 2, id);
            uint32_t addr_type = rd8(ind, 32);
            if (addr_type & 2u) {
                wr8(event, 5, 1);
                call_memcpy(event + 6, ind + 8, 6);
            } else {
                wr8(event, 5, addr_type & 1u);
                call_memcpy(event + 6, ind + 14, 6);
            }
            wr16(event, 12, rd16(ind, 24));
            wr16(event, 14, rd16(phy, 18));
            wr16(event, 16, rd16(phy, 20));
            wr8(event, 18, rd8(ind, 49));
        }
    }
    r_hci_send_2_host(event);

    request = rdptr(activity_at(p_llm_env, activity_off), 0);
    if (request != NULL) {
        r_ke_msg_free((void *)((uintptr_t)request - 12u));
        wr32(activity_at(p_llm_env, activity_off), 0, 0);
    }

    if (connected != 0) {
        event = r_ke_msg_alloc(0x1104, 0, 62, 6);
        wr8(event, 0, 20);
        uint32_t algorithm = rd8(ind, 52);
        wr16(event, 2, id);
        wr8(event, 4, algorithm);
        r_hci_send_2_host(event);
    }

    return 0;
}
