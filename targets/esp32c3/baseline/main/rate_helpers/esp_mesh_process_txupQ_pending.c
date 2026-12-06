/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_txupQ_pending(void *, uint32_t, uint32_t,
                                      const char *, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";
static const char mesh_source[] = "mesh_schedule.c";
static const char pending_function[] = "esp_mesh_process_txupQ_pending";

static const char not_started_format[] =
    "I (%d) %s: mesh is not started\n";
static const char null_args_format[] =
    "I (%d) %s: %s %u null args\n";
static const char unexpected_type_format[] =
    "W (%d) %s: [%s,%d] tid:%d from "
    "%02x:%02x:%02x:%02x:%02x:%02x%s%s%s, to "
    "%02x:%02x:%02x:%02x:%02x:%02x\n";
static const char pandora_format[] =
    "E (%d) %s: [%s,%d] pandora\n\n";

static const char no_suffix[] = "";
static const char to_ds_suffix[] = ", toDS";
static const char forward_suffix[] = ", forward";
static const char healing_suffix[] = ", healing";

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void log_unavailable(unsigned line)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == 0 || osi[83] == 0)
        return;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    uint32_t now = ((mesh_timestamp_fn)osi[85])();
    if (line == 0)
        log(3, mesh_tag, not_started_format, now, mesh_tag);
    else
        log(3, mesh_tag, null_args_format, now, mesh_tag, mesh_source, line);
}

static void log_unexpected_type(uint32_t type, const uint8_t *entry,
                                const uint8_t *packet)
{
    void **osi = g_osi_funcs_p;
    if (osi != 0 && osi[83] != 0) {
        mesh_log_fn log = (mesh_log_fn)osi[83];
        uint32_t now = ((mesh_timestamp_fn)osi[85])();
        const char *to_ds = (packet[14] & 0x20) ? to_ds_suffix : no_suffix;
        uint32_t flags = load_le32(entry + 40);
        const char *forward = (flags & 1) ? no_suffix : forward_suffix;
        const char *healing = (flags & 4) ? healing_suffix : no_suffix;

        log(2, mesh_tag, unexpected_type_format, now, mesh_tag,
            mesh_source, 195, type,
            (unsigned)entry[12], (unsigned)entry[13], (unsigned)entry[14],
            (unsigned)entry[15], (unsigned)entry[16], (unsigned)entry[17],
            to_ds, forward, healing,
            (unsigned)packet[22], (unsigned)packet[23], (unsigned)packet[24],
            (unsigned)packet[25], (unsigned)packet[26], (unsigned)packet[27]);
    }

    osi = g_osi_funcs_p;
    if (osi != 0 && osi[83] != 0) {
        mesh_log_fn log = (mesh_log_fn)osi[83];
        uint32_t now = ((mesh_timestamp_fn)osi[85])();
        log(1, mesh_tag, pandora_format, now, mesh_tag, mesh_source, 199);
    }
}

uint32_t esp_mesh_process_txupQ_pending(void *type_arg, void *entry_arg,
                                       uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (!g_is_mesh_started) {
        log_unavailable(0);
        return 0x4004;
    }

    const uint8_t *entry = entry_arg;
    if (entry == 0) {
        log_unavailable(186);
        return 0x4008;
    }

    const uint8_t *packet = (const uint8_t *)(uintptr_t)load_le32(entry);
    if (packet == 0) {
        log_unavailable(187);
        return 0x4008;
    }

    uint32_t header = load_le32(packet + 18);
    uint32_t type = (uint32_t)(uintptr_t)type_arg;
    if (!(header & 0x01000000u) || type == 8)
        return 0;

    if (type > 13) {
        log_unexpected_type(type, entry, packet);
        return UINT32_MAX;
    }

    uint32_t mode = 1;
    uint32_t value;
    uint32_t line;

    switch (type) {
    case 3:
        if ((load_le32(entry + 40) & 4) ||
            (header & 0x0100c000u) != 0x01000000u)
            return 0;
        value = load_le32(packet + 38);
        if (value == 0 || value == 0x0fffffffu)
            return 0;
        line = 224;
        break;
    case 4:
        if (load_le32(entry + 40) & 4)
            return 0;
        value = load_le32(packet + 38);
        line = 233;
        break;
    case 0:
        value = load_le32(packet + 38);
        line = 250;
        break;
    case 2:
        value = load_le32(packet + 38);
        mode = 3;
        line = 255;
        break;
    default:
        return 0;
    }

    return esp_mesh_txupQ_pending(entry_arg, mode, value, pending_function, line)
           ? 0x4014u : 0u;
}
