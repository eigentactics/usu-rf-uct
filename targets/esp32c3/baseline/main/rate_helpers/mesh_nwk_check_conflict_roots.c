/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void *mesh_conn_mutex;
extern uint16_t g_mesh_max_layer;

extern void mesh_mutex_lock(void *, const char *, unsigned);
extern void mesh_mutex_unlock(void *, const char *, unsigned);
extern void esp_mesh_lookup_route(const uint8_t *, int8_t *, uint32_t *);
extern void mesh_nwk_remove_conflict_roots(const uint8_t *, uint8_t *);
extern void mesh_send_roots_fixed(const uint8_t *, unsigned);
extern void mesh_send_roots_stop(const uint8_t *);
extern void mesh_send_roots_gone(const uint8_t *, unsigned);

uint32_t mesh_nwk_check_conflict_roots(uint32_t, uint32_t);

/*
 * The public prototype has two parameters, but the original entry point
 * also consumes the incoming a2 register. Forward it before any C code
 * can clobber it.
 */
__asm__(
    ".pushsection .text.mesh_nwk_check_conflict_roots,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl mesh_nwk_check_conflict_roots\n"
    ".type mesh_nwk_check_conflict_roots,@function\n"
    "mesh_nwk_check_conflict_roots:\n"
    "tail mesh_nwk_check_conflict_roots_impl\n"
    ".size mesh_nwk_check_conflict_roots, .-mesh_nwk_check_conflict_roots\n"
    ".popsection\n"
);

static const char function_name[] = "mesh_nwk_check_conflict_roots";
static const char log_tag[] = "mesh";
static const char log_file[] = "mesh_parent.c";
static const char null_args_format[] = "I (%d) %s: %s %u null args\n";

typedef uint32_t (*timestamp_fn)(uint32_t);
typedef void (*log_fn)(unsigned, const char *, const char *, ...);

static uint32_t __attribute__((used, noinline))
mesh_nwk_check_conflict_roots_impl(uint32_t operation, uint32_t record_addr,
                                   uint32_t roots_addr)
{
    if (record_addr == 0 || roots_addr == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                log_fn log = (log_fn)osi[83];
                if (log != 0) {
                    uint32_t timestamp = ((timestamp_fn)osi[85])(0x4008u);
                    log(3, log_tag, null_args_format, (int)timestamp,
                        log_tag, log_file, record_addr == 0 ? 2913u : 2914u);
                }
            }
        }
        return 0x4008u;
    }

    const uint8_t *record = (const uint8_t *)(uintptr_t)record_addr;
    const uint8_t *address = record + 4;
    uint8_t *roots = (uint8_t *)(uintptr_t)roots_addr;
    int8_t route_status;
    uint32_t route_info;

    mesh_mutex_lock(mesh_conn_mutex, function_name, 2919u);
    esp_mesh_lookup_route(address, &route_status, &route_info);
    mesh_mutex_unlock(mesh_conn_mutex, function_name, 2921u);

    switch (operation) {
    case 28:
    case 29:
        if (route_status == -1 && (route_info >> 16) == 0xffffu)
            return 0;
        mesh_nwk_remove_conflict_roots(address, roots);
        break;

    case 30:
        mesh_nwk_remove_conflict_roots(address, roots);
        if (route_status == -1 && (route_info >> 16) == 0xffffu) {
            unsigned layer = (unsigned)record[0] | ((unsigned)record[1] << 8);
            if (layer != 0 && layer < g_mesh_max_layer)
                mesh_send_roots_gone(record, roots[0]);
            return 0;
        }
        break;

    default:
        return 0;
    }

    mesh_send_roots_fixed(address, roots[0]);
    mesh_send_roots_stop(address);
    return 0x4035u;
}
