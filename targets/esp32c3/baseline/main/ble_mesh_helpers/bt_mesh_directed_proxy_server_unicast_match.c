/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_uar_range_start(const void *range);
extern uint32_t bt_mesh_uar_range_end(const void *range);
extern uint32_t bt_mesh_uar_selem_count(const void *range);
extern uint32_t bt_mesh_ext_sub_get_net_idx(const void *sub);
extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly gives the relocation names, but not the format bytes.
 * Supply these symbols with the original NUL-terminated contents of
 * .LC0, .LC20, .LC24, .LC25, and .LC26, respectively.
 */

typedef const void *(*range_fn)(const void *);
typedef uint32_t (*enabled_fn)(const void *);
typedef uint32_t (*address_match_fn)(uint16_t);

_Static_assert(sizeof(range_fn) == 4 &&
               sizeof(enabled_fn) == 4 &&
               sizeof(address_match_fn) == 4,
               "Requires the RV32 ILP32 function-pointer layout");

static void load_slot(void *out, const void *table, size_t offset)
{
    unsigned char *dst = out;
    const unsigned char *src = (const unsigned char *)table + offset;

    for (size_t i = 0; i < 4; ++i)
        dst[i] = src[i];
}

static const void *get_range(const void *sub)
{
    range_fn fn;
    load_slot(&fn, bt_mesh_ext_funcs_get(), 408);
    return fn(sub);
}

uint32_t bt_mesh_directed_proxy_server_unicast_match(
    const void *sub, uint16_t addr, uint8_t *selem_count)
{
    uint32_t start = bt_mesh_uar_range_start(get_range(sub));
    uint32_t end = bt_mesh_uar_range_end(get_range(sub));

    if (sub == NULL || addr == 0 || addr >= 0x8000u || selem_count == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return 0;
    }

    enabled_fn enabled;
    load_slot(&enabled, bt_mesh_ext_funcs_get(), 400);
    if (enabled(sub) == 0) {
        uint32_t net_idx = bt_mesh_ext_sub_get_net_idx(sub);
        bt_mesh_lib_log_info("Use_directed is disabled, net_idx 0x%04x", net_idx);
        return 0;
    }

    bt_mesh_lib_log_info("pxy cli unicast %04x, uar %04x-%04x", (unsigned int)addr, start, end);
    if ((uint32_t)addr >= start && (uint32_t)addr < end) {
        uint8_t count = (uint8_t)bt_mesh_uar_selem_count(get_range(sub));
        *selem_count = count;
        bt_mesh_lib_log_info("Got selem %d", (int)count);
        return 1;
    }

    address_match_fn match;
    load_slot(&match, bt_mesh_ext_funcs_get(), 128);
    uint32_t result = match(addr);
    if (result != 0) {
        *selem_count = 0;
        bt_mesh_lib_log_info("Got pxy cli with no selem");
    }

    return result;
}
