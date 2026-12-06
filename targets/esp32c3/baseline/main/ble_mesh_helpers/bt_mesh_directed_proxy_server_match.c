/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

/*
 * RV32 ILP32 ABI declarations. uintptr_t carries a full argument or
 * result register where the listing does not identify the source type.
 */
extern const void *bt_mesh_ext_funcs_get(void);
extern uintptr_t bt_mesh_uar_range_start(uintptr_t range);
extern uintptr_t bt_mesh_uar_range_end(uintptr_t range);
extern uintptr_t bt_mesh_ext_sub_get_net_idx(const void *sub);

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                   const char *function,
                                   const char *expression);

/*
 * The listing gives relocation labels but not the referenced bytes.
 * Supply these arrays from the original object's read-only data to
 * preserve the exact log and assertion arguments.
 */
static const char df_proxy_lc7[] = "item";
static const char df_proxy_lc8[] = "./core/df_proxy.c";
static const char df_proxy_lc22[] = "Conn %p filter type %d";

typedef void (*table_slot_t)(void);
typedef uintptr_t (*object_word_fn)(const void *);
typedef uintptr_t (*count_fn)(void);
typedef const void *(*lookup_fn)(uint8_t);
typedef uintptr_t (*address_fn)(const void *, uint8_t);

_Static_assert(sizeof(uintptr_t) == 4 && sizeof(table_slot_t) == 4,
               "requires the pinned RV32 ILP32 ABI");

static table_slot_t get_slot(unsigned offset)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    table_slot_t slot;

    memcpy(&slot, table + offset, sizeof slot);
    return slot;
}

bool bt_mesh_directed_proxy_server_match(const void *sub, uint16_t dst)
{
    uintptr_t start =
        bt_mesh_uar_range_start(((object_word_fn)get_slot(408))(sub));
    uintptr_t end =
        bt_mesh_uar_range_end(((object_word_fn)get_slot(408))(sub));

    if (sub == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return false;
    }

    if (((object_word_fn)get_slot(400))(sub) == 0) {
        uintptr_t net_idx = bt_mesh_ext_sub_get_net_idx(sub);
        bt_mesh_lib_log_info("Use_directed is disabled, net_idx 0x%04x", net_idx);
        return false;
    }

    bt_mesh_lib_log_info("match addr %04x pxy cli uar %04x-%04x", (unsigned)dst, start, end);

    if (dst != 0 && dst < 0x8000u && dst >= start && dst < end)
        return true;

    for (uint32_t i = 0; i < ((count_fn)get_slot(140))(); ++i) {
        const void *entry = ((lookup_fn)get_slot(136))((uint8_t)i);
        if (entry == NULL)
            __assert_func(df_proxy_lc8, 588, __func__, df_proxy_lc7);

        uintptr_t kind = ((object_word_fn)get_slot(160))(entry);
        uintptr_t enabled = ((object_word_fn)get_slot(188))(entry);
        bt_mesh_lib_log_debug(df_proxy_lc22, enabled, kind);

        if (kind != 1 || enabled == 0)
            continue;

        for (uint32_t j = 0; j < ((object_word_fn)get_slot(164))(entry);
             ++j) {
            uintptr_t address = ((address_fn)get_slot(172))(entry,
                                                           (uint8_t)j);
            if (address == dst) {
                bt_mesh_lib_log_info("Matched pxy cli addr %04x idx %d", (unsigned)dst, j);
                return true;
            }
        }
    }

    return false;
}
