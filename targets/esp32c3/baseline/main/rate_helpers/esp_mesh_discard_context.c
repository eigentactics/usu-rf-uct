/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_match_self(const uint8_t *address);
extern void esp_mesh_push_to_xmit_state_queue(uint32_t *state, uint32_t wait);
extern void esp_mesh_free_context(void *context, const char *caller,
                                  uint32_t line);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef struct __attribute__((__packed__, __may_alias__)) {
    uint32_t value;
} packed_u32;

typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

static uint32_t discard_null_context(unsigned line)
{
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;

        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[83];

            if (log_write != 0) {
                log_timestamp_fn timestamp = (log_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                static const char tag[] = "mesh";

                log_write(3, tag, "I (%d) %s: %s %u null args\n",
                          (int)now, tag, "mesh_schedule.c", line);
            }
        }
    }

    return UINT32_C(0x4008);
}

static int mesh_is_root_now(void)
{
    return *(const volatile unsigned char *)&g_mesh_is_root != 0;
}

uint32_t esp_mesh_discard_context(uint32_t context, uint32_t state)
{
    if (context == 0)
        return discard_null_context(2532);

    uint8_t *ctx = (uint8_t *)(uintptr_t)context;
    uint32_t packet = *(const alias_u32 *)ctx;

    if (packet == 0)
        return discard_null_context(2533);

    const uint8_t *frame = (const uint8_t *)(uintptr_t)packet;
    const uint8_t *address = frame + 22;
    const volatile alias_u32 *flags_word =
        (const volatile alias_u32 *)(ctx + 40);

    if (state != 9 &&
        (*flags_word & 1u) != 0 &&
        (((const packed_u32 *)(frame + 18))->value & UINT32_C(0x0100c000))
            == UINT32_C(0x01000000) &&
        esp_mesh_match_self(address) == 0) {
        int different = memcmp(address, MESH_ZERO_ADDR, 6);
        uint32_t flags = *flags_word;

        if (different == 0 && mesh_is_root_now() && (flags & 4u) == 0)
            goto check_root;

        if ((flags & 8u) == 0 || (frame[14] & 32u) == 0)
            goto push_state;
    }

    if (memcmp(address, MESH_ZERO_ADDR, 6) != 0)
        goto free_context;

check_root:
    if (!mesh_is_root_now() || (*flags_word & 1u) == 0)
        goto free_context;

push_state:
    esp_mesh_push_to_xmit_state_queue(&state, 0);

free_context:
    esp_mesh_free_context(ctx, "esp_mesh_discard_context", 2547);
    return 0;
}
