/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t mesh_tcpip_mbox[12];
extern uint8_t mesh_myself_mbox[12];
extern void *s_mesh_stop_mutex;
extern uint32_t g_mesh_stop_event_group;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern uint32_t s_extra_toDS_qsize;
extern uint32_t s_extra_toSelf_qsize;
extern void **g_osi_funcs_p;

extern void mesh_mutex_lock(void *, const char *, uint32_t);
extern void mesh_mutex_unlock(void *, const char *, uint32_t);
extern void esp_mesh_txupQ_pending(void *, uint32_t, uint32_t,
                                   const char *, uint32_t);
extern void esp_mesh_free_context(void *, const char *, uint32_t);
extern void esp_mesh_discard_context(void *, uint32_t, const char *, uint32_t);
extern void mesh_recv_process_flag(void *, void *);
extern void mesh_recv_add_option(const void *, uint32_t, void *, uint32_t);

/* Keep these copies as calls to the external memcpy symbol. */
extern void *mesh_recv_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*tick_convert_fn)(uint32_t);
typedef uint32_t (*queue_recv_fn)(void *, void *, uint32_t);
typedef uint32_t (*set_event_bits_fn)(uint32_t, uint32_t);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

static const char recv_name[] = "mesh_recv";

static uint16_t read_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uint32_t read_word(const void *p)
{
    return *(const alias_u32 *)p;
}

static void write_word(void *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static void signal_receive_done(uint32_t bits, uint32_t lock_line,
                                uint32_t unlock_line)
{
    mesh_mutex_lock(s_mesh_stop_mutex, recv_name, lock_line);

    uint32_t group = g_mesh_stop_event_group;
    if (group != 0)
        ((set_event_bits_fn)g_osi_funcs_p[132 / 4])(group, bits);

    mesh_mutex_unlock(s_mesh_stop_mutex, recv_name, unlock_line);
}

uint32_t mesh_recv(uint32_t from_addr, uint32_t to_addr, uint32_t data_addr,
                   uint32_t timeout, void *flags, uint32_t options_addr,
                   uint32_t option_count)
{
    uint8_t *context = NULL;

    if (flags != NULL)
        write_word(flags, 0);

    uint8_t *mbox = to_addr ? mesh_tcpip_mbox : mesh_myself_mbox;
    void *queue = (void *)(uintptr_t)read_word(mbox);
    if (queue == NULL) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                log_write_fn log_write = (log_write_fn)osi[332 / 4];
                if (log_write != NULL) {
                    static const char tag[] = "mesh";
                    uint32_t timestamp = ((log_timestamp_fn)osi[340 / 4])();
                    log_write(3, tag, "I (%d) %s: %s %u null args\n",
                              (int32_t)timestamp, tag, "mesh.c", 1311u);
                }
            }
        }
        return 0x4008;
    }

    uint32_t event_bits = to_addr ? 32u : 16u;
    mbox[8] |= 2u;

    void **osi = g_osi_funcs_p;
    queue_recv_fn queue_recv = (queue_recv_fn)osi[116 / 4];
    uint32_t ticks = ((tick_convert_fn)osi[160 / 4])(timeout);
    uint32_t received = queue_recv(queue, &context, ticks);

    mbox[8] &= (uint8_t)~2u;
    if (received != 1) {
        signal_receive_done(event_bits, 1334, 1339);
        return 0x400a;
    }

    if (context == NULL) {
        signal_receive_done(event_bits, 1376, 1381);
        return 0x401a;
    }

    uint32_t context_flags = read_word(context + 40);
    if ((context_flags & 16u) != 0) {
        signal_receive_done(event_bits, 1376, 1381);
        return 0x4004;
    }

    uint8_t *packet = (uint8_t *)(uintptr_t)read_word(context);
    if (packet == NULL) {
        esp_mesh_free_context(context, recv_name, 1374);
        signal_receive_done(event_bits, 1376, 1381);
        return 0x4015;
    }

    if ((context_flags & 4u) != 0) {
        if (to_addr != 0)
            --s_extra_toDS_qsize;
        else
            --s_extra_toSelf_qsize;
    } else if ((read_le32(packet + 18) & 0x0100c000u) == 0x01000000u) {
        uint32_t pending = read_le32(packet + 38);
        if (pending != 0 && pending != 0x0fffffffu)
            esp_mesh_txupQ_pending(context, 0, pending, recv_name, 1411);
    }

    uint8_t *data = (uint8_t *)(uintptr_t)data_addr;
    uint32_t header_bytes = (uint32_t)packet[15] * 4u;
    uint16_t payload_bytes = (uint16_t)(read_le16(packet + 16) - header_bytes);
    uint32_t result = 0x4008;

    if (*(const alias_u16 *)(data + 4) >= payload_bytes) {
        mesh_recv_copy((void *)(uintptr_t)read_word(data),
                       packet + 14 + header_bytes, payload_bytes);
        write_word(data + 8, read_le16(packet + 20) & 63u);
        uint32_t tos = (read_le32(packet + 18) >> 14) & 3u;
        *(alias_u16 *)(data + 4) = payload_bytes;
        write_word(data + 12, tos);

        mesh_recv_copy((void *)(uintptr_t)from_addr, packet + 28, 6);
        if (to_addr != 0)
            mesh_recv_copy((void *)(uintptr_t)to_addr, packet + 22, 6);

        mesh_recv_process_flag(context, flags);

        uint32_t base_bytes = g_mesh_topology == 0 ? 28u : 33u;
        uint32_t packet_flags = read_le32(packet + 18);
        uint32_t has_option;

        if ((packet_flags & 0x01000000u) != 0 &&
            (uint32_t)packet[15] * 4u - base_bytes > 3u) {
            has_option = 1;
        } else {
            has_option = (packet_flags & 0x00800000u) != 0 &&
                         (uint32_t)packet[15] * 4u - base_bytes >= 3u;
        }

        mesh_recv_add_option(
            (const void *)((uintptr_t)packet + 14u + base_bytes),
            has_option, (void *)(uintptr_t)options_addr, option_count);

        if (option_count != 0) {
            const uint8_t *last =
                (const uint8_t *)(uintptr_t)(options_addr + 7u * (option_count - 1u));
            if (last[0] == 9 && read_le16(last + 1) != 0) {
                uint32_t value_addr = read_le32(last + 3);
                if (value_addr != 0) {
                    *(uint8_t *)(uintptr_t)value_addr =
                        (uint8_t)(read_word(context + 40) >> 15);
                }
            }
        }

        result = 0;
    }

    if ((read_word(context + 40) & 4u) != 0)
        esp_mesh_discard_context(context, 1, recv_name, 1447);
    else
        esp_mesh_free_context(context, recv_name, 1449);

    signal_receive_done(event_bits, 1451, 1456);
    return result;
}
