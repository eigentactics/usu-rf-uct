/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_get_optlen(const void *, const char *, unsigned);
extern uint8_t *esp_mesh_create_context(uint32_t, const char *, unsigned);
extern void esp_mesh_free_context(void *, const char *, unsigned);
extern uint32_t esp_mesh_delivery_toSelf(void *);
extern uint32_t esp_mesh_push_to_tx_queue(uint8_t **, uint32_t);
extern void mesh_remove_myself_from_forwarding(uint32_t, const void *, void *);

/* Use the external memcpy symbol even for the fixed-size copies. */
extern void *mesh_copy_bytes(void *, const void *, size_t) __asm__("memcpy");

static const char caller_name[] = "mesh_process_mcast_cover_node";
static const char log_tag[] = "mesh";

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void store_le16(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static uint8_t *packet_of(const uint8_t *context)
{
    return (uint8_t *)(uintptr_t)load_le32(context);
}

static void log_rejection(unsigned line)
{
    typedef void (*logger_fn)(unsigned, const char *, const char *, ...);
    typedef uint32_t (*timestamp_fn)(void);

    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return;

    logger_fn log = (logger_fn)osi[83];
    uint32_t timestamp = ((timestamp_fn)osi[85])();

    if (line == 0) {
        log(3, log_tag, "I (%d) %s: mesh is not started\n",
            timestamp, log_tag);
    } else {
        log(3, log_tag, "I (%d) %s: %s %u null args\n",
            timestamp, log_tag, "mesh_main.c", line);
    }
}

static uint32_t enqueue(uint8_t **context)
{
    typedef uint32_t (*queue_arg_fn)(uint32_t);

    queue_arg_fn get_queue_arg = (queue_arg_fn)g_osi_funcs_p[40];
    uint32_t queue_arg = get_queue_arg(load_le32(*context + 36));
    return esp_mesh_push_to_tx_queue(context, queue_arg);
}

static uint8_t *make_forward_copy(uint8_t *context, uint8_t *packet,
                                  uint32_t option_base)
{
    uint32_t option_len = esp_mesh_get_optlen(packet + 14, caller_name, 489);
    uint32_t header_len = option_len + option_base - 3u;
    uint32_t words = (header_len >> 2) + ((header_len & 3u) != 0);
    uint32_t padded_len = words << 2;
    uint32_t alloc_len = load_le16(context + 4) -
                         4u * packet[15] + padded_len;

    uint8_t *copy = esp_mesh_create_context(alloc_len, caller_name, 492);
    if (copy == NULL)
        return NULL;

    mesh_copy_bytes(copy + 4, context + 4, 44);
    store_le16(copy + 4,
               load_le16(copy + 4) - 4u * packet[15] + padded_len);

    size_t prefix_len = g_mesh_topology ? 50u : 45u;
    mesh_copy_bytes(packet_of(copy), packet_of(context), prefix_len);

    uint8_t *new_packet = packet_of(copy);
    new_packet[15] = (uint8_t)words;
    uint32_t new_len = load_le16(new_packet + 16) -
                       4u * packet[15] + padded_len;
    uint32_t new_option_base = g_mesh_topology ? 33u : 28u;
    store_le16(new_packet + 16, new_len);

    uint8_t *option = new_packet + 14 + new_option_base;
    mesh_remove_myself_from_forwarding(load_le16(option + 1),
                                      packet + 14 + option_base + 3,
                                      option + 3);
    store_le16(option + 1, load_le16(option + 1) - 6u);

    uint32_t new_header_bytes = 4u * new_packet[15];
    uint32_t old_header_bytes = 4u * packet[15];
    uint32_t tail_len = load_le16(new_packet + 16) - new_header_bytes;
    mesh_copy_bytes(packet_of(copy) + 14 + new_header_bytes,
                    packet_of(context) + 14 + old_header_bytes, tail_len);

    return copy;
}

uint32_t mesh_process_mcast_cover_node(void *arg0, void *arg1,
                                       uint32_t arg2, uint32_t arg3)
{
    uint8_t *context = arg0;
    uint32_t flags = (uint32_t)(uintptr_t)arg1;
    (void)arg2;
    (void)arg3;

    if (!g_is_mesh_started) {
        log_rejection(0);
        return 0x4004u;
    }
    if (context == NULL) {
        log_rejection(449);
        return 0x4008u;
    }

    uint8_t *original_packet = packet_of(context);
    if (original_packet == NULL) {
        log_rejection(450);
        return 0x4008u;
    }

    int alternate = context[18] != 0 &&
                    (uint8_t)g_mesh_is_root == 0 &&
                    (flags & 8u) != 0;
    uint32_t option_base = g_mesh_topology ? 33u : 28u;
    int deliver = (flags & 2u) != 0;
    int forward = (flags & 4u) != 0;

    if (!alternate && !forward) {
        if (deliver)
            return esp_mesh_delivery_toSelf(context);
        return 0x400fu;
    }

    uint8_t *forward_packet = original_packet;
    if (deliver) {
        uint8_t *copy = make_forward_copy(context, original_packet,
                                          option_base);
        if (esp_mesh_delivery_toSelf(context) != 0)
            esp_mesh_free_context(context, caller_name, 529);

        context = copy;
        if (context == NULL)
            return 0;
        forward_packet = packet_of(context);
    }

    if (alternate && forward) {
        uint8_t *extra = esp_mesh_create_context(load_le16(context + 4),
                                                 caller_name,
                                                 deliver ? 542u : 591u);
        if (extra != NULL) {
            mesh_copy_bytes(extra + 4, context + 4, 44);
            mesh_copy_bytes(packet_of(extra), packet_of(context),
                            load_le16(context + 4));
            extra[18] = 0;
            mesh_copy_bytes(extra + 6, original_packet + 22, 6);
            if (enqueue(&extra) != 0)
                esp_mesh_free_context(extra, caller_name,
                                      deliver ? 557u : 605u);
        }
    }

    if (forward)
        context[18] = 1;
    else if (alternate)
        context[18] = 0;

    mesh_copy_bytes(context + 6, forward_packet + 22, 6);

    uint32_t result = enqueue(&context);
    if (result != 0 && deliver) {
        esp_mesh_free_context(context, caller_name, 634);
        return 0;
    }
    return result;
}
