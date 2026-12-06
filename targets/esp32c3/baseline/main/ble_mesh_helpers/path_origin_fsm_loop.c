/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern const char *path_state(int state);
extern const char *path_event(int event);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_r_mutex_lock(void *mutex);
extern int bt_mesh_ext_r_mutex_unlock(void *mutex);
extern int bt_mesh_ext_rand(void *buf, uint32_t len);
extern void bt_mesh_timer_submit(void *timer, uint32_t timeout);
extern void bt_mesh_timer_cancel(void *timer);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_free(void *ptr);
extern uint32_t bt_mesh_path_monitor_interval_get(void);
extern uint32_t bt_mesh_path_disc_interval_get(void);
extern uint32_t bt_mesh_path_disc_retry_interval_get(void);
extern int bt_mesh_uar_valid(void *uar);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern uint32_t bt_mesh_ext_elem_count(void);
extern uint16_t bt_mesh_uar_range_start(void *uar);
extern uint8_t bt_mesh_uar_selem_count(void *uar);
extern void *add_discovery_table_entry(void *info);
extern int send_path_request(void *disc);
extern void remove_forwarding_table_entry(void *entry);

extern void *fsm_list[2];
extern void *fsm_mutex;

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

static void fsm_action_destroy_constprop_0(uint8_t *fsm)
{
    if (!fsm) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "fsm_action_destroy");
        return;
    }

    bt_mesh_lib_log_info("Destroy Path Origin State Machine");
    void *fwd = *(void **)(fsm + 20);
    if (fwd) {
        remove_forwarding_table_entry(fwd);
        *(uint32_t *)(fsm + 20) = 0;
    }

    uint8_t *disc = *(uint8_t **)(fsm + 16);
    if (disc) {
        if (!*(void **)(disc + 4)) {
            bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
        } else {
            remove_discovery_table_entry_part_0(disc);
        }
        *(uint32_t *)(fsm + 16) = 0;
    }

    bt_mesh_ext_r_mutex_lock(fsm_mutex);
    void *head = fsm_list[0];
    if (head != NULL) {
        void *prev = NULL;
        void *cur = head;
        while (cur != fsm) {
            prev = cur;
            cur = *(void **)cur;
            if (!cur) {
                break;
            }
        }
        if (cur == fsm) {
            void *next = *(void **)fsm;
            void *tail = fsm_list[1];
            if (prev == NULL) {
                fsm_list[0] = next;
            } else {
                *(void **)prev = next;
            }
            if (fsm == tail) {
                fsm_list[1] = prev;
            }
            *(void **)fsm = NULL;
        }
    }
    bt_mesh_ext_r_mutex_unlock(fsm_mutex);

    bt_mesh_timer_free(fsm + 32);
    bt_mesh_timer_free(fsm + 36);
    bt_mesh_timer_free(fsm + 40);

    uint32_t cfg = *(uint32_t *)bt_mesh_ext_config_get();
    if (!(cfg & (1u << 22))) {
        bt_mesh_timer_free(fsm + 44);
    }

    bt_mesh_ext_free(fsm);
}

static int directed_forwarding_init_start_constprop_0(uint8_t *fsm, uint8_t dep_origin, void *dep_origin_uar)
{
    if (!fsm || !*(void **)(fsm + 12)) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "directed_forwarding_init_start");
        return -22;
    }
    if (dep_origin && !dep_origin_uar) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "directed_forwarding_init_start");
        return -22;
    }
    if (dep_origin && !bt_mesh_uar_valid(dep_origin_uar)) {
        bt_mesh_lib_log_error("Invalid dependent origin unicast address range (0x%04x, %d)", *(uint16_t *)dep_origin_uar >> 1, ((uint8_t *)dep_origin_uar)[2]);
        return -22;
    }

    void **funcs = (void **)bt_mesh_ext_funcs_get();
    uint32_t (*fn484)(void *) = (uint32_t (*)(void *))funcs[484 / 4];
    uint32_t max_cnt = fn484(*(void **)(fsm + 12));

    funcs = (void **)bt_mesh_ext_funcs_get();
    uint32_t (*fn476)(void *) = (uint32_t (*)(void *))funcs[476 / 4];
    uint32_t cur_cnt = fn476(*(void **)(fsm + 12));

    if (max_cnt == cur_cnt) {
        funcs = (void **)bt_mesh_ext_funcs_get();
        fn476 = (uint32_t (*)(void *))funcs[476 / 4];
        uint32_t cur_max = fn476(*(void **)(fsm + 12));
        uint32_t cur_net_idx = bt_mesh_ext_sub_get_net_idx(*(void **)(fsm + 12));
        bt_mesh_lib_log_error("Reaches max disc concurrent init %d, net_idx 0x%04x", cur_max, cur_net_idx);
        return -5;
    }

    void *sub = *(void **)(fsm + 12);
    funcs = (void **)bt_mesh_ext_funcs_get();
    uint32_t (*fn460)(void *) = (uint32_t (*)(void *))funcs[460 / 4];
    uint32_t id = fn460(sub);

    funcs = (void **)bt_mesh_ext_funcs_get();
    void (*fn464)(void *, uint8_t) = (void (*)(void *, uint8_t))funcs[464 / 4];
    fn464(sub, (uint8_t)(id + 1));

    funcs = (void **)bt_mesh_ext_funcs_get();
    fn460 = (uint32_t (*)(void *))funcs[460 / 4];
    (void)fn460(sub);

    uint8_t info[24];
    *(void **)(info + 0) = *(void **)(fsm + 12);
    *(uint16_t *)(info + 4) = bt_mesh_ext_primary_addr();
    info[6] = (uint8_t)(bt_mesh_ext_elem_count() - 1);
    info[7] = dep_origin;
    if (dep_origin) {
        *(uint16_t *)(info + 8) = bt_mesh_uar_range_start(dep_origin_uar);
        info[10] = bt_mesh_uar_selem_count(dep_origin_uar);
    } else {
        *(uint16_t *)(info + 8) = 0;
        info[10] = 0;
    }

    funcs = (void **)bt_mesh_ext_funcs_get();
    fn460 = (uint32_t (*)(void *))funcs[460 / 4];
    info[11] = (uint8_t)fn460(*(void **)(fsm + 12));

    funcs = (void **)bt_mesh_ext_funcs_get();
    uint32_t (*fn444)(void *) = (uint32_t (*)(void *))funcs[444 / 4];
    uint32_t lt = fn444(*(void **)(fsm + 12));
    uint32_t lt_ms;
    switch (lt & 3) {
    case 0:
        lt_ms = 0xafc80u;
        break;
    case 1:
        lt_ms = 0x6ddd00u;
        break;
    case 2:
        lt_ms = 0x5265c00u;
        break;
    default:
        lt_ms = 0x337f9800u;
        break;
    }
    *(uint32_t *)(info + 12) = lt_ms;

    funcs = (void **)bt_mesh_ext_funcs_get();
    uint32_t (*fn436)(void *) = (uint32_t (*)(void *))funcs[436 / 4];
    uint32_t metric = fn436(*(void **)(fsm + 12)) & 7;
    uint32_t interval_flag = bt_mesh_path_disc_interval_get() & 1;

    uint16_t w16 = *(uint16_t *)(info + 16);
    w16 = (uint16_t)((w16 & 0x00f0u) | (uint16_t)(interval_flag << 3) | (uint16_t)metric);
    *(uint16_t *)(info + 16) = w16;
    *(uint16_t *)(info + 18) = *(uint16_t *)(fsm + 30);
    *(uint32_t *)(info + 20) = 0;

    uint8_t *disc = (uint8_t *)add_discovery_table_entry(info);
    if (!disc) {
        bt_mesh_lib_log_error("Failed to add discovery table entry");
        return -5;
    }

    *(void **)(fsm + 16) = disc;
    *(void **)(disc + 8) = fsm;
    int err = send_path_request(disc);
    if (err) {
        bt_mesh_lib_log_error("Failed to send Path Request");
        if (*(void **)(disc + 4)) {
            remove_discovery_table_entry_part_0(disc);
        } else {
            bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
        }
    }
    return err;
}

void path_origin_fsm_loop(void *fsm_ptr, int event)
{
    uint8_t *fsm = (uint8_t *)fsm_ptr;
    if (!fsm) {
        bt_mesh_lib_log_error("Invalid path origin fsm");
        return;
    }

    const char *st_name = path_state(*(int *)(fsm + 4));
    const char *ev_name = path_event(event);
    bt_mesh_lib_log_info("Path state: %s, event: %s", st_name, ev_name);

    uint32_t st = *(uint32_t *)(fsm + 4);

    if (event == 0) {
        if (st != 0 && st != 5 && st != 6) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Path Needed", sname);
            return;
        }
        goto do_disc_init;
    } else if (event == 1) {
        if (st == 5 || st == 6) {
            goto do_destroy;
        }
        const char *sname = path_state((int)st);
        bt_mesh_lib_log_error("Invalid state %s for Path Not Needed", sname);
        return;
    } else if (event == 2) {
        if (st != 1) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Power Up Executed", sname);
            return;
        }
        *(uint32_t *)(fsm + 4) = 5;
        bt_mesh_ext_r_mutex_lock(fsm_mutex);
        uint8_t idx = 0;
        void *cur = fsm_list[0];
        if (!cur) {
            bt_mesh_ext_r_mutex_unlock(fsm_mutex);
            bt_mesh_lib_log_error("Fsm %p not found", (void *)fsm);
            return;
        }
        while (1) {
            idx = (uint8_t)(idx + 1);
            if (cur == fsm) {
                break;
            }
            cur = *(void **)cur;
            if (!cur) {
                bt_mesh_ext_r_mutex_unlock(fsm_mutex);
                bt_mesh_lib_log_error("Fsm %p not found", (void *)fsm);
                return;
            }
        }
        bt_mesh_ext_r_mutex_unlock(fsm_mutex);
        if (idx == 255) {
            bt_mesh_lib_log_error("Fsm %p not found", (void *)fsm);
            return;
        }
        int32_t r = 0;
        int32_t delay;
        if (idx == 0) {
            bt_mesh_lib_log_error("Invalid fsm instance 0x00");
            delay = 0;
        } else if (bt_mesh_ext_rand(&r, 4) != 0) {
            bt_mesh_lib_log_error("Failed to generate rand");
            delay = 0;
        } else {
            delay = (int32_t)(idx - 1) * 2000 + (r % 2000);
        }
        bt_mesh_lib_log_info("Start Power Up Monitor timer, %ldms", delay);
        bt_mesh_timer_submit(*(void **)(fsm + 36), (uint32_t)delay);
        return;
    } else if (event == 3) {
        if (st != 2) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Path Discovery Succeeded", sname);
            return;
        }
        *(uint32_t *)(fsm + 4) = 3;
        uint32_t cfg = *(uint32_t *)bt_mesh_ext_config_get();
        if (cfg & (1u << 22)) {
            return;
        }
        int32_t mon_ms = (int32_t)(bt_mesh_path_monitor_interval_get() * 1000u);
        int32_t disc_ms = (bt_mesh_path_disc_interval_get() & 1u) ? 30000 : 5000;
        void **funcs = (void **)bt_mesh_ext_funcs_get();
        uint32_t (*fn444)(void *) = (uint32_t (*)(void *))funcs[444 / 4];
        uint32_t lt = fn444(*(void **)(fsm + 12));
        uint32_t lt_ms;
        switch (lt & 3u) {
        case 0:
            lt_ms = 0xafc80u;
            break;
        case 1:
            lt_ms = 0x6ddd00u;
            break;
        case 2:
            lt_ms = 0x5265c00u;
            break;
        default:
            lt_ms = 0x337f9800u;
            break;
        }
        int32_t delay = (int32_t)lt_ms - disc_ms - mon_ms;
        if (delay < disc_ms) {
            delay = disc_ms;
        }
        bt_mesh_lib_log_debug("FsmUseTm:%ld", delay);
        bt_mesh_lib_log_info("Start Path Use timer, %ldms", delay);
        bt_mesh_timer_submit(*(void **)(fsm + 44), (uint32_t)delay);
        return;
    } else if (event == 4) {
        if (st != 2) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Path Discovery Failed", sname);
            return;
        }
    do_event_4:
        *(uint32_t *)(fsm + 4) = 6;
        uint32_t retry_ms = bt_mesh_path_disc_retry_interval_get() * 1000u;
        bt_mesh_lib_log_info("Start Path Discovery Retry timer, %ldms", retry_ms);
        bt_mesh_timer_submit(*(void **)(fsm + 40), retry_ms);
        return;
    } else if (event == 5) {
        if (st != 3) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Path Validation Started", sname);
            return;
        }
        *(uint32_t *)(fsm + 4) = 4;
        return;
    } else if (event == 6) {
        if (st != 4) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Path Validation Succeeded", sname);
            return;
        }
        *(uint32_t *)(fsm + 4) = 3;
        return;
    } else if (event == 7) {
        if (st != 4) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Path Validation Failed", sname);
            return;
        }
        goto do_val_or_solic;
    } else if (event == 9) {
        if (st != 3) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Path Solicited", sname);
            return;
        }
        goto do_val_or_solic;
    } else if (event == 10) {
        if (st != 3) {
            const char *sname = path_state((int)st);
            bt_mesh_lib_log_error("Invalid state %s for Path Monitor Started", sname);
            return;
        }
        *(uint32_t *)(fsm + 4) = 5;
        uint32_t mon_ms = bt_mesh_path_monitor_interval_get() * 1000u;
        bt_mesh_lib_log_info("Start Path Monitor timer, %ldms", mon_ms);
        bt_mesh_timer_submit(*(void **)(fsm + 32), mon_ms);
        return;
    } else {
        if (st == 3) {
            goto do_destroy;
        }
        const char *sname = path_state((int)st);
        bt_mesh_lib_log_error("Invalid state %s for Path Removed", sname);
        return;
    }

do_val_or_solic:
    {
        uint32_t cfg = *(uint32_t *)bt_mesh_ext_config_get();
        if (!(cfg & (1u << 22))) {
            bt_mesh_timer_cancel(*(void **)(fsm + 44));
        }
    }

do_disc_init:
    {
        uint8_t dep_origin = fsm[24];
        *(uint32_t *)(fsm + 4) = 2;
        void *uar = dep_origin ? (fsm + 26) : NULL;
        if (directed_forwarding_init_start_constprop_0(fsm, dep_origin, uar) != 0) {
            const char *st_name2 = path_state(*(int *)(fsm + 4));
            const char *ev_name2 = path_event(4);
            bt_mesh_lib_log_info("Path state: %s, event: %s", st_name2, ev_name2);
            st = *(uint32_t *)(fsm + 4);
            if (st != 2) {
                const char *sname = path_state((int)st);
                bt_mesh_lib_log_error("Invalid state %s for Path Discovery Failed", sname);
                return;
            }
            goto do_event_4;
        }
        return;
    }

do_destroy:
    bt_mesh_timer_cancel(*(void **)(fsm + 32));
    bt_mesh_timer_cancel(*(void **)(fsm + 36));
    bt_mesh_timer_cancel(*(void **)(fsm + 40));
    {
        uint32_t cfg = *(uint32_t *)bt_mesh_ext_config_get();
        if (!(cfg & (1u << 22))) {
            bt_mesh_timer_cancel(*(void **)(fsm + 44));
        }
    }
    *(uint32_t *)(fsm + 4) = 7;
    fsm_action_destroy_constprop_0(fsm);
}
