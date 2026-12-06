/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t is_rx_running;
extern uint8_t mesh_rx_mbox[12];
extern void *mesh_rx_task;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;

extern void mesh_rx_task_deinit(void);
extern void esp_mesh_discard_context(void *, unsigned, const char *, unsigned);
extern void esp_mesh_recv_xon(void *);
extern void esp_mesh_free_context(void *, const char *, unsigned);
extern uint32_t esp_mesh_forward_packet(void *);

typedef uint32_t (*queue_receive_fn)(void *, void **, uint32_t);
typedef uint32_t (*task_delete_fn)(void *);
typedef uint32_t (*timestamp_fn)(void);
typedef void (*log_fn)(unsigned, const char *, const char *, ...);

static const char rx_function[] = "mesh_rx_task_main";
static const char log_file_tag[] = "mesh_wifi.c\0mesh";
static const char stop_state[] = "stop\0\0\0\0";
static const char null_context_format[] = "E (%d) %s: [%s,%d] pandora\n\n";
static const char null_buffer_format[] =
    "E (%d) %s: [%s,%d] ctx:%p<%s>, ctx->buf NULL\n";
static const char invalid_length_format[] =
    "E (%d) %s: [%s,%d] invalid ctx->len:%d\n";

#define LOG_FILE (log_file_tag)
#define LOG_TAG  (log_file_tag + 12)

static void *load_pointer(const void *p)
{
    void *value;
    __builtin_memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t load_u16(const void *p)
{
    uint16_t value;
    __builtin_memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const void *p)
{
    uint32_t value;
    __builtin_memcpy(&value, p, sizeof value);
    return value;
}

static void store_u32(void *p, uint32_t value)
{
    __builtin_memcpy(p, &value, sizeof value);
}

static void log_null_context(unsigned line)
{
    void **osi = g_osi_funcs_p;
    if (osi != 0) {
        log_fn log = (log_fn)osi[332 / 4];
        if (log != 0) {
            uint32_t timestamp = ((timestamp_fn)osi[340 / 4])();
            log(1, LOG_TAG, null_context_format, timestamp,
                LOG_TAG, LOG_FILE, line);
        }
    }
}

uint32_t mesh_rx_task_main(void)
{
    volatile uint8_t *running = &is_rx_running;
    void *context = 0;

    *running = 1;
    while (*running != 0) {
        void *queue = load_pointer(mesh_rx_mbox);
        void **osi;
        log_fn log;
        uint8_t *buffer;
        uint32_t flags;
        unsigned free_line;

        context = 0;
        if (queue == 0)
            break;

        osi = g_osi_funcs_p;
        if (((queue_receive_fn)osi[116 / 4])(queue, &context, UINT32_MAX) != 1)
            continue;

        if (context == 0) {
            if (*running != 0)
                log_null_context(137);
            break;
        }

        if (load_pointer(context) == 0) {
            osi = g_osi_funcs_p;
            if (osi != 0 && (log = (log_fn)osi[332 / 4]) != 0) {
                uint32_t timestamp = ((timestamp_fn)osi[340 / 4])();
                void *logged_context = context;
                const char *state =
                    (load_u32((uint8_t *)logged_context + 40) & 16u)
                    ? stop_state : stop_state + 8;

                log(1, LOG_TAG, null_buffer_format, timestamp,
                    LOG_TAG, LOG_FILE, 140, logged_context, state);
                if (context == 0)
                    log_null_context(140);
                if (load_pointer(context) != 0)
                    goto discard;
            }
            log_null_context(140);
            goto discard;
        }

        if (load_u16((uint8_t *)context + 4) <
            (g_mesh_topology == 0 ? 42u : 47u)) {
            osi = g_osi_funcs_p;
            if (osi != 0 && (log = (log_fn)osi[332 / 4]) != 0) {
                uint32_t timestamp = ((timestamp_fn)osi[340 / 4])();
                int length = load_u16((uint8_t *)context + 4);

                log(1, LOG_TAG, invalid_length_format, timestamp,
                    LOG_TAG, LOG_FILE, 140, length);
                if (context == 0)
                    log_null_context(140);
            }

discard:
            esp_mesh_discard_context(context, 8, rx_function, 140);
        }

        buffer = load_pointer(context);
        if ((load_u32(buffer + 18) & 0x100u) != 0) {
            esp_mesh_recv_xon(context);
            free_line = 164;
        } else {
            uint32_t root_bit =
                ((*(const uint8_t *)&g_mesh_is_root) & 1u) << 3;
            flags = load_u32((uint8_t *)context + 40);
            store_u32((uint8_t *)context + 40, (flags & ~8u) | root_bit);
            if (esp_mesh_forward_packet(context) == 0)
                continue;
            free_line = 229;
        }
        esp_mesh_free_context(context, rx_function, free_line);
    }

    mesh_rx_task = 0;
    mesh_rx_task_deinit();
    return ((task_delete_fn)g_osi_funcs_p[152 / 4])(0);
}
