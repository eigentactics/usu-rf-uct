/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_mesh_current_parent[92];
extern uint8_t mesh_ack_state_mbox[12];
extern uint32_t g_log_level;
extern uint32_t g_mesh_packet_lifetime;
extern uint32_t mesh_be_xmit_seqno;
extern void **g_osi_funcs_p;

extern void wifi_get_macaddr(uint32_t interface, uint8_t *mac);
extern uint32_t esp_wifi_mesh_tx(uint32_t interface, void *frame,
                                uint32_t length, const uint8_t *destination);
extern int32_t esp_mesh_get_child_idx_lock(const uint8_t *destination);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef int64_t (*mesh_time_fn)(void);
typedef uint32_t (*mesh_ticks_fn)(uint32_t);
typedef int32_t (*mesh_queue_recv_fn)(void *, void *, uint32_t);

static uint16_t mesh_load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t mesh_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void mesh_store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static void mesh_best_effort_log(unsigned line)
{
    static const char tag[] = "mesh";
    void **osi;
    mesh_log_fn log;
    uint32_t timestamp;

    if (g_log_level <= 2)
        return;
    osi = g_osi_funcs_p;
    if (osi == NULL)
        return;
    log = (mesh_log_fn)osi[83];
    if (log == NULL)
        return;

    timestamp = ((mesh_timestamp_fn)osi[85])();
    if (line == 0) {
        log(3, tag, "I (%d) %s: mesh is not started\n", timestamp, tag);
    } else {
        log(3, tag, "I (%d) %s: %s %u null args\n",
            timestamp, tag, "mesh_schedule.c", line);
    }
}

static int64_t mesh_best_effort_time(void)
{
    return ((mesh_time_fn)g_osi_funcs_p[66])();
}

uint32_t esp_mesh_best_effort_tx(void *descriptor, void *result,
                                uint32_t arg2, uint32_t arg3)
{
    uint8_t *desc = descriptor;
    uint8_t *packet;
    uint8_t *frame;
    uint8_t *destination;
    volatile uint32_t *const sequence_counter = &mesh_be_xmit_seqno;
    uint32_t sequence;
    int64_t start;
    uint32_t ack[2];
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    int (*volatile compare_bytes)(const void *, const void *, size_t) = memcmp;

    (void)arg2;
    (void)arg3;

    if (!g_is_mesh_started) {
        mesh_best_effort_log(0);
        return UINT32_C(0x4004);
    }
    if (desc == NULL) {
        mesh_best_effort_log(890);
        return UINT32_C(0x4008);
    }
    packet = (uint8_t *)(uintptr_t)mesh_load_le32(desc);
    if (packet == NULL) {
        mesh_best_effort_log(891);
        return UINT32_C(0x4008);
    }
    if (result == NULL) {
        mesh_best_effort_log(892);
        return UINT32_C(0x4008);
    }
    if (mesh_load_le32(packet + 18) & UINT32_C(0x0000c000))
        return UINT32_MAX;

    sequence = *sequence_counter + UINT32_C(1);
    if (sequence > UINT32_C(0x0ffffffe))
        sequence = 1;
    *sequence_counter = sequence;
    mesh_store_le32(packet + 34, *sequence_counter);

    start = mesh_best_effort_time();
    destination = desc + 6;
    frame = (uint8_t *)(uintptr_t)mesh_load_le32(desc);
    copy_bytes(frame, destination, 6);
    wifi_get_macaddr(desc[18], frame + 6);
    frame[12] = 0xee;
    frame[13] = 0xee;

    for (;;) {
        uint32_t length = mesh_load_le16(desc + 4);
        void *tx_frame = (void *)(uintptr_t)mesh_load_le32(desc);
        uint32_t interface = desc[18];
        uint32_t tx_result = esp_wifi_mesh_tx(interface, tx_frame, length,
                                             destination);
        if (tx_result != 0) {
            *(uint32_t *)result = tx_result;
            return tx_result;
        }

        ack[1] = 8;
        uint32_t wait_ms = g_mesh_packet_lifetime;
        void **osi = g_osi_funcs_p;
        void *queue = (void *)(uintptr_t)mesh_load_le32(mesh_ack_state_mbox);
        mesh_queue_recv_fn receive = (mesh_queue_recv_fn)osi[29];
        if (wait_ms > 5000)
            wait_ms = 5000;
        uint32_t ticks = ((mesh_ticks_fn)osi[40])(wait_ms);
        if (receive(queue, ack, ticks) != 1) {
            ack[1] = 6;
            break;
        }
        if (ack[0] == mesh_load_le32(packet + 34) && ack[1] == 1)
            break;

        interface = desc[18];
        if ((interface == 0 && !g_is_wifi_connected) ||
            (interface == 1 && esp_mesh_get_child_idx_lock(destination) == -1)) {
            ack[1] = 7;
            break;
        }

        int64_t probe = mesh_best_effort_time();
        uint64_t now = (uint64_t)mesh_best_effort_time();
        uint64_t elapsed;
        if (probe < start) {
            /* Retail complements only the low word: now + hi:~lo + 1
             * (= now + hi:0 + 2^32 - lo). */
            elapsed = now + (((uint64_t)start & UINT64_C(0xffffffff00000000)) |
                             (uint32_t)~(uint32_t)start) + 1u;
        } else {
            elapsed = now - (uint64_t)start;
        }

        uint32_t lifetime = g_mesh_packet_lifetime;
        if ((elapsed & UINT64_C(0x8000000000000000)) == 0 &&
            (elapsed >> 10) > lifetime)
            break;

        if ((mesh_load_le32(packet + 18) & UINT32_C(0x0100c000)) ==
            UINT32_C(0x01000000)) {
            uint32_t field = mesh_load_le32(packet + 38);
            if (field != 0 && field != UINT32_C(0x0fffffff) &&
                compare_bytes(destination, g_mesh_current_parent, 6) != 0)
                break;
        }
    }

    *(uint32_t *)result = ack[1];
    return 0;
}
