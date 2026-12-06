/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint8_t g_is_wifi_connected;
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t MESH_BCAST_ADDR[6];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_is_root;
extern void **g_osi_funcs_p;

extern uint32_t mesh_parse_option(void *, uint32_t, uint32_t *);
extern void mesh_add_option(void *, uint32_t, void *);
extern void *esp_mesh_create_context(uint32_t, const char *, uint32_t);
extern void esp_mesh_free_context(void *, const char *, uint32_t);
extern void mesh_send_process_flag(void *, uint32_t);
extern void mesh_send_process_topo(void *);
extern uint32_t esp_mesh_forward_packet(void *);

/* Keep these as calls to the external symbols, not compiler builtins. */
extern int mesh_mgmt_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *mesh_mgmt_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef struct __attribute__((packed, may_alias)) {
    uint16_t value;
} mesh_mgmt_u16;

typedef struct __attribute__((packed, may_alias)) {
    uint32_t value;
} mesh_mgmt_u32;

static inline uint32_t mesh_mgmt_load32(const void *p)
{
    return ((const volatile mesh_mgmt_u32 *)p)->value;
}

static inline void mesh_mgmt_store32(void *p, uint32_t value)
{
    ((volatile mesh_mgmt_u32 *)p)->value = value;
}

static inline void mesh_mgmt_store16(void *p, uint16_t value)
{
    ((volatile mesh_mgmt_u16 *)p)->value = value;
}

static inline uint32_t mesh_mgmt_header_size(void)
{
    return g_mesh_topology == 0 ? 28u : 33u;
}

static inline uint32_t mesh_mgmt_words(uint32_t bytes)
{
    return (bytes >> 2) + ((bytes & 3u) != 0);
}

static const char mesh_mgmt_name[] = "esp_mesh_send_mgmt";
static const char mesh_mgmt_log_data[] =
    "mesh\0\0\0\0"
    "I (%d) %s: mesh is not started\n\0"
    "mesh.c\0\0"
    "I (%d) %s: %s %u null args\n";

typedef void (*mesh_mgmt_log_fn)(uint32_t, const char *, const char *, ...);
typedef uint32_t (*mesh_mgmt_log_time_fn)(void);
typedef uint64_t (*mesh_mgmt_time_fn)(void);

uint32_t esp_mesh_send_mgmt(void *, void *, uint32_t, uint32_t);

/*
 * The retail entry reads a4 even though the supplied prototype names only
 * a0–a3. Tail-enter the C body before a compiler prologue can reuse a4.
 */
__asm__(
    ".pushsection .text.esp_mesh_send_mgmt,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl esp_mesh_send_mgmt\n"
    ".type esp_mesh_send_mgmt,@function\n"
    "esp_mesh_send_mgmt:\n"
    "tail mesh_mgmt_rv32_body\n"
    ".size esp_mesh_send_mgmt, .-esp_mesh_send_mgmt\n"
    ".popsection\n"
);

static uint32_t __attribute__((used, noinline))
mesh_mgmt_body(void *destination, void *flag_arg, uint32_t option_addr,
               uint32_t extra, uint32_t incoming_a4)
    __asm__("mesh_mgmt_rv32_body");

static uint32_t mesh_mgmt_body(void *destination, void *flag_arg,
                               uint32_t option_addr, uint32_t extra,
                               uint32_t incoming_a4)
{
    if (g_is_mesh_started == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_mgmt_log_fn log = (mesh_mgmt_log_fn)osi[83];
                if (log != NULL) {
                    uint32_t timestamp = ((mesh_mgmt_log_time_fn)osi[85])();
                    log(3, mesh_mgmt_log_data, mesh_mgmt_log_data + 8,
                        timestamp, mesh_mgmt_log_data);
                }
            }
        }
        return 0x4004u;
    }

    uint32_t option_size = 0;
    uint8_t *option = (uint8_t *)(uintptr_t)option_addr;
    if (option == NULL)
        return 0x4008u;

    uint8_t type = option[0];
    if (type > 6)
        return 0x4011u;

    uint32_t flags = (uint32_t)(uintptr_t)flag_arg;
    const void *dest = destination;
    if (type == 3 || type == 4) {
        if (dest != NULL || (flags & 8u) == 0)
            return 0x4008u;
        dest = MESH_ZERO_ADDR;
        flags |= 0x101au;
    } else if (type == 2) {
        if (dest == NULL || mesh_mgmt_memcmp(dest, MESH_BCAST_ADDR, 6) != 0)
            return 0x4008u;
        flags |= 0x1012u;
    } else if (dest == NULL) {
        dest = MESH_ZERO_ADDR;
        flags |= 0x101au;
    } else {
        flags |= 0x1012u;
    }

    if ((flags & 8u) != 0 && g_is_wifi_connected == 0)
        return 0x400bu;

    if (mesh_parse_option(option, 1, &option_size) != 0)
        return 0x4011u;
    if (option_size == 0)
        return 0x4008u;

    uint32_t aligned_size =
        mesh_mgmt_words(option_size + mesh_mgmt_header_size()) << 2;
    if ((int32_t)aligned_size > 1020)
        return 0x4008u;

    uint8_t *ctx =
        esp_mesh_create_context(aligned_size + 14u, mesh_mgmt_name, 825);
    if (ctx == NULL)
        return 0x4007u;

    uint8_t *frame = (uint8_t *)(uintptr_t)mesh_mgmt_load32(ctx);
    uint8_t *header = frame + 14;

    header[0] = (uint8_t)((header[0] & 0xf0u) | 1u);
    uint32_t ctx_flags = mesh_mgmt_load32(ctx + 40) | 1u;
    mesh_mgmt_store32(ctx + 40, ctx_flags);

    uint32_t root = *(const volatile unsigned char *)&g_mesh_is_root;
    ctx_flags = (ctx_flags & ~8u) | ((root & 1u) << 3);
    mesh_mgmt_store32(ctx + 40, ctx_flags);
    ctx[18] = 3;
    mesh_send_process_flag(ctx, flags);

    header[1] = (uint8_t)mesh_mgmt_words(option_size + mesh_mgmt_header_size());
    mesh_mgmt_store16(header + 2, (uint16_t)aligned_size);
    mesh_send_process_topo(header);
    mesh_mgmt_memcpy(frame + 22, dest, 6);

    uint32_t mode_bits = 0x8000u;
    if (option[0] == 4) {
        mesh_mgmt_store32(frame + 34, extra);
        mode_bits = 0;
    }
    uint32_t frame_flags = mesh_mgmt_load32(frame + 18);
    mesh_mgmt_store32(frame + 18, (frame_flags & ~0xc000u) | mode_bits);
    mesh_mgmt_memcpy(frame + 28, g_mesh_self_sta_addr, 6);

    mesh_add_option(option, 1, header + mesh_mgmt_header_size());
    mesh_mgmt_store16(ctx + 4, (uint16_t)(aligned_size + 14u));
    mesh_mgmt_memcpy(ctx + 12, g_mesh_self_sta_addr, 6);

    uint64_t timestamp = ((mesh_mgmt_time_fn)g_osi_funcs_p[66])();
    ctx_flags = mesh_mgmt_load32(ctx + 40);
    mesh_mgmt_store32(ctx + 24, (uint32_t)timestamp);
    mesh_mgmt_store32(ctx + 28, (uint32_t)(timestamp >> 32));
    mesh_mgmt_store32(ctx + 40,
                      (ctx_flags & ~0x180u) | ((incoming_a4 & 3u) << 7));

    uint32_t result = esp_mesh_forward_packet(ctx);
    if (result != 0)
        esp_mesh_free_context(ctx, mesh_mgmt_name, 883);
    return result;
}
