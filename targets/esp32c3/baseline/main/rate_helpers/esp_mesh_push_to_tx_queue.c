/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint8_t is_mesh_tx_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint8_t MESH_BCAST_ADDR[6];
extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_tx_task[48];
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_send_block_start(uint8_t, uint32_t, void *, uint32_t);
extern uint32_t esp_mesh_process_txupQ_pending(uint8_t, void *);
extern uint32_t mesh_check_tid_mbox_full(uint32_t, uint32_t, void *);
extern void esp_mesh_txupQ_pending(void *, uint32_t, uint32_t,
                                   const char *, uint32_t);
extern const char *tx_msg_id2str(uint8_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_clock_fn)(void);
typedef uint32_t (*mesh_queue_depth_fn)(void *);
typedef uint32_t (*mesh_queue_send_fn)(void *, const void *, void *);

enum {
    OSI_QUEUE_SEND = 108 / 4,
    OSI_QUEUE_SEND_ALT = 112 / 4,
    OSI_QUEUE_DEPTH = 120 / 4,
    OSI_LOG = 332 / 4,
    OSI_LOG_CLOCK = 340 / 4
};

typedef uint32_t mesh_alias_word __attribute__((__may_alias__));

static uint32_t aligned_word(const void *p)
{
    return *(const mesh_alias_word *)p;
}

static uint32_t packed_word(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uint8_t *packet_from(const void *item)
{
    return (uint8_t *)(uintptr_t)aligned_word(item);
}

static mesh_log_fn mesh_logger(void **osi)
{
    return osi != NULL ? (mesh_log_fn)osi[OSI_LOG] : (mesh_log_fn)0;
}

static uint32_t mesh_log_clock(void **osi)
{
    return ((mesh_clock_fn)osi[OSI_LOG_CLOCK])();
}

static void log_null_argument(unsigned line)
{
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = mesh_logger(osi);
        if (log != NULL) {
            uint32_t now = mesh_log_clock(osi);
            log(3, "mesh",
                "I (%d) %s: %s %u null args\n", now, "mesh", "mesh_schedule.c", line);
        }
    }
}

uint32_t esp_mesh_push_to_tx_queue(void *item, void *wait_arg,
                                   uint32_t unused2, uint32_t unused3)
{
    const uint32_t special = UINT32_C(0x00800000);
    const uint32_t upstream = UINT32_C(0x01000000);
    const uint32_t group = UINT32_C(0x08000000);
    const uint32_t direction_mask = UINT32_C(0x0000c000);
    const uint32_t alternate = UINT32_C(0x00000100);
    uint32_t tid;
    uint32_t task_index = 0;

    (void)unused2;
    (void)unused3;

    if (!g_is_mesh_started) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            mesh_log_fn log = mesh_logger(osi);
            if (log != NULL) {
                uint32_t now = mesh_log_clock(osi);
                log(3, "mesh",
                    "I (%d) %s: mesh is not started\n", now, "mesh");
            }
        }
        return 0x4004;
    }

    if (!is_mesh_tx_started)
        return 0x4004;

    if (item == NULL) {
        log_null_argument(631);
        return 0x4008;
    }

    uint8_t *packet = packet_from(item);
    uint8_t *header = packet_from(packet);
    if (header == NULL) {
        log_null_argument(633);
        return 0x4008;
    }

    uint32_t base_size = g_mesh_topology != 0 ? 33u : 28u;
    uint32_t flags = packed_word(header + 18);
    const uint8_t *option =
        (const uint8_t *)((uintptr_t)header + 14u + base_size);

    if ((flags & special) != 0) {
        tid = 5;
    } else if ((flags & alternate) != 0) {
        tid = packet[18] == 1 ? 7u : 6u;
    } else if ((flags & direction_mask) != 0) {
        tid = packet[18] == 0 ? 17u : 1u;
    } else {
        tid = packet[18] == 0 ? 0u : 2u;
    }

    if ((flags & group) != 0 ||
        memcmp(header + 22, MESH_BCAST_ADDR, 6) == 0 ||
        ((header[22] & 1u) != 0 && (header[14] & 32u) == 0)) {
        if (!((((flags & upstream) != 0 &&
                4u * header[15] - base_size > 3u) ||
               ((flags & special) != 0 &&
                4u * header[15] - base_size > 2u)) &&
              option[0] == 2)) {
            tid = 8;
        }
    }

    if (tid == 0 || tid == 17) {
        task_index = 1;
        if ((flags & direction_mask) != 0 && (flags & upstream) != 0) {
            if ((aligned_word(packet + 40) & 1u) != 0)
                return 0x4008;

            if (g_log_level > 2) {
                void **osi = g_osi_funcs_p;
                mesh_log_fn log = mesh_logger(osi);
                if (log != NULL) {
                    uint32_t now = mesh_log_clock(osi);
                    log(3, "mesh",
                        "I (%d) %s: %d[XON]Up stream data should be TOS, from child %02x:%02x:%02x:%02x:%02x:%02x\n", now, "mesh", 681,
                        header[28], header[29], header[30],
                        header[31], header[32], header[33]);
                    if ((aligned_word(packet_from(item) + 40) & 1u) != 0)
                        return 0x4008;
                }
            }

            void **osi = g_osi_funcs_p;
            mesh_log_fn log = mesh_logger(osi);
            if (log != NULL) {
                uint32_t now = mesh_log_clock(osi);
                log(1, "mesh",
                    "E (%d) %s: [%s,%d] pandora\n\n", now, "mesh", "mesh_schedule.c", 684);
            }
            return 0x4008;
        }
    }

    void *queue = (void *)(uintptr_t)aligned_word(
        (const void *)((uintptr_t)mesh_tx_mbox + 12u * tid));

    if (queue != NULL) {
        uint32_t depth =
            ((mesh_queue_depth_fn)g_osi_funcs_p[OSI_QUEUE_DEPTH])(queue);
        if (depth >= g_mesh_xon_cfg_qsize) {
            packet = packet_from(item);
            if (packet != NULL && (aligned_word(packet + 40) & 3u) == 1) {
                if (esp_mesh_send_block_start((uint8_t)tid, task_index,
                                              packet, 0x400d) == 0)
                    return 0x400d;

                if (g_log_level > 2) {
                    void **osi = g_osi_funcs_p;
                    mesh_log_fn log = mesh_logger(osi);
                    if (log != NULL) {
                        uint32_t now = mesh_log_clock(osi);
                        const char *name = tx_msg_id2str((uint8_t)tid);
                        log(3, "mesh",
                            "I (%d) %s: %d[block]start fail, q full for tid:%s\n", now, "mesh", 707, name);
                    }
                }
                return UINT32_MAX;
            }
        }
    }

    uint32_t result =
        esp_mesh_process_txupQ_pending((uint8_t)tid, packet_from(item));
    if (result != 0) {
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = mesh_logger(osi);
        if (log != NULL) {
            uint32_t now = mesh_log_clock(osi);
            packet = packet_from(item);
            uint32_t sequence = packed_word(header + 38);
            const char *origin =
                (aligned_word(packet + 40) & 1u) != 0 ? "xmit" : "forward";
            uint8_t sa[6];
            uint8_t da[6];
            for (unsigned i = 0; i < 6; ++i) {
                sa[i] = header[28 + i];
                da[i] = header[22 + i];
            }
            const char *name = tx_msg_id2str((uint8_t)tid);
            log(2, "mesh",
                "W (%d) %s: [%s,%d] <MESH_ERR_DISCARD_DUPLICATE>err:0x%x, the asked xseqno:%d, %s[SA]%02x:%02x:%02x:%02x:%02x:%02x[DA]%02x:%02x:%02x:%02x:%02x:%02x, tid:%s\n", now, "mesh", "mesh_schedule.c", 716,
                result, sequence, origin,
                sa[0], sa[1], sa[2], sa[3], sa[4], sa[5],
                da[0], da[1], da[2], da[3], da[4], da[5], name);
        }
        return result;
    }

    result = mesh_check_tid_mbox_full(tid, task_index, packet_from(item));
    if (result != 0) {
        if ((packed_word(header + 18) & upstream) != 0 &&
            (tid == 0 || tid == 2)) {
            uint32_t sequence = packed_word(header + 38);
            esp_mesh_txupQ_pending(packet_from(item), tid, sequence,
                                   "esp_mesh_push_to_tx_queue",
                                   tid == 0 ? 751u : 753u);
        }
        return result;
    }

    unsigned send_slot = OSI_QUEUE_SEND;
    if ((aligned_word(packet_from(item) + 40) & 1u) != 0) {
        flags = packed_word(header + 18);
        if ((flags & alternate) == 0) {
            int has_option = 0;
            send_slot = OSI_QUEUE_SEND_ALT;
            if ((flags & upstream) != 0) {
                uint32_t size = 4u * header[15];
                uint32_t base = g_mesh_topology != 0 ? 33u : 28u;
                has_option = size - base > 3u;
            }
            if (!has_option && (flags & special) != 0) {
                uint32_t size = 4u * header[15];
                uint32_t base = g_mesh_topology != 0 ? 33u : 28u;
                has_option = size - base > 2u;
            }
            if (has_option && option[0] == 5)
                send_slot = OSI_QUEUE_SEND;
        }
    }

    if (((mesh_queue_send_fn)g_osi_funcs_p[send_slot])(
            queue, item, wait_arg) != 1)
        return 0x400c;

    void *task_queue = (void *)(uintptr_t)aligned_word(
        mesh_tx_task + 24u * task_index);
    if (tid > 3 ||
        ((mesh_queue_depth_fn)g_osi_funcs_p[OSI_QUEUE_DEPTH])(queue) <= 31) {
        ((mesh_queue_send_fn)g_osi_funcs_p[OSI_QUEUE_SEND])(
            task_queue, &tid, NULL);
    }

    return 0;
}
