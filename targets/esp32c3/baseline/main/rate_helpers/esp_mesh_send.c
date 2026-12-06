/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t g_is_mesh_started;
extern uint8_t g_is_root_fixed;
extern uint8_t g_is_wifi_connected;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t MESH_BCAST_ADDR[6];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t mesh_xmit_state_mbox[12];
extern uint32_t g_mesh_stop_event_group;
extern void *s_mesh_send_mutex;
extern void **g_osi_funcs_p;

extern uint8_t *esp_mesh_create_context(uint32_t, const char *, unsigned);
extern void esp_mesh_free_context(void *, const char *, unsigned);
extern int32_t mesh_parse_option(const void *, uint32_t, uint32_t *);
extern void mesh_add_option(const void *, uint32_t, void *);
extern void mesh_send_process_flag(void *, uint32_t);
extern void mesh_send_process_topo(void *);
extern void mesh_mutex_lock(void *, const char *, unsigned);
extern void mesh_mutex_unlock(void *, const char *, unsigned);
extern int32_t esp_mesh_match_self(const void *);
extern uint32_t esp_mesh_delivery_toSelf(void *);
extern uint32_t esp_mesh_forward_packet(void *);
extern void esp_mesh_send_sem_wait(void);
extern const char *tx_state_id2str(int32_t);

/* Keep these as external calls even when the copy or comparison size is fixed. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");
extern int mesh_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef struct __attribute__((packed, may_alias)) {
    uint16_t value;
} mesh_u16;

typedef struct __attribute__((packed, may_alias)) {
    uint32_t value;
} mesh_u32;

static inline uint16_t load16(const void *p)
{
    return ((const mesh_u16 *)p)->value;
}

static inline uint32_t load32(const void *p)
{
    return ((const mesh_u32 *)p)->value;
}

static inline void store16(void *p, uint16_t value)
{
    ((mesh_u16 *)p)->value = value;
}

static inline void store32(void *p, uint32_t value)
{
    ((mesh_u32 *)p)->value = value;
}

static inline uint8_t root_byte(void)
{
    return *(const volatile uint8_t *)&g_mesh_is_root;
}

static inline uint32_t base_header_size(void)
{
    return g_mesh_topology == 0 ? 28u : 33u;
}

static inline uint32_t header_words(uint32_t size)
{
    return (size >> 2) + ((size & 3u) != 0);
}

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef int32_t (*mesh_log_clock_fn)(void);
typedef uint64_t (*mesh_time_fn)(void);
typedef int32_t (*mesh_queue_recv_fn)(uintptr_t, int32_t *, uint32_t);
typedef uint32_t (*mesh_event_set_fn)(uint32_t, uint32_t);

static const char mesh_tag[] = "mesh";
static const char send_name[] = "esp_mesh_send";

static void log_message(const char *format)
{
    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
            if (log != NULL) {
                int32_t tick = ((mesh_log_clock_fn)osi[340 / 4])();
                log(3, mesh_tag, format, tick, mesh_tag);
            }
        }
    }
}

static uint32_t send_state_result(int32_t *state)
{
    int32_t code = *state;

    if (code == 1)
        return 0;
    if (code == 6)
        return 0x400a;
    if (code == 7)
        return 0x400b;

    if (code <= 8) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                if (log != NULL) {
                    int32_t tick = ((mesh_log_clock_fn)osi[340 / 4])();
                    int32_t logged_state = *state;
                    const char *text = tx_state_id2str(logged_state);
                    log(3, mesh_tag,
                        "I (%d) %s: [tx-wifi]tx_state:%d, %s\n",
                        tick, mesh_tag, logged_state, text);
                }
            }
        }
        return 0x4017;
    }

    switch (code) {
    case 81:
        log_message("I (%d) %s: [tx-wifi]tx not allowed\n");
        return UINT32_MAX;
    case 82:
        log_message("I (%d) %s: [tx-wifi]tx post fail\n");
        return UINT32_MAX;
    case 83:
        log_message("I (%d) %s: [tx-wifi]tx q full\n");
        return UINT32_MAX;
    case 84:
        return 0x4007;
    case 85:
        log_message("I (%d) %s: [tx-wifi]invalid interface\n");
        return UINT32_MAX;
    case 80:
    case 86:
    case 90:
    case 91:
    case 92:
    case 93:
    case 94:
    case 95:
    case 96:
        return 0x400b;
    default:
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                if (log != NULL) {
                    int32_t tick = ((mesh_log_clock_fn)osi[340 / 4])();
                    log(3, mesh_tag, "I (%d) %s: [tx-wifi]tx_state:0x%x\n",
                        tick, mesh_tag, (uint32_t)*state);
                }
            }
        }
        return (uint32_t)*state;
    }
}

/* The object consumes five argument registers, despite the no-argument
 * prototype in the symbol listing. The pointer arguments use RV32 layouts. */
uint32_t esp_mesh_send(const uint8_t *dest, const uint8_t *data,
                       uint32_t flags, const uint8_t *options,
                       uint32_t option_count)
{
    if (g_is_mesh_started == 0) {
        log_message("I (%d) %s: mesh is not started\n");
        return 0x4004;
    }

    struct {
        uint32_t option_bytes;
        int32_t tx_state;
    } scratch = { 0, 9 };

    if (options != NULL) {
        if (option_count != 1)
            return 0x4008;
        uint8_t type = options[0];
        if (type <= 6)
            return 0x4011;
        if (type == 7 && (data == NULL ||
                          (dest != NULL && (dest[0] & 1u) == 0)))
            return 0x4008;
    }

    if (dest == NULL) {
        dest = MESH_ZERO_ADDR;
        flags |= 10u;
    }

    if (mesh_compare(dest, MESH_BCAST_ADDR, 6) == 0 ||
        ((dest[0] & 1u) != 0 && (flags & 8u) == 0))
        flags |= 18u;

    if ((flags & 8u) != 0) {
        int needs_wifi = root_byte() != 0 ? g_is_root_fixed == 0
                                         : root_byte() == 0;
        if (needs_wifi && g_is_wifi_connected == 0)
            return 0x400b;
    }

    if ((flags & 14u) == 0)
        return 0x4008;

    uint32_t payload_size = 0;
    if (data != NULL) {
        if (load32(data) == 0)
            return 0x4008;
        uint32_t topology = g_mesh_topology;
        payload_size = load16(data + 4);
        if (payload_size > (topology == 0 ? 1472u : 1467u))
            return 0x4008;
        if (load32(data + 12) == 1)
            return 0x4005;
    }

    if (options != NULL && option_count != 0 &&
        mesh_parse_option(options, option_count, &scratch.option_bytes) != 0)
        return 0x4011;

    uint32_t option_bytes = scratch.option_bytes;
    if (option_bytes + payload_size == 0)
        return 0x4008;

    uint32_t padded_header = header_words(base_header_size() + option_bytes) << 2;
    if (padded_header > 1020u)
        return 0x4008;

    uint32_t mesh_size = payload_size + padded_header;
    if (mesh_size > 1500u)
        return 0x4009;

    uint8_t *context = esp_mesh_create_context(mesh_size + 14u, send_name, 982);
    if (context == NULL)
        return 0x4007;

    uint8_t *frame = (uint8_t *)(uintptr_t)load32(context);
    uint8_t *header = frame + 14;

    frame[14] = (uint8_t)((frame[14] & 0xf0u) | 1u);
    uint32_t context_flags = load32(context + 40) | 1u;
    ((volatile mesh_u32 *)(context + 40))->value = context_flags;
    context_flags = (context_flags & ~8u) | ((root_byte() & 1u) << 3);
    store32(context + 40, context_flags);
    context[18] = 3;
    mesh_send_process_flag(context, flags);

    frame[15] = (uint8_t)header_words(base_header_size() + option_bytes);
    store16(frame + 16, (uint16_t)mesh_size);
    mesh_send_process_topo(header);

    uint32_t tos = 2;
    if (data != NULL) {
        uint32_t protocol = load32(data + 8);
        uint16_t old = load16(frame + 20);
        tos = load32(data + 12);
        store16(frame + 20,
                (uint16_t)((old & 0xfec0u) | (protocol & 63u) | 0x100u));
    } else if (options != NULL && options[0] == 8) {
        tos = 0;
        store32(frame + 18, load32(frame + 18) | 0x01000000u);
    }

    uint8_t *wire_dest = frame + 22;
    mesh_copy(wire_dest, dest, 6);

    if ((load32(frame + 18) & 0x08000000u) != 0 ||
        mesh_compare(wire_dest, MESH_BCAST_ADDR, 6) == 0) {
        tos = 2;
    } else if ((wire_dest[0] & 1u) != 0 && (frame[14] & 32u) == 0) {
        store16(wire_dest, 1);
        wire_dest[2] = 94;
        tos = 2;
    }

    store32(frame + 18,
            (load32(frame + 18) & 0xffff3fffu) | ((tos & 3u) << 14));

    uint32_t no_sem_wait = load32(context + 40) & 2u;
    mesh_copy(frame + 28, g_mesh_self_sta_addr, 6);

    if (options != NULL && option_count != 0)
        mesh_add_option(options, option_count, header + base_header_size());

    if (data != NULL) {
        uint32_t offset = (uint32_t)frame[15] << 2;
        uint16_t size = load16(data + 4);
        const void *payload = (const void *)(uintptr_t)load32(data);
        mesh_copy(header + offset, payload, size);
    }

    store16(context + 4, (uint16_t)(mesh_size + 14u));
    mesh_copy(context + 12, g_mesh_self_sta_addr, 6);

    uint64_t timestamp = ((mesh_time_fn)g_osi_funcs_p[264 / 4])();
    store32(context + 24, (uint32_t)timestamp);
    store32(context + 28, (uint32_t)(timestamp >> 32));

    mesh_mutex_lock(s_mesh_send_mutex, send_name, 1078);

    uint32_t result;
    if (esp_mesh_match_self(wire_dest) != 0 ||
        (mesh_compare(wire_dest, MESH_ZERO_ADDR, 6) == 0 && root_byte() != 0)) {
        result = esp_mesh_delivery_toSelf(context);
        tos = 2;
    } else {
        if (root_byte() != 0 && (frame[14] & 32u) != 0)
            tos = 2;
        result = esp_mesh_forward_packet(context);
    }

    mesh_mutex_unlock(s_mesh_send_mutex, send_name, 1090);

    if (no_sem_wait == 0 && (result == 0x400d || result == 0x4012)) {
        esp_mesh_send_sem_wait();
    } else if (result != 0) {
        esp_mesh_free_context(context, send_name, 1111);
        return result;
    }

    if (tos != 0)
        return 0;

    uintptr_t queue = (uintptr_t)load32(mesh_xmit_state_mbox);
    if (queue == 0)
        return 0;

    mesh_xmit_state_mbox[8] |= 2u;
    int32_t received = ((mesh_queue_recv_fn)g_osi_funcs_p[116 / 4])(
        queue, &scratch.tx_state, UINT32_MAX);

    uint32_t event_group = g_mesh_stop_event_group;
    if (event_group != 0)
        ((mesh_event_set_fn)g_osi_funcs_p[132 / 4])(event_group, 8);

    mesh_xmit_state_mbox[8] &= (uint8_t)~2u;
    if (received != 1)
        return 0x4018;

    return send_state_result(&scratch.tx_state);
}
