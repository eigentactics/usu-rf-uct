/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t esp_mesh_txupQ_pending(uint32_t, uint32_t, uint32_t,
                                     const char *, int);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(uint32_t);

static const char mesh_tag[] = "mesh";
static const char mesh_source[] = "mesh_schedule.c";
static const char force_name[] = "esp_mesh_force_txupQ_pending";

static const char null_format[] = "I (%d) %s: %s %u null args\n";
static const char warning_format[] =
    "W (%d) %s: [%s,%d] %s %02x:%02x:%02x:%02x:%02x:%02x, err:0x%x\n";

static uint32_t load_word(uint32_t address)
{
    uint32_t value;
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r"(value) : "r"(address) : "memory");
    return value;
}

static uint32_t load_queue_word(uint32_t address)
{
    uint32_t value;
    __asm__ volatile ("lw %0, 38(%1)"
                      : "=r"(value) : "r"(address) : "memory");
    return value;
}

uint32_t esp_mesh_force_txupQ_pending(uint32_t arg)
{
    uint32_t entry = arg != 0 ? load_word(arg) : 0;

    if (entry == 0) {
        const uint32_t error = 0x4008;
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != 0) {
                    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])(error);
                    log(3, mesh_tag, null_format, timestamp, mesh_tag,
                        mesh_source, arg == 0 ? 1503 : 1504);
                }
            }
        }
        return error;
    }

    uint32_t result = esp_mesh_txupQ_pending(arg, 1, load_queue_word(entry),
                                           force_name, 1514);
    if (result != 0) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != 0) {
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])(result);
                const char *reason = result == UINT32_MAX ? "no found" :
                                     result == 0x4004 ? "mesh not start" : "";
                const volatile uint8_t *bytes =
                    (const volatile uint8_t *)(uintptr_t)arg;
                unsigned b5 = bytes[17];
                unsigned b4 = bytes[16];
                unsigned b3 = bytes[15];
                unsigned b2 = bytes[14];
                unsigned b1 = bytes[13];
                unsigned b0 = bytes[12];

                log(2, mesh_tag, warning_format, timestamp, mesh_tag,
                    mesh_source, 1516, reason, b0, b1, b2, b3, b4, b5,
                    (unsigned)result);
            }
        }
    }

    (void)esp_mesh_txupQ_pending(arg, 0, load_queue_word(entry),
                                force_name, 1519);
    return 0;
}
