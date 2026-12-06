/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_myself_mbox[12];
extern uint8_t mesh_tcpip_mbox[12];
extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_tx_task[48];

extern void esp_mesh_send_block_event(void *, uint32_t);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static uint32_t mesh_load_word(const void *address)
{
    return *(const mesh_word_t *)address;
}

static void mesh_block_log(unsigned line)
{
    static const char tag[] = "mesh";
    static const char not_started[] = "I (%d) %s: mesh is not started\n";
    static const char null_args[] = "I (%d) %s: %s %u null args\n";
    static const char source[] = "mesh_schedule.c";

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != 0) {
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                if (line == 0u)
                    log(3u, tag, not_started, (int)timestamp, tag);
                else
                    log(3u, tag, null_args, (int)timestamp, tag, source, line);
            }
        }
    }
}

uint32_t esp_mesh_send_block_start(void *queue_arg, void *task_arg,
                                  uint32_t data_arg, uint32_t event_code)
{
    struct {
        uint8_t queue_id;
        uint32_t mailbox;
        uint32_t task;
        uint32_t data;
        uint32_t code;
    } event;

    if (g_is_mesh_started == 0u) {
        mesh_block_log(0u);
        return 0x4004u;
    }

    if (data_arg == 0u) {
        mesh_block_log(281u);
        return 0x4008u;
    }
    if (mesh_load_word((const void *)(uintptr_t)data_arg) == 0u) {
        mesh_block_log(282u);
        return 0x4008u;
    }
    if (event_code != 0x4012u && event_code != 0x400du)
        return UINT32_MAX;

    event.code = event_code;
    event.data = data_arg;

    if (event_code == 0x400du) {
        uint32_t queue_id = (uint32_t)(uintptr_t)queue_arg;
        event.task = 0u;

        if (queue_id == 3u) {
            event.mailbox = mesh_load_word(mesh_myself_mbox);
        } else if (queue_id == 4u) {
            event.mailbox = mesh_load_word(mesh_tcpip_mbox);
        } else {
            uintptr_t mailbox_addr = (uintptr_t)mesh_tx_mbox + 12u * queue_id;
            uint32_t mailbox = mesh_load_word((const void *)mailbox_addr);
            if (mailbox == 0u) {
                mesh_block_log(304u);
                return 0x4008u;
            }

            uintptr_t task_addr = (uintptr_t)mesh_tx_task + 24u * (uintptr_t)task_arg;
            uint32_t task = mesh_load_word((const void *)task_addr);
            if (task == 0u) {
                mesh_block_log(305u);
                return 0x4008u;
            }

            event.mailbox = mailbox;
            event.task = task;
        }
        event.queue_id = (uint8_t)queue_id;
    }

    esp_mesh_send_block_event(&event, 0u);
    return 0u;
}
