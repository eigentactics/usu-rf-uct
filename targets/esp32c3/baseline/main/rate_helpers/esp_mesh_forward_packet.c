/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t MESH_BCAST_ADDR[6];
extern void **g_osi_funcs_p;

extern void mesh_process_mgmt_root_waive(void *, void *);
extern uint32_t mesh_process_mgmt_announce(void *, void *, void *, void *);
extern uint32_t esp_mesh_process_bcast(void *);
extern uint32_t esp_mesh_process_mcast(void *);
extern uint32_t esp_mesh_match_self(const void *);
extern uint32_t esp_mesh_process_options(void *);
extern uint32_t esp_mesh_delivery_toSelf(void *);
extern uint32_t esp_mesh_process_ucast(void *);
extern void esp_mesh_force_txupQ_pending(void *, uint32_t, const char *,
                                           uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_osi_query_fn)(void);

enum {
    OSI_GET_FREE_HEAP = 184 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

static const char mesh_tag[] = "mesh";
static const char mesh_source_file[] = "mesh_main.c";
static const char forward_function[] = "esp_mesh_forward_packet";

static uint32_t mesh_read_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t mesh_read_le32(const unsigned char *p)
{
    return mesh_read_le16(p) | (mesh_read_le16(p + 2) << 16);
}

static uint32_t mesh_header_base(void)
{
    return g_mesh_topology == 0 ? 28u : 33u;
}

static int mesh_has_options(uint32_t flags, uint32_t option_length)
{
    return ((flags & UINT32_C(0x01000000)) && option_length > 3u) ||
           ((flags & UINT32_C(0x00800000)) && option_length > 2u);
}

static void mesh_log_forward_rejection(unsigned line)
{
    if (g_log_level <= 2u)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    mesh_log_fn log_write = (mesh_log_fn)osi[OSI_LOG_WRITE];
    if (log_write == NULL)
        return;

    uint32_t timestamp = ((mesh_osi_query_fn)osi[OSI_LOG_TIMESTAMP])();
    if (line == 0u) {
        log_write(3, mesh_tag, "I (%d) %s: mesh is not started\n",
                  (int)timestamp, mesh_tag);
    } else {
        log_write(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                  (int)timestamp, mesh_tag, mesh_source_file, line);
    }
}

static void mesh_log_forward_no_route(unsigned char *desc,
                                      unsigned char *frame)
{
    if (g_log_level <= 2u)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    mesh_log_fn log_write = (mesh_log_fn)osi[OSI_LOG_WRITE];
    if (log_write == NULL)
        return;

    uint32_t timestamp = ((mesh_osi_query_fn)osi[OSI_LOG_TIMESTAMP])();
    uint32_t seqno = mesh_read_le32(frame + 38);
    const char *transmitter =
        esp_mesh_match_self(desc + 12) ? "xmitter" : "forward";

    mesh_osi_query_fn get_free_heap =
        (mesh_osi_query_fn)g_osi_funcs_p[OSI_GET_FREE_HEAP];
    unsigned ta[6];
    unsigned dst[6];
    for (size_t i = 0; i < 6; ++i) {
        ta[i] = desc[12 + i];
        dst[i] = frame[22 + i];
    }
    uint32_t length = mesh_read_le16(desc + 4);
    uint32_t window = (mesh_read_le32(frame + 18) >> 9) & 31u;
    uint32_t heap = get_free_heap();

    log_write(3, mesh_tag,
              "I (%d) %s: %d[ucast]%s, force to increase/decrease(up) "
              "xseqno:%d, %s[TA]%02x:%02x:%02x:%02x:%02x:%02x"
              "[DST]%02x:%02x:%02x:%02x:%02x:%02x, wnd:%d, len:%d, heap:%d\n",
              (int)timestamp, mesh_tag, 248, "no route found", (int)seqno,
              transmitter, ta[0], ta[1], ta[2], ta[3], ta[4], ta[5],
              dst[0], dst[1], dst[2], dst[3], dst[4], dst[5],
              (int)window, (int)length, (int)heap);
}

uint32_t esp_mesh_forward_packet(void *packet, void *arg1,
                                 uint32_t arg2, uint32_t arg3)
{
    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (!g_is_mesh_started) {
        mesh_log_forward_rejection(0);
        return UINT32_C(0x4004);
    }

    unsigned char *desc = packet;
    if (desc == NULL) {
        mesh_log_forward_rejection(127);
        return UINT32_C(0x4008);
    }

    unsigned char *frame = (unsigned char *)(uintptr_t)mesh_read_le32(desc);
    if (frame == NULL) {
        mesh_log_forward_rejection(128);
        return UINT32_C(0x4008);
    }

    uint32_t base = mesh_header_base();
    uint32_t flags = mesh_read_le32(frame + 18);
    if ((flags & UINT32_C(0x01800000)) &&
        mesh_has_options(flags, (uint32_t)frame[15] * 4u - base)) {
        unsigned char *option = frame + 14 + base;
        unsigned type = option[0];
        uint32_t rx_flags = mesh_read_le32(desc + 40);

        if (type == 2u && mesh_read_le16(option + 1) == 24u &&
            (rx_flags & 384u) == 0) {
            mesh_process_mgmt_root_waive(option, option + 3);
        } else if ((rx_flags & 1u) == 0 && (type == 3u || type == 4u)) {
            if (mesh_process_mgmt_announce(option, option + 3,
                                           frame + 28, desc + 12) != 0)
                return UINT32_C(0x4015);
        }
    }

    flags = mesh_read_le32(frame + 18);
    unsigned char *dst = frame + 22;
    if ((flags & UINT32_C(0x08000000)) ||
        memcmp(dst, MESH_BCAST_ADDR, 6) == 0)
        return esp_mesh_process_bcast(packet);

    if ((dst[0] & 1u) && (frame[14] & 32u) == 0)
        return esp_mesh_process_mcast(packet);

    if (esp_mesh_match_self(dst) ||
        (memcmp(dst, MESH_ZERO_ADDR, 6) == 0 &&
         *(const unsigned char *)&g_mesh_is_root != 0)) {
        flags = mesh_read_le32(frame + 18);
        if ((flags & UINT32_C(0x01800000)) &&
            mesh_has_options(flags, (uint32_t)frame[15] * 4u -
                                    mesh_header_base()))
            return esp_mesh_process_options(packet);
        return esp_mesh_delivery_toSelf(packet);
    }

    uint32_t result = esp_mesh_process_ucast(packet);
    if (result == UINT32_C(0x400f) &&
        (mesh_read_le32(frame + 18) & UINT32_C(0x0100c000)) ==
            UINT32_C(0x01000000)) {
        uint32_t seqno = mesh_read_le32(frame + 38);
        if (seqno != 0 && seqno != UINT32_C(0x0fffffff)) {
            mesh_log_forward_no_route(desc, frame);
            esp_mesh_force_txupQ_pending(packet, mesh_read_le32(frame + 38),
                                         forward_function, 256);
        }
    }

    return result;
}
