/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * ESP32-C3 RV32 ILP32 ABI reconstruction. The return value models the
 * contents of a0 at ret, not necessarily the original C return type.
 * The external declarations model the call ABI; link without cross-TU LTO
 * against implementations that use different source-level prototypes.
 *
 * The listing gives relocations but not the format-string bytes. Export
 * the original prb.c.o literals .LC6 through .LC11 under the corresponding
 * bt_mesh_prb_lc* names below to preserve the logging calls exactly.
 */

typedef struct __attribute__((__may_alias__)) {
    uint8_t *data;
    uint16_t len;
} prb_buf_prefix;

typedef struct __attribute__((__may_alias__)) {
    uint8_t reserved[4];
    uint32_t flags;
} prb_config_prefix;

typedef uintptr_t (*prb_subnet_callback)(void *);

typedef struct __attribute__((__may_alias__)) {
    uint8_t reserved0[620];
    prb_subnet_callback read_count;
    uint8_t reserved1[4];
    prb_subnet_callback update_count;
} prb_funcs_prefix;

_Static_assert(sizeof(void *) == 4 && sizeof(uintptr_t) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(prb_buf_prefix, len) == 4, "buffer layout");
_Static_assert(offsetof(prb_config_prefix, flags) == 4, "config layout");
_Static_assert(offsetof(prb_funcs_prefix, read_count) == 620, "callback layout");
_Static_assert(offsetof(prb_funcs_prefix, update_count) == 628, "callback layout");

/* Use an alias to retain the external memcpy call rather than inline it. */
extern void *prb_copy(void *, const void *, size_t) __asm__("memcpy");

extern uintptr_t bt_mesh_lib_log_error(const char *, ...);
extern uintptr_t bt_mesh_lib_log_debug(const char *, ...);
extern uintptr_t bt_mesh_lib_log_warn(const char *, ...);

extern void *bt_mesh_ext_beacon_cache_check(uint8_t *, unsigned int);
extern void bt_mesh_ext_beacon_cache_add(uint8_t *, void *, unsigned int);
extern void *bt_mesh_subnet_find_with_mpb(uint8_t *, uint8_t *);
extern unsigned int bt_mesh_ext_sub_get_kr_phase(void *);
extern unsigned int bt_mesh_ext_sub_get_net_idx(void *);
extern void *bt_mesh_ext_buf_simple_pull(void *, size_t);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *);
extern uint32_t bt_mesh_ext_buf_simple_pull_be32(void *);
extern unsigned int bt_mesh_ext_primary_subnet_exist(void);
extern uint32_t bt_mesh_ext_net_get_iv_index(void);
extern unsigned int bt_mesh_ext_net_is_ivu_initiator(void);
extern unsigned int bt_mesh_ext_net_is_ivu_in_progress(void);
extern void bt_mesh_ext_beacon_ivu_initiator(unsigned int);
extern unsigned int bt_mesh_ext_net_iv_update(uint32_t, unsigned int);
extern unsigned int bt_mesh_ext_kr_update(void *, unsigned int, unsigned int);
extern void bt_mesh_ext_net_secure_beacon_update(void *);
extern void bt_mesh_ext_net_sec_update(void *);
extern const prb_config_prefix *bt_mesh_ext_config_get(void);
extern uintptr_t bt_mesh_private_beacon_state_get(void);
extern const prb_funcs_prefix *bt_mesh_ext_funcs_get(void);

uintptr_t bt_mesh_private_beacon_recv(void *buf)
{
    prb_buf_prefix *b = buf;
    uint16_t len = b->len;
    _Alignas(4) uint8_t cache_key[21] = {0};
    uint8_t new_key = 0;
    uint8_t *data;
    void *subnet;
    unsigned int flags, kr, ivu, net_idx;
    unsigned int iv_changed = 0;
    unsigned int kr_changed;
    uint32_t iv_index, current_iv_index;
    const prb_config_prefix *config;
    const prb_funcs_prefix *funcs;
    uintptr_t result;

    if (len != 26)
        return bt_mesh_lib_log_error("Malformed private beacon (len %u)", (int)len);

    data = b->data;
    prb_copy(cache_key, data, 13);
    for (unsigned int i = 0; i < 8; ++i)
        cache_key[13 + i] = data[18 + i];

    subnet = bt_mesh_ext_beacon_cache_check(cache_key, 1);
    if (subnet != NULL) {
        bt_mesh_lib_log_debug("We've seen this private beacon before");
        goto observe;
    }

    subnet = bt_mesh_subnet_find_with_mpb(b->data, &new_key);
    if (subnet == NULL)
        return bt_mesh_lib_log_debug("No subnet that matched private beacon");

    if (bt_mesh_ext_sub_get_kr_phase(subnet) == 2 && new_key == 0)
        return bt_mesh_lib_log_warn("Ignoring Phase 2 KR Update secured using old key");

    bt_mesh_ext_buf_simple_pull(buf, 13);
    flags = bt_mesh_ext_buf_simple_pull_u8(buf);
    iv_index = bt_mesh_ext_buf_simple_pull_be32(buf);
    bt_mesh_ext_beacon_cache_add(cache_key, subnet, 1);

    if (bt_mesh_ext_primary_subnet_exist() &&
        bt_mesh_ext_sub_get_net_idx(subnet) != 0 &&
        (flags & 3u) == 2u) {
        bt_mesh_lib_log_warn("Ignoring private beacon on non-primary subnet");
        goto observe;
    }

    net_idx = bt_mesh_ext_sub_get_net_idx(subnet);
    current_iv_index = bt_mesh_ext_net_get_iv_index();
    bt_mesh_lib_log_debug("MPB: net_idx 0x%03x iv_index 0x%08lx current iv_index 0x%08lx", net_idx, iv_index, current_iv_index);

    kr = flags & 1u;
    ivu = (flags >> 1) & 1u;
    if (bt_mesh_ext_net_is_ivu_initiator() &&
        bt_mesh_ext_net_is_ivu_in_progress() == ivu)
        bt_mesh_ext_beacon_ivu_initiator(0);

    if (bt_mesh_ext_primary_subnet_exist() &&
        bt_mesh_ext_sub_get_net_idx(subnet) == 0) {
        iv_changed = bt_mesh_ext_net_iv_update(iv_index, ivu);
    } else if (!bt_mesh_ext_primary_subnet_exist() &&
               bt_mesh_ext_sub_get_net_idx(subnet) != 0) {
        iv_changed = bt_mesh_ext_net_iv_update(iv_index, ivu);
    }

    kr_changed = bt_mesh_ext_kr_update(subnet, kr, new_key);
    if (kr_changed)
        bt_mesh_ext_net_secure_beacon_update(subnet);

    if (iv_changed)
        bt_mesh_ext_net_sec_update(NULL);
    else if (kr_changed)
        bt_mesh_ext_net_sec_update(subnet);

observe:
    config = bt_mesh_ext_config_get();
    if ((config->flags & 4u) == 0)
        return (uintptr_t)config;

    result = bt_mesh_private_beacon_state_get();
    if (result != 1)
        return result;

    funcs = bt_mesh_ext_funcs_get();
    result = funcs->read_count(subnet);
    if (result == 255)
        return result;

    funcs = bt_mesh_ext_funcs_get();
    return funcs->update_count(subnet);
}
