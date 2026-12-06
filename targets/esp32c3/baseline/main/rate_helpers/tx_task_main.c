/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_task[48];
extern uint8_t mesh_tx_mbox[168];
extern void **g_osi_funcs_p;

extern void mesh_mutex_lock(void *mutex, const char *func, unsigned line);
extern void mesh_mutex_unlock(void *mutex, const char *func, unsigned line);
extern uint32_t mesh_ps_tx(uint32_t mode, uint32_t queue, void *packet,
                           uint32_t attempt, uint32_t pending,
                           uint8_t *done);

typedef uint32_t tx_word __attribute__((__may_alias__));
typedef uint32_t (*tx_queue_count_fn)(void *);
typedef uint32_t (*tx_queue_receive_fn)(void *, uint32_t *, uint32_t);
typedef void (*tx_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*tx_timestamp_fn)(void);

static const char tx_func_name[] = "tx_task_main";
static const char tx_log_tag[] = "mesh";
static const char tx_source_file[] = "mesh_schedule.c";
static const char tx_break_format[] = "W (%d) %s: [%s,%d] <break>tx\n";

static inline uint32_t tx_load_word(const void *p)
{
    return *(const tx_word *)p;
}

static inline void *tx_mbox_handle(uint32_t queue, uint32_t offset)
{
    return (void *)(uintptr_t)tx_load_word(mesh_tx_mbox + 12u * queue + offset);
}

static inline uint32_t tx_queue_count(uint32_t queue)
{
    tx_queue_count_fn count = (tx_queue_count_fn)g_osi_funcs_p[30];
    return count(tx_mbox_handle(queue, 0));
}

static inline uint32_t tx_queue_receive(void *queue, uint32_t *item)
{
    tx_queue_receive_fn receive = (tx_queue_receive_fn)g_osi_funcs_p[29];
    return receive(queue, item, UINT32_MAX);
}

uint32_t tx_task_main(uint32_t queue, uint32_t done_addr, uint32_t running_addr)
{
    void *control_queue = (void *)(uintptr_t)tx_load_word(mesh_tx_task);
    uint8_t *done = (uint8_t *)(uintptr_t)done_addr;
    uint32_t packet = 0;
    uint32_t attempt = 0;

    uint32_t pending = tx_queue_count(6);
    pending += tx_queue_count(7);
    pending += tx_queue_count(5);
    pending += tx_queue_count(2);
    pending += tx_queue_count(1);
    pending += tx_queue_count(8);

    for (;;) {
        if (queue == 14u) {
            if (tx_queue_count(6) != 0)
                queue = 6;
            else if (tx_queue_count(7) != 0)
                queue = 7;
            else if (tx_queue_count(2) != 0)
                queue = 2;
            else if (tx_queue_count(5) != 0)
                queue = 5;
            else if (tx_queue_count(1) != 0)
                queue = 1;
            else if (tx_queue_count(8) != 0)
                queue = 8;
            else {
                queue = 14;
                if (tx_queue_receive(control_queue, &queue) != 1u ||
                    queue != 15u) {
                    queue = 14;
                    continue;
                }

                *(uint8_t *)(uintptr_t)running_addr = 0;
                void **osi = g_osi_funcs_p;
                if (osi != 0) {
                    tx_log_fn log = (tx_log_fn)osi[83];
                    if (log != 0) {
                        tx_timestamp_fn timestamp = (tx_timestamp_fn)osi[85];
                        uint32_t now = timestamp();
                        log(2, tx_log_tag, tx_break_format, (int)now,
                            tx_log_tag, tx_source_file, 0x846);
                    }
                }
                return packet;
            }
        }

        packet = 0;
        if (queue - 5u <= 3u) {
            mesh_mutex_lock(tx_mbox_handle(queue, 4), tx_func_name, 0x85f);
            uint32_t received =
                tx_queue_receive(tx_mbox_handle(queue, 0), &packet);
            mesh_mutex_unlock(tx_mbox_handle(queue, 4), tx_func_name,
                              received == 1u ? 0x864 : 0x861);
            if (received != 1u)
                continue;
        } else if (tx_queue_receive(tx_mbox_handle(queue, 0), &packet) != 1u) {
            continue;
        }

        ++attempt;
        uint8_t *entry = (uint8_t *)(uintptr_t)packet;
        tx_word *flags = (tx_word *)(entry + 40);
        *flags = (*flags & UINT32_C(0xffffc1ff)) | ((queue & 31u) << 9);

        if (mesh_ps_tx(0, queue, entry, attempt, pending, done) != 0 ||
            *done != 0)
            return packet;

        queue = 14;
    }
}
