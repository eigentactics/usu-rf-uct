/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_config_get(void);
extern int bt_mesh_ext_r_mutex_lock(void *mutex);
extern int bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void bt_mesh_ext_mutex_free(void *mutex);
extern uint16_t bt_mesh_uar_range_start(void *uar);
extern void bt_mesh_ext_free(void *ptr);

void remove_forwarding_table_entry(void *entry_ptr)
{
    uint8_t info[32];
    *(uint32_t *)(info + 0) = 2;
    memset(info + 4, 0, 28);

    uint8_t *e = (uint8_t *)entry_ptr;
    if (!e) {
        bt_mesh_lib_log_error("invalid argument change: %p forward: %p", (void *)info, (void *)e);
    } else {
        uint16_t orig = *(uint16_t *)(e + 24);
        uint8_t orig_sec = e[26];
        uint16_t uo = *(uint16_t *)(info + 4);
        uo = (uint16_t)((uo & 1u) | (orig << 1));
        uo = (uint16_t)((uo & ~1u) | (orig_sec != 0));
        *(uint16_t *)(info + 4) = uo;
        info[6] = orig_sec ? (uint8_t)(orig_sec + 1u) : 0;

        uint16_t dst = *(uint16_t *)(e + 36);
        uint8_t dst_sec = e[38];
        uint16_t ud = *(uint16_t *)(info + 8);
        ud = (uint16_t)((ud & 1u) | (dst << 1));
        ud = (uint16_t)((ud & ~1u) | (dst_sec != 0));
        *(uint16_t *)(info + 8) = ud;
        info[10] = dst_sec ? (uint8_t)(dst_sec + 1u) : 0;

        info[28] = (uint8_t)((info[28] & (uint8_t)~7) | (e[16] & 7u));
        info[29] = e[48];
        info[30] = e[50];
        bt_mesh_lib_log_info("DFTChge:Act:%d:Src:%04x:Dst:%04x", 2, orig, dst);
    }

    bt_mesh_lib_log_info("RmFdtEntry:Fn:%d:Src:%04x:Dst:%04x:Fix:%d", e[48], *(uint16_t *)(e + 24),
                         *(uint16_t *)(e + 36), *(uint32_t *)(e + 16) & 1u);

    void **funcs = (void **)bt_mesh_ext_funcs_get();
    void *(*get_mutex)(void *) = (void *(*)(void *))funcs[536 / 4];
    bt_mesh_ext_r_mutex_lock(get_mutex(*(void **)(e + 4)));

    funcs = (void **)bt_mesh_ext_funcs_get();
    void **(*get_list)(void *) = (void **(*)(void *))funcs[540 / 4];
    void **list = get_list(*(void **)(e + 4));
    void *head = list[0];
    if (head != NULL) {
        void *prev = NULL;
        void *cur = head;
        while (cur != e) {
            prev = cur;
            cur = *(void **)cur;
            if (!cur) {
                break;
            }
        }
        if (cur == e) {
            void *next = *(void **)e;
            void *tail = list[1];
            if (prev == NULL) {
                list[0] = next;
            } else {
                *(void **)prev = next;
            }
            if (e == tail) {
                list[1] = prev;
            }
            *(void **)e = NULL;
        }
    }

    funcs = (void **)bt_mesh_ext_funcs_get();
    get_mutex = (void *(*)(void *))funcs[536 / 4];
    bt_mesh_ext_r_mutex_unlock(get_mutex(*(void **)(e + 4)));

    bt_mesh_timer_free(e + 56);
    bt_mesh_timer_free(e + 60);
    bt_mesh_timer_free(e + 64);

    bt_mesh_ext_mutex_lock(*(void **)(e + 20));
    void *s1 = *(void **)(e + 28);
    while (s1 != NULL) {
        void *next = *(void **)s1;
        *(void **)(e + 28) = next;
        if (*(void **)(e + 32) == s1) {
            *(void **)(e + 32) = next;
        }
        bt_mesh_lib_log_debug("RmDepOri:%04x", bt_mesh_uar_range_start((uint8_t *)s1 + 4));
        bt_mesh_ext_free(s1);
        s1 = *(void **)(e + 28);
    }

    s1 = *(void **)(e + 40);
    while (s1 != NULL) {
        void *next = *(void **)s1;
        *(void **)(e + 40) = next;
        if (*(void **)(e + 44) == s1) {
            *(void **)(e + 44) = next;
        }
        bt_mesh_lib_log_debug("RmDepTar:%04x", bt_mesh_uar_range_start((uint8_t *)s1 + 4));
        bt_mesh_ext_free(s1);
        s1 = *(void **)(e + 40);
    }

    bt_mesh_ext_mutex_unlock(*(void **)(e + 20));
    bt_mesh_ext_mutex_free(*(void **)(e + 20));
    bt_mesh_ext_free(*(void **)(e + 20));
    *(void **)(e + 20) = NULL;

    uint8_t *disc = *(uint8_t **)(e + 8);
    if (disc) {
        *(uint32_t *)(disc + 12) = 0;
        bt_mesh_lib_log_debug("ClrDisFw:%p", (void *)disc);
    }
    uint8_t *fsm = *(uint8_t **)(e + 12);
    if (fsm) {
        *(uint32_t *)(fsm + 20) = 0;
        bt_mesh_lib_log_debug("ClrFsmFw:%p", (void *)fsm);
    }

    void *sub = *(void **)(e + 4);
    if (sub) {
        funcs = (void **)bt_mesh_ext_funcs_get();
        void (*fn532)(void *) = (void (*)(void *))funcs[532 / 4];
        fn532(sub);
    } else {
        bt_mesh_lib_log_warn("Update FDT update_id failed");
    }

    bt_mesh_ext_free(e);

    uint8_t *cfg = (uint8_t *)bt_mesh_ext_config_get();
    uint8_t arg0 = cfg[86];
    funcs = (void **)bt_mesh_ext_funcs_get();
    void (*fn696)(uint8_t, int, int, void *, int) = (void (*)(uint8_t, int, int, void *, int))funcs[696 / 4];
    fn696(arg0, 0, 0, info, 32);
}
