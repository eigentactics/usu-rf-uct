/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_tx_task[48];
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern void **g_osi_funcs_p;

extern uint32_t mesh_ps_tx(uint32_t, uint32_t, uint32_t,
                           uint32_t, uint32_t, uint32_t);
extern void mesh_xon_flush_packets(void);
extern void esp_mesh_tx_tid_flush(void);

typedef int (*queue_receive_fn)(void *, void *, uint32_t);
typedef uint32_t (*queue_count_fn)(void *);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);

static void *load_queue(const uint8_t *slot)
{
    void *queue;
    __builtin_memcpy(&queue, slot, sizeof queue);
    return queue;
}

static uint8_t mesh_root_byte(void)
{
    return *(const unsigned char *)&g_mesh_is_root;
}

uint32_t xon_task_main(uint32_t queue_index, uint32_t tx_flag,
                       uint32_t running_flag)
{
    static const char tag[] = "mesh";
    static const char source_file[] = "mesh_schedule.c";
    static const char break_format[] = "W (%d) %s: [%s,%d] <break>xon\n";
    static const char flush_format[] = "I (%d) %s: <flush>%s\n";

    void *control_queue = load_queue(mesh_tx_task + 24);
    uint32_t packet = 0;
    uint32_t count = 0;
    uint32_t initial_pending =
        ((queue_count_fn)g_osi_funcs_p[30])(load_queue(mesh_tx_mbox));

    for (;;) {
        if (queue_index == 14) {
            uint32_t pending =
                ((queue_count_fn)g_osi_funcs_p[30])(load_queue(mesh_tx_mbox));

            if (pending == 0) {
                queue_index = 14;
                if (((queue_receive_fn)g_osi_funcs_p[29])(
                        control_queue, &queue_index, UINT32_MAX) == 1) {
                    if (queue_index == 15) {
                        *(uint8_t *)(uintptr_t)running_flag = 0;
                        void **osi = g_osi_funcs_p;
                        if (osi && osi[83]) {
                            log_write_fn log_write = (log_write_fn)osi[83];
                            uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                            log_write(2, tag, break_format, timestamp, tag,
                                      source_file, 0xabf);
                        }
                        return packet;
                    }

                    if (queue_index == 16) {
                        if (g_log_level > 2) {
                            void **osi = g_osi_funcs_p;
                            if (osi && osi[83]) {
                                log_write_fn log_write = (log_write_fn)osi[83];
                                uint32_t timestamp =
                                    ((log_timestamp_fn)osi[85])();
                                const char *role =
                                    mesh_root_byte() ? "root" : "non-root";
                                log_write(3, tag, flush_format, timestamp,
                                          tag, role);
                            }
                        }
                        mesh_xon_flush_packets();
                        if (mesh_root_byte())
                            esp_mesh_tx_tid_flush();
                    }
                }

                queue_index = 14;
                continue;
            }
            queue_index = 0;
        }

        packet = 0;
        void *queue = load_queue(mesh_tx_mbox + 12u * queue_index);
        if (((queue_receive_fn)g_osi_funcs_p[29])(
                queue, &packet, UINT32_MAX) == 1) {
            uint32_t index = queue_index;
            uint32_t flags;
            uint8_t *field = (uint8_t *)(uintptr_t)(packet + 40u);

            ++count;
            __builtin_memcpy(&flags, field, sizeof flags);
            flags = (flags & UINT32_C(0xffffc1ff)) | ((index & 31u) << 9);
            __builtin_memcpy(field, &flags, sizeof flags);

            if (mesh_ps_tx(1, index, packet, count, initial_pending, tx_flag) != 0 ||
                *(const uint8_t *)(uintptr_t)tx_flag != 0)
                return packet;
        }
        queue_index = 14;
    }
}
