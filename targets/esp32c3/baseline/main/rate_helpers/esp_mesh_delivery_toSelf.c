/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t mesh_myself_mbox[12];
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern uint32_t esp_mesh_push_to_myself_queue(void *, uint32_t);
extern uint32_t esp_mesh_send_block_start(uint32_t, uint32_t, void *, uint32_t);
extern int32_t mesh_topo_get_ttl(void *, void *);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef uint32_t (*mesh_ticks_fn)(uint32_t);
typedef uint32_t (*mesh_pending_fn)(void *);

static const char mesh_tag[] = "mesh";
static const char mesh_source[] = "mesh_main.c";

static uint32_t self_load_le32(const void *p)
{
    const uint8_t *b = p;

    return (uint32_t)b[0] |
           ((uint32_t)b[1] << 8) |
           ((uint32_t)b[2] << 16) |
           ((uint32_t)b[3] << 24);
}

static unsigned self_load_le16(const void *p)
{
    const uint8_t *b = p;

    return (unsigned)b[0] | ((unsigned)b[1] << 8);
}

static unsigned self_option_offset(void)
{
    return g_mesh_topology == 0 ? 28u : 33u;
}

static int self_has_option(const uint8_t *frame, uint32_t flags)
{
    if ((flags & UINT32_C(0x01000000)) != 0 &&
        4u * frame[15] - self_option_offset() > 3u)
        return 1;

    if ((flags & UINT32_C(0x00800000)) != 0 &&
        4u * frame[15] - self_option_offset() > 2u)
        return 1;

    return 0;
}

static void self_log_null(int line)
{
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;

        if (osi != 0 && osi[83] != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();

            log(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                (int32_t)timestamp, mesh_tag, mesh_source, (unsigned)line);
        }
    }
}

uint32_t esp_mesh_delivery_toSelf(void *arg, void *unused1,
                                uint32_t unused2, uint32_t unused3)
{
    void *item = arg;
    uint32_t event[46];
    uint8_t *frame;
    uint8_t *header;
    uint8_t *option = 0;
    uint32_t flags;
    uint32_t mode;
    uint32_t ticks;
    uint32_t result;

    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (g_is_mesh_started == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;

            if (osi != 0 && osi[83] != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();

                log(3, mesh_tag, "I (%d) %s: mesh is not started\n",
                    (int32_t)timestamp, mesh_tag);
            }
        }
        return UINT32_C(0x4004);
    }

    {
        /* Keep the external call even on paths that never use event. */
        void *(*volatile clear)(void *, int, size_t) = memset;
        clear(event, 0, sizeof event);
    }

    if (arg == 0) {
        self_log_null(1138);
        return UINT32_C(0x4008);
    }

    frame = (uint8_t *)(uintptr_t)self_load_le32(arg);
    if (frame == 0) {
        self_log_null(1139);
        return UINT32_C(0x4008);
    }

    flags = self_load_le32(frame + 18);
    mode = self_load_le32((const uint8_t *)arg + 40) & 3u;
    header = frame + 14;

    if (self_has_option(frame, flags)) {
        option = header + self_option_offset();
        if ((uint8_t)(option[0] - 7) > 1)
            return UINT32_C(0x4015);
    } else if ((flags & UINT32_C(0x02000000)) != 0) {
        if ((g_mesh_ext_vote_state[0] & 4u) == 0) {
            event[0] = 32;
            event[1] = 2;
            (void)esp_mesh_push_to_nwk_queue(event, 0);
        }
        return UINT32_C(0x4015);
    }

    ticks = ((mesh_ticks_fn)g_osi_funcs_p[40])(
        self_load_le32((const uint8_t *)arg + 36));
    result = esp_mesh_push_to_myself_queue(&item, ticks);

    if (mode == 1 && result == UINT32_C(0x400d)) {
        if (esp_mesh_send_block_start(3, 0, item, result) != 0) {
            void **osi = g_osi_funcs_p;

            if (osi != 0 && osi[83] != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();

                log(1, mesh_tag, "E (%d) %s: [%s,%d] block start fail\n",
                    (int32_t)timestamp, mesh_tag, mesh_source, 1170);
            }
            return UINT32_MAX;
        }
    } else if (result == 0) {
        return 0;
    }

    flags = self_load_le32(frame + 18);
    if ((flags & UINT32_C(0x0100c000)) == UINT32_C(0x01000000)) {
        uint32_t seq = self_load_le32(frame + 38);

        if (seq != 0 && seq != UINT32_C(0x0fffffff) && g_log_level > 2) {
            void **osi = g_osi_funcs_p;

            if (osi != 0 && osi[83] != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                const uint8_t *packet = item;
                const char *iface = packet[18] == 1
                    ? " AP, child:" : "STA, parent:";
                unsigned mac0 = packet[12];
                unsigned mac1 = packet[13];
                unsigned mac2 = packet[14];
                unsigned mac3 = packet[15];
                unsigned mac4 = packet[16];
                unsigned mac5 = packet[17];
                int len = (int)self_load_le16(packet + 4);
                int hlen = 4 * frame[15];
                int32_t xseqno = (int32_t)self_load_le32(frame + 38);
                int32_t ttl = mesh_topo_get_ttl(header, frame + 42);
                int opt = -1;
                uint32_t pending = 0;
                void *mailbox;

                flags = self_load_le32(frame + 18);
                if (self_has_option(frame, flags))
                    opt = option[0];

                mailbox = (void *)(uintptr_t)self_load_le32(mesh_myself_mbox);
                if (mailbox != 0)
                    pending = ((mesh_pending_fn)g_osi_funcs_p[30])(mailbox);

                log(3, mesh_tag,
                    "I (%d) %s: %d[self]push to self q fail, ifx:"
                    "%s%02x:%02x:%02x:%02x:%02x:%02x, "
                    "len:%d<hlen:%d, xseqno:%d, ttl:%d, opt:%d>, "
                    "pending:%d, err:0x%x\n",
                    (int32_t)timestamp, mesh_tag, 1177, iface,
                    mac0, mac1, mac2, mac3, mac4, mac5,
                    len, hlen, xseqno, ttl, opt, (int32_t)pending, result);
            }
        }
    }

    return result;
}
