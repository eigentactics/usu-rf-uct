/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tcpip_mbox[12];
extern uint32_t g_log_level;
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint32_t s_extra_toDS_qsize;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_txupQ_pending(void *, uint32_t, uint32_t,
                                     const char *, uint32_t);
extern uint32_t esp_mesh_available_txupQ_num(const void *, uint32_t);
extern void print_txupQ_pending(uint32_t, const char *, uint32_t);

typedef uint32_t (*queue_send_fn)(void *, void *, uint32_t);
typedef uint32_t (*queue_count_fn)(void *);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);

enum {
    OSI_QUEUE_SEND = 108 / 4,
    OSI_QUEUE_COUNT = 120 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh.c";
static const char push_name[] = "esp_mesh_push_to_tcpip_queue";

static const char null_args_fmt[] = "I (%d) %s: %s %u null args\n";
static const char pandora_fmt[] = "E (%d) %s: [%s,%d] pandora\n\n";
static const char queue_full_fmt[] =
    "E (%d) %s: [%s,%d] q full[max/pending:%d/%d]from "
    "%02x:%02x:%02x:%02x:%02x:%02x[TA]%02x:%02x:%02x:%02x:%02x:%02x"
    "[decrease, availableQ:%d], len:%d, xseqno:%d\n";
static const char queue_error_fmt[] =
    "E (%d) %s: [%s,%d] q error[max/pending:%d/%d]from "
    "%02x:%02x:%02x:%02x:%02x:%02x[TA]%02x:%02x:%02x:%02x:%02x:%02x"
    "[decrease, availableQ:%d], len:%d, xseqno:%d\n";

static uint32_t read_le32(const void *address)
{
    const uint8_t *p = address;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint32_t read_le16(const void *address)
{
    const uint8_t *p = address;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static void *read_pointer(const void *address)
{
    return (void *)(uintptr_t)read_le32(address);
}

static uint32_t tcpip_queue_count(void)
{
    queue_count_fn count = (queue_count_fn)g_osi_funcs_p[OSI_QUEUE_COUNT];
    return count(read_pointer(mesh_tcpip_mbox));
}

static void log_null_args(unsigned line)
{
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0 && osi[OSI_LOG_WRITE] != 0) {
            log_write_fn log_write = (log_write_fn)osi[OSI_LOG_WRITE];
            uint32_t now = ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
            log_write(3, mesh_tag, null_args_fmt, (int32_t)now,
                      mesh_tag, mesh_file, line);
        }
    }
}

static void log_queue_failure(void *entry, const uint8_t *header,
                              const char *format, int line)
{
    void **osi = g_osi_funcs_p;
    if (osi == 0 || osi[OSI_LOG_WRITE] == 0)
        return;

    log_write_fn log_write = (log_write_fn)osi[OSI_LOG_WRITE];
    uint32_t now = ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
    uint32_t max = g_mesh_xon_cfg_qsize;
    uint32_t pending = tcpip_queue_count();
    const uint8_t *packet = read_pointer(entry);
    const uint8_t *ta = packet + 12;
    unsigned from_bytes[6];
    unsigned ta_bytes[6];

    for (unsigned i = 0; i < 6; ++i) {
        from_bytes[i] = header[28 + i];
        ta_bytes[i] = ta[i];
    }

    uint32_t available = esp_mesh_available_txupQ_num(ta, 0);
    uint32_t seq = read_le32(header + 38);
    packet = read_pointer(entry);
    uint32_t len = read_le16(packet + 4);

    log_write(1, mesh_tag, format, (int32_t)now, mesh_tag, mesh_file,
              line, (int32_t)max, (int32_t)pending,
              from_bytes[0], from_bytes[1], from_bytes[2],
              from_bytes[3], from_bytes[4], from_bytes[5],
              ta_bytes[0], ta_bytes[1], ta_bytes[2],
              ta_bytes[3], ta_bytes[4], ta_bytes[5],
              (int32_t)available, (int32_t)len, (int32_t)seq);
}

uint32_t esp_mesh_push_to_tcpip_queue(void *entry, void *wait,
                                     uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (entry == 0) {
        log_null_args(1986);
        return 0x4008;
    }
    if (read_pointer(mesh_tcpip_mbox) == 0) {
        log_null_args(1987);
        return 0x4008;
    }

    uint8_t *packet = read_pointer(entry);
    const uint8_t *header = read_pointer(packet);
    if (header == 0) {
        log_null_args(1989);
        return 0x4008;
    }

    if (read_le32(packet + 40) & 4u) {
        ++s_extra_toDS_qsize;
    } else if (esp_mesh_txupQ_pending(packet, 1, read_le32(header + 38),
                                      push_name, 2007) != 0) {
        return 0x4014;
    }

    uint32_t pending = tcpip_queue_count();
    uint32_t limit = g_mesh_xon_cfg_qsize + s_extra_toDS_qsize;
    uint32_t result;

    if (pending < limit) {
        queue_send_fn send = (queue_send_fn)g_osi_funcs_p[OSI_QUEUE_SEND];
        if (send(read_pointer(mesh_tcpip_mbox), entry,
                 (uint32_t)(uintptr_t)wait) == 1)
            return 0;

        result = 0x400c;
        log_queue_failure(entry, header, queue_error_fmt, 2031);
    } else {
        log_queue_failure(entry, header, queue_full_fmt, 2014);
        print_txupQ_pending(0, push_name, 2024);

        void **osi = g_osi_funcs_p;
        if (osi != 0 && osi[OSI_LOG_WRITE] != 0) {
            log_write_fn log_write = (log_write_fn)osi[OSI_LOG_WRITE];
            uint32_t now = ((log_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
            log_write(1, mesh_tag, pandora_fmt, (int32_t)now,
                      mesh_tag, mesh_file, 2025);
        }
        result = 0x400d;
    }

    packet = read_pointer(entry);
    if ((read_le32(packet + 40) & 4u) == 0)
        esp_mesh_txupQ_pending(packet, 0, read_le32(header + 38),
                               push_name, 2044);

    return result;
}
