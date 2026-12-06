/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_mbox[168];
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void print_txupQ_pending(uint32_t, const char *, uint32_t);
extern void esp_mesh_print_txQ_waiting(void);

typedef int32_t (*queue_waiting_fn)(void *);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

static const char mesh_log_tag[] = "mesh";
static const char mesh_check_name[] = "mesh_check_tid_mbox_full";
static const char mesh_mgmt_log_strings[] =
    "xmit\0\0\0\0"
    "forward\0"
    "I (%d) %s: %d<TXQ>%s remove announce, mgmt q full, pending:%d, max:%d, "
    "from child:%02x:%02x:%02x:%02x:%02x:%02x, seqno:%d\n";

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t mesh_check_tid_mbox_full(uint32_t tid, uint32_t unused, void *arg)
{
    const uint8_t *entry = (const uint8_t *)
        ((uintptr_t)mesh_tx_mbox + tid * 12u);
    void *queue = (void *)(uintptr_t)load_le32(entry);
    const uint8_t *meta;
    const uint8_t *packet;
    unsigned header_offset;
    int32_t waiting;
    int32_t limit;

    (void)unused;
    if (queue == 0)
        return UINT32_MAX;

    header_offset = g_mesh_topology ? 33u : 28u;
    meta = (const uint8_t *)arg;
    packet = (const uint8_t *)(uintptr_t)load_le32(meta);
    waiting = ((queue_waiting_fn)g_osi_funcs_p[30])(queue);

    switch (tid) {
    case 0:
    case 1:
    case 2:
    case 3:
    case 4:
        limit = (int32_t)g_mesh_xon_cfg_qsize;
        if (waiting >= limit) {
            if (tid == 0)
                print_txupQ_pending(0, mesh_check_name, 567);
            esp_mesh_print_txQ_waiting();
        }
        if (limit > 1)
            --limit;
        break;

    case 5:
        limit = 2 * ((int32_t)g_mesh_ext_cfg[189] + 16);
        if (waiting >= limit) {
            uint32_t flags = load_le32(packet + 18);
            if (((flags & UINT32_C(0x01000000)) != 0 &&
                 (uint32_t)packet[15] * 4u -
                     (g_mesh_topology ? 33u : 28u) > 3u) ||
                ((flags & UINT32_C(0x00800000)) != 0 &&
                 (uint32_t)packet[15] * 4u -
                     (g_mesh_topology ? 33u : 28u) > 2u)) {
                if (packet[header_offset + 14] == 4 && g_log_level > 2u) {
                    void **osi = g_osi_funcs_p;
                    if (osi != 0 && osi[83] != 0) {
                        log_write_fn write_log = (log_write_fn)osi[83];
                        uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                        const char *direction = mesh_mgmt_log_strings +
                            ((load_le32(meta + 40) & 1u) ? 0u : 8u);
                        int32_t pending =
                            ((queue_waiting_fn)g_osi_funcs_p[30])(queue);
                        int seqno = (int)load_le32(packet + 34);

                        write_log(3, mesh_log_tag, mesh_mgmt_log_strings + 16,
                                  (int)timestamp, mesh_log_tag, 577, direction,
                                  (int)pending, (int)limit,
                                  (unsigned)meta[12], (unsigned)meta[13],
                                  (unsigned)meta[14], (unsigned)meta[15],
                                  (unsigned)meta[16], (unsigned)meta[17], seqno);
                    }
                }
            }
        }
        --limit;
        break;

    case 6:
    case 12:
    case 13:
        limit = 1;
        break;

    case 7:
        limit = 2 * (int32_t)g_mesh_ext_cfg[189];
        if (limit == 0)
            limit = 1;
        break;

    case 8:
        limit = 31;
        break;

    default:
        limit = 0;
        break;
    }

    return waiting >= limit ? UINT32_C(0x400d) : 0u;
}
