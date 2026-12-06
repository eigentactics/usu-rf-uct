/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple;

extern size_t get_models_metadata_size(const void *source);
extern void get_models_metadata(struct net_buf_simple *buf, const void *source);
extern size_t bt_mesh_ext_buf_simple_tailroom(struct net_buf_simple *buf);
extern struct net_buf_simple *bt_mesh_ext_alloc_buf(size_t size);
extern void *bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *buf,
                                           const void *data, size_t len);
extern void bt_mesh_ext_free_buf(struct net_buf_simple *buf);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The listing shows relocations to .LC0, .LC1, and .LC2, but not their
 * contents. For exact logging behavior, supply these three NUL-terminated
 * arrays with the corresponding bytes extracted from cm_data.c.o.
 */

static uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

int fetch_models_metadata(struct net_buf_simple *dst, const void *source,
                          uint32_t log_arg, size_t offset)
{
    size_t total = get_models_metadata_size(source);

    if (offset >= total) {
        bt_mesh_lib_log_warn("Too large offset %d for models metadata %d, size %d", log_arg, offset, total);
        return 0;
    }

    size_t remaining = total - offset;
    if (bt_mesh_ext_buf_simple_tailroom(dst) < remaining) {
        int capacity = load_le16((const unsigned char *)dst + 6);
        bt_mesh_lib_log_error("Too small buffer for models metadata %d, %d, expected %d", log_arg,
                              capacity, remaining);
        return -22;
    }

    if (offset == 0) {
        get_models_metadata(dst, source);
        return 0;
    }

    struct net_buf_simple *tmp = bt_mesh_ext_alloc_buf(total);
    if (tmp == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    get_models_metadata(tmp, source);

    const unsigned char *raw = (const unsigned char *)tmp;
    size_t len = load_le16(raw + 4);
    uintptr_t data_addr = (uintptr_t)load_le32(raw);
    bt_mesh_ext_buf_simple_add_mem(dst, (const void *)(data_addr + offset),
                                   len - offset);
    bt_mesh_ext_free_buf(tmp);
    return 0;
}
