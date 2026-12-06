/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t g_is_mesh_started;
extern uint8_t g_is_root_fixed;
extern uint32_t g_mesh_is_root;
extern uint32_t g_log_level;
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_ie[58];
extern void **g_osi_funcs_p;

extern int32_t esp_mesh_send_root_switch(void *, uint32_t, uint32_t);
extern int32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

/* Keep these as external calls rather than compiler built-ins. */
extern void *mesh_memset(void *, int, size_t) __asm__("memset");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static void log_root_switch_error(unsigned line)
{
    static const char tag[] = "mesh";
    static const char file[] = "mesh_main.c";
    static const char not_started[] = "I (%d) %s: mesh is not started\n";
    static const char null_args[] = "I (%d) %s: %s %u null args\n";

    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
    if (log == NULL)
        return;

    uint32_t timestamp = ((mesh_timestamp_fn)osi[340 / 4])();
    if (line == 0)
        log(3, tag, not_started, timestamp, tag);
    else
        log(3, tag, null_args, timestamp, tag, file, line);
}

struct root_switch_queue_item {
    uint32_t event;
    uint32_t subtype;
    uint8_t payload[176];
};

uint32_t mesh_process_mgmt_root_switch(void *first, void *second,
                                       uint32_t third, uint32_t fourth)
{
    (void)third;
    (void)fourth;

    if (g_is_mesh_started == 0) {
        log_root_switch_error(0);
        return 0x4004;
    }

    if (first == NULL || second == NULL) {
        log_root_switch_error(first == NULL ? 1192u : 1193u);
        return 0x4008;
    }

    _Alignas(8) struct root_switch_queue_item item;
    mesh_memset(&item, 0, 184);
    mesh_memcpy(item.payload, second, 8);

    if (item.payload[0] == 1) {
        if (g_is_root_fixed == 0) {
            g_mesh_ext_vote_state[0] |= 4;
            g_mesh_ie[50] = 0;
        }
        item.event = 34;
        item.subtype = 2;
    } else {
        if (*(const unsigned char *)&g_mesh_is_root == 0)
            return 0x4015;

        (void)esp_mesh_send_root_switch(item.payload + 2, 1, 1);
        item.event = 32;
        item.subtype = 5;
    }

    (void)esp_mesh_push_to_nwk_queue(&item, 0);
    return 0x4015;
}
