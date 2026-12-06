/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint32_t s_extra_toSelf_qsize;
extern uint32_t s_extra_toDS_qsize;
extern uint8_t mesh_myself_mbox[12];
extern uint8_t mesh_tcpip_mbox[12];
extern void **g_osi_funcs_p;
extern bool esp_mesh_is_root(void);

typedef void (*osi_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*osi_timestamp_fn)(void);
typedef uint32_t (*osi_queue_waiting_fn)(void *);

enum {
    OSI_QUEUE_WAITING = 120 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

/* The first word of each mailbox is its queue handle. */
typedef uint32_t mailbox_word __attribute__((__may_alias__));

static void *mailbox_queue(const uint8_t *mbox)
{
    return (void *)(uintptr_t)*(const mailbox_word *)(const void *)mbox;
}

static uint32_t mailbox_waiting(const uint8_t *mbox)
{
    void *queue = mailbox_queue(mbox);
    if (queue == 0)
        return 0;

    return ((osi_queue_waiting_fn)g_osi_funcs_p[OSI_QUEUE_WAITING])(queue);
}

uint32_t esp_mesh_print_rxQ_waiting(void)
{
    static const char tag[] = "mesh";
    uint32_t level = g_log_level;
    uint32_t result = 0;
    unsigned null_line = 0;
    bool root = false;

    if (!g_is_mesh_started) {
        result = 0x4004;
    } else if (mailbox_queue(mesh_tcpip_mbox) == 0) {
        result = 0x4008;
        null_line = 116;
    } else if (mailbox_queue(mesh_myself_mbox) == 0) {
        result = 0x4008;
        null_line = 117;
    } else {
        root = esp_mesh_is_root();
    }

    if (level <= 2)
        return result;

    void **osi = g_osi_funcs_p;
    if (osi == 0)
        return result;

    osi_log_fn log_write = (osi_log_fn)osi[OSI_LOG_WRITE];
    if (log_write == 0)
        return result;

    int timestamp = (int)((osi_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();

    if (result == 0x4004) {
        log_write(3, tag, "I (%d) %s: mesh is not started\n",
                  timestamp, tag);
        return result;
    }

    if (result == 0x4008) {
        log_write(3, tag, "I (%d) %s: %s %u null args\n",
                  timestamp, tag, "mesh.c", null_line);
        return result;
    }

    uint32_t self_cfg = g_mesh_xon_cfg_qsize;
    uint32_t self_extra = s_extra_toSelf_qsize;
    uint32_t self_max = self_cfg + self_extra;
    uint32_t self_waiting = mailbox_waiting(mesh_myself_mbox);

    if (root) {
        uint32_t tods_cfg = g_mesh_xon_cfg_qsize;
        uint32_t tods_extra = s_extra_toDS_qsize;
        uint32_t tods_max = tods_cfg + tods_extra;
        uint32_t tods_waiting = mailbox_waiting(mesh_tcpip_mbox);

        log_write(3, tag,
                  "I (%d) %s: [RXQ]<max:%d = cfg:%d + extra:%d>self:%d, "
                  "<max:%d = cfg:%d + extra:%d>tods:%d\n",
                  timestamp, tag, (int)self_max, (int)self_cfg,
                  (int)self_extra, (int)self_waiting, (int)tods_max,
                  (int)tods_cfg, (int)tods_extra, (int)tods_waiting);
    } else {
        log_write(3, tag,
                  "I (%d) %s: [RXQ]<max:%d,cfg:%d+extra:%d>SELF:%d\n",
                  timestamp, tag, (int)self_max, (int)self_cfg,
                  (int)self_extra, (int)self_waiting);
    }

    return 0;
}
