/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint8_t send_block_mbox[12];
extern void **g_osi_funcs_p;

enum {
    OSI_QUEUE_SEND = 108 / 4,
    OSI_QUEUE_PENDING = 120 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

typedef int (*queue_send_fn)(void *, const void *, uint32_t);
typedef uint32_t (*queue_pending_fn)(void *);
typedef void (*log_write_fn)(int, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);
typedef uint32_t mesh_word_t __attribute__((__may_alias__));

static const char mesh_tag[] = "mesh";
static const char mesh_source[] = "mesh_schedule.c";

static uint32_t mesh_load_word(const void *p)
{
    return *(const mesh_word_t *)p;
}

static void *block_queue(void)
{
    return (void *)(uintptr_t)mesh_load_word(send_block_mbox);
}

static void log_null_argument(int line)
{
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[OSI_LOG_WRITE];
            if (log_write != 0) {
                uint32_t timestamp =
                    ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                log_write(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                          (int)timestamp, mesh_tag, mesh_source, (unsigned)line);
            }
        }
    }
}

uint32_t esp_mesh_send_block_event(void *event, void *unused_pointer,
                                   uint32_t unused_word0, uint32_t unused_word1)
{
    (void)unused_pointer;
    (void)unused_word0;
    (void)unused_word1;

    if (!g_is_mesh_started) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                log_write_fn log_write = (log_write_fn)osi[OSI_LOG_WRITE];
                if (log_write != 0) {
                    uint32_t timestamp =
                        ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                    log_write(3, mesh_tag, "I (%d) %s: mesh is not started\n",
                              (int)timestamp, mesh_tag);
                }
            }
        }
        return 0x4004u;
    }

    if (event == 0) {
        log_null_argument(318);
        return 0x4008u;
    }

    void *queue = block_queue();
    if (queue == 0) {
        log_null_argument(319);
        return 0x4008u;
    }

    if (((queue_send_fn)g_osi_funcs_p[OSI_QUEUE_SEND])(queue, event, 0) == 1)
        return 0;

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[OSI_LOG_WRITE];
            if (log_write != 0) {
                uint32_t timestamp =
                    ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                uint32_t pending = 0;
                queue = block_queue();
                if (queue != 0) {
                    pending = ((queue_pending_fn)
                               g_osi_funcs_p[OSI_QUEUE_PENDING])(queue);
                }

                const uint8_t *entry = event;
                uint32_t reason = mesh_load_word(entry + 16);
                const char *reason_text =
                    reason == 0x4012u ? "no window" : "q full";
                const uint8_t *packet =
                    (const uint8_t *)(uintptr_t)mesh_load_word(entry + 12);
                int tid = entry[0];
                const char *suffix =
                    packet != 0 && (mesh_load_word(packet + 40) & 3u) == 1u
                        ? "[block]" : "";

                log_write(3, mesh_tag,
                          "I (%d) %s: %d[block]push to block q fail, pending:%d, "
                          "reason:0x%x[%s], tid:%d%s\n",
                          (int)timestamp, mesh_tag, 324, (int)pending,
                          (unsigned)reason, reason_text, tid, suffix);
            }
        }
    }

    if (block_queue() != 0) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[OSI_LOG_WRITE];
            if (log_write != 0) {
                uint32_t timestamp =
                    ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
                log_write(1, mesh_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                          (int)timestamp, mesh_tag, mesh_source, 333);
            }
        }
    }

    return 0x400cu;
}
