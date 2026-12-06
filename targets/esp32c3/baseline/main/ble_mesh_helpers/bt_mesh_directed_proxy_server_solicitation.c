/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t (*mesh_word_cb)(void *);
typedef uint32_t (*mesh_index_cb)(void *, uint32_t);

struct mesh_ext_funcs {
    unsigned char reserved_000[160];
    mesh_word_cb at_160;
    mesh_word_cb at_164;
    mesh_word_cb at_168;
    mesh_index_cb at_172;
    unsigned char reserved_176[4];
    mesh_word_cb at_180;
    mesh_word_cb at_184;
    unsigned char reserved_188[188];
    mesh_word_cb at_376;
    unsigned char reserved_380[20];
    mesh_word_cb at_400;
};

extern const struct mesh_ext_funcs *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);

extern int bt_mesh_dst_in_forwarding_table_entry(void *entry, uint32_t dst);
extern int bt_mesh_start_directed_forwarding_solic(void *entry,
                                                   uint16_t *destinations,
                                                   uint32_t count);

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

int bt_mesh_directed_proxy_server_solicitation(void *proxy, void *entry)
{
    uint32_t kind;
    uint32_t flags;
    uint32_t result;
    uint32_t allocation_size;
    uint16_t *destinations;
    uint32_t count = 0;
    uint32_t index;
    int status = 0;

    if (proxy == 0 || entry == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (bt_mesh_ext_funcs_get()->at_160(proxy) != 1u) {
        bt_mesh_lib_log_info("Directed forwarding solicitation needs whitelist");
        return 0;
    }

    kind = bt_mesh_ext_funcs_get()->at_180(proxy);
    flags = bt_mesh_ext_funcs_get()->at_184(proxy);

    if (kind == 8u) {
        result = bt_mesh_ext_funcs_get()->at_400(entry);
        if ((flags & (uint32_t)(result == 1u)) == 0u) {
            (void)bt_mesh_ext_funcs_get()->at_376(entry);
            goto rejected;
        }
    } else {
        result = bt_mesh_ext_funcs_get()->at_376(entry);
        if (kind != 2u || result != 1u)
            goto rejected;

        if (bt_mesh_ext_funcs_get()->at_400(entry) != 1u)
            goto rejected;
    }

    allocation_size = bt_mesh_ext_funcs_get()->at_168(proxy);
    destinations = bt_mesh_ext_calloc(allocation_size);
    if (destinations == 0) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    for (index = 0; index < bt_mesh_ext_funcs_get()->at_164(proxy); ++index) {
        uint32_t dst = bt_mesh_ext_funcs_get()->at_172(proxy, index & 0xffu);

        if ((uint16_t)(dst - 0x8000u) < 0x7f00u ||
            (uint16_t)(dst + 4u) < 2u) {
            if (bt_mesh_dst_in_forwarding_table_entry(entry, dst) == 0)
                destinations[count++] = (uint16_t)dst;
        }
    }

    if (count != 0u) {
        status = bt_mesh_start_directed_forwarding_solic(entry, destinations,
                                                         count);
        if (status != 0)
            bt_mesh_lib_log_error("Directed proxy failed to start solicitation");
    }

    bt_mesh_ext_free(destinations);
    return status;

rejected:
    bt_mesh_lib_log_warn("Not enough to be a proxy supporting node");
    return 0;
}
