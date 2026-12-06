/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern void **g_osi_funcs_p;
extern uint8_t MESH_ZERO_ADDR[6];

extern uint32_t esp_mesh_match_self(const uint8_t *addr);
extern uint32_t esp_mesh_delivery_toSelf(uint32_t context);
extern uint32_t esp_mesh_delivery_toDS(uint32_t context);
extern void esp_mesh_discard_context(uint32_t context, uint32_t reason,
                                     const char *function, unsigned line);

typedef uint32_t mesh_word __attribute__((__may_alias__));
typedef void (*mesh_log_write_fn)(unsigned level, const char *tag,
                                  const char *format, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";

static mesh_log_write_fn mesh_get_info_logger(void ***osi_out)
{
    if (g_log_level <= 2u)
        return 0;

    void **osi = g_osi_funcs_p;
    if (osi == 0 || osi[83] == 0)
        return 0;

    *osi_out = osi;
    return (mesh_log_write_fn)osi[83];
}

static void mesh_log_null_argument(unsigned line)
{
    void **osi;
    mesh_log_write_fn write_log = mesh_get_info_logger(&osi);
    if (write_log != 0) {
        int timestamp = (int)((mesh_log_timestamp_fn)osi[85])();
        write_log(3u, mesh_tag, "I (%d) %s: %s %u null args\n",
                  timestamp, mesh_tag, "mesh_schedule.c", line);
    }
}

static void mesh_log_delivery_failure(int to_self, uint32_t error)
{
    void **osi;
    mesh_log_write_fn write_log = mesh_get_info_logger(&osi);
    if (write_log != 0) {
        int timestamp = (int)((mesh_log_timestamp_fn)osi[85])();
        if (to_self) {
            write_log(3u, mesh_tag,
                      "I (%d) %s: %d<healing>toSelf packets loss, err:0x%x\n",
                      timestamp, mesh_tag, 0xa0a, (unsigned)error);
        } else {
            write_log(3u, mesh_tag,
                      "I (%d) %s: %d<healing>toDS packets loss, err:0x%x\n",
                      timestamp, mesh_tag, 0xa12, (unsigned)error);
        }
    }
}

uint32_t mesh_xon_deliver_packet(uint32_t context)
{
    if (context == 0u) {
        mesh_log_null_argument(0x9f9u);
        return 0x4008u;
    }

    uint8_t *ctx = (uint8_t *)(uintptr_t)context;
    uint32_t packet_address = *(const mesh_word *)(const void *)ctx;
    if (packet_address == 0u) {
        mesh_log_null_argument(0x9fau);
        return 0x4008u;
    }

    const uint8_t *packet = (const uint8_t *)(uintptr_t)packet_address;
    if (*(const unsigned char *)&g_mesh_is_root == 0u ||
        (packet[14] & 0x20u) == 0u)
        return UINT32_MAX;

    mesh_word *flags = (mesh_word *)(void *)(ctx + 40);
    *flags |= 4u;

    /* Bit 22 of the little-endian word at packet offset 18. */
    int to_self = (packet[20] & 0x40u) != 0u;
    uint32_t error;
    if (to_self) {
        const uint8_t *destination = packet + 22;
        if (esp_mesh_match_self(destination) == 0u &&
            memcmp(destination, MESH_ZERO_ADDR, 6u) != 0)
            return 0u;

        error = esp_mesh_delivery_toSelf(context);
    } else {
        error = esp_mesh_delivery_toDS(context);
    }

    if (error != 0u) {
        mesh_log_delivery_failure(to_self, error);
        esp_mesh_discard_context(context, 0x4015u, __func__,
                                 to_self ? 0xa0bu : 0xa13u);
    }

    return 0u;
}
