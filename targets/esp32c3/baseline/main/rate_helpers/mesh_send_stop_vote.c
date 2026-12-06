/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_self_sta_addr[6];
extern void **g_osi_funcs_p;

extern void *esp_mesh_create_context(uint32_t, const char *, uint32_t);
extern void mesh_send_process_topo(void *);
extern uint32_t esp_mesh_push_to_tx_queue(void **, uint32_t);
extern void esp_mesh_free_context(void *, const char *, uint32_t);

/* Keep the four copies as calls to the external memcpy symbol. */
extern void *stop_vote_copy(void *, const void *, size_t) __asm__("memcpy");

typedef struct __attribute__((__packed__, __may_alias__)) {
    uint16_t value;
} stop_vote_u16;

typedef struct __attribute__((__packed__, __may_alias__)) {
    uint32_t value;
} stop_vote_u32;

static inline uint16_t stop_vote_load16(const void *p)
{
    return ((const stop_vote_u16 *)p)->value;
}

static inline uint32_t stop_vote_load32(const void *p)
{
    return ((const stop_vote_u32 *)p)->value;
}

static inline void stop_vote_store16(void *p, uint16_t value)
{
    ((stop_vote_u16 *)p)->value = value;
}

static inline void stop_vote_store32(void *p, uint32_t value)
{
    ((stop_vote_u32 *)p)->value = value;
}

uint32_t mesh_send_stop_vote(void *arg0, void *arg1, uint32_t arg2,
                             uint32_t arg3)
{
    static const char caller[] = "mesh_send_stop_vote";
    const volatile unsigned char *const root =
        (const volatile unsigned char *)&g_mesh_is_root;
    const unsigned char broadcast[6] = {
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff
    };
    void *context = NULL;
    unsigned char *ctx;
    unsigned char *packet;
    uint32_t words;
    uint32_t flags;
    uint32_t status;
    uint8_t root_byte;
    uint32_t (*queue_arg)(uint32_t);

    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (*root != 0 && arg0 == NULL)
        return 0;

    words = g_mesh_topology != 0 ? 9u : 7u;
    context = esp_mesh_create_context(14u + 4u * words, caller, 0x979u);
    if (context == NULL)
        return 0x4007u;

    ctx = context;
    packet = (unsigned char *)(uintptr_t)stop_vote_load32(ctx);
    packet[14] = (uint8_t)((packet[14] & 0xf0u) | 1u);

    words = g_mesh_topology != 0 ? 9u : 7u;
    packet[15] = (uint8_t)words;
    stop_vote_store16(packet + 16, (uint16_t)(4u * words));
    mesh_send_process_topo(packet + 14);

    flags = stop_vote_load32(packet + 18);
    stop_vote_store32(packet + 18, (flags & 0xfd7f3fffu) | 0x02808000u);
    stop_vote_copy(packet + 22, broadcast, 6);
    stop_vote_copy(packet + 28, g_mesh_self_sta_addr, 6);

    ctx = context;
    stop_vote_store16(ctx + 4, (uint16_t)(stop_vote_load16(packet + 16) + 14u));
    flags = stop_vote_load32(ctx + 40);
    ctx[18] = (uint8_t)(uintptr_t)arg0;
    stop_vote_store32(ctx + 40, flags | 1u);
    root_byte = *root;
    ctx[40] = (uint8_t)((ctx[40] & 0xf5u) | 2u | ((root_byte & 1u) << 3));

    stop_vote_copy(ctx + 12, g_mesh_self_sta_addr, 6);
    stop_vote_copy(ctx + 6, broadcast, 6);
    stop_vote_store32(ctx + 32, UINT32_MAX);

    queue_arg = (uint32_t (*)(uint32_t))g_osi_funcs_p[40];
    status = esp_mesh_push_to_tx_queue(&context, queue_arg(stop_vote_load32(ctx + 36)));
    if (status != 0)
        esp_mesh_free_context(context, caller, 0x994u);

    return status;
}
