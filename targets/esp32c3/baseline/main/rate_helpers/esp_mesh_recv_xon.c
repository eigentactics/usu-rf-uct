/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t mesh_xreq_seqno;

extern uint32_t esp_mesh_send_xon(void *, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);
extern void esp_mesh_push_to_wnd_queue(void *, uint32_t);

/* Keep the six-byte copy as an external call. */
extern void *mesh_recv_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char mesh_tag[] = "mesh";
static const char mesh_schedule_file[] = "mesh_schedule.c";

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void log_recv_xon_error(unsigned line)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return;

    mesh_log_fn log_write = (mesh_log_fn)osi[83];
    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();

    if (line == 0) {
        log_write(3, mesh_tag, "I (%d) %s: mesh is not started\n",
                  timestamp, mesh_tag);
    } else {
        log_write(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                  timestamp, mesh_tag, mesh_schedule_file, line);
    }
}

uint32_t esp_mesh_recv_xon(void *arg, void *unused,
                           uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    if (!g_is_mesh_started) {
        log_recv_xon_error(0);
        return UINT32_C(0x4004);
    }

    uint8_t *desc = arg;
    if (desc == NULL) {
        log_recv_xon_error(1368);
        return UINT32_C(0x4008);
    }

    const uint8_t *frame = (const uint8_t *)(uintptr_t)load_le32(desc);
    if (frame == NULL) {
        log_recv_xon_error(1369);
        return UINT32_C(0x4008);
    }

    uint8_t kind = desc[18];
    if (kind > 1)
        return 0;

    uint32_t flags = load_le32(frame + 18);
    if ((flags & UINT32_C(0x100)) == 0)
        return 0;

    uint32_t sequence = load_le32(frame + 34);
    if (kind == 1) {
        uint32_t value = load_le32(frame + 38);
        return esp_mesh_send_xon(desc + 12, 1, 1, value, sequence, 0);
    }

    if (sequence == mesh_xreq_seqno) {
        struct {
            uint32_t window;
            uint32_t value;
            uint8_t address[6];
        } entry;

        entry.window = (flags >> 9) & UINT32_C(31);
        entry.value = load_le32(frame + 38);
        mesh_recv_copy(entry.address, desc + 12, sizeof entry.address);
        esp_mesh_push_to_wnd_queue(&entry, 0);
    }

    return 0;
}
