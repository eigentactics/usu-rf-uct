/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct bt_mesh_ext_buf_simple;

extern size_t get_comp_data_size(const void *comp);
extern void get_comp_data(struct bt_mesh_ext_buf_simple *buf,
                          const void *comp, uintptr_t option);
extern size_t bt_mesh_ext_buf_simple_tailroom(
    const struct bt_mesh_ext_buf_simple *buf);
extern struct bt_mesh_ext_buf_simple *bt_mesh_ext_alloc_buf(size_t size);
extern void *bt_mesh_ext_buf_simple_add_mem(
    struct bt_mesh_ext_buf_simple *buf, const void *data, size_t len);
extern void bt_mesh_ext_free_buf(struct bt_mesh_ext_buf_simple *buf);

extern void bt_mesh_lib_log_warn(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly gives relocations but not the format-string bytes.
 * Supply these arrays at link time with the original NUL-terminated
 * contents of .LC2, .LC3, and .LC4, respectively.
 */

int fetch_comp_data(struct bt_mesh_ext_buf_simple *dst, const void *comp,
                    uintptr_t log_arg, size_t offset, uintptr_t option)
{
    size_t total = get_comp_data_size(comp);

    if (offset >= total) {
        bt_mesh_lib_log_warn("Too large offset %d for comp data %d, size %d", log_arg, offset, total);
        return 0;
    }

    size_t remaining = total - offset;
    if (bt_mesh_ext_buf_simple_tailroom(dst) <= 9 ||
        bt_mesh_ext_buf_simple_tailroom(dst) < remaining) {
        uint16_t capacity;
        memcpy(&capacity, (const unsigned char *)dst + 6, sizeof capacity);
        bt_mesh_lib_log_error("Too small buffer for comp data %d, %d, expected %d", log_arg, (int)capacity, (int)remaining);
        return -22;
    }

    if (offset == 0) {
        get_comp_data(dst, comp, option);
        return 0;
    }

    struct bt_mesh_ext_buf_simple *tmp = bt_mesh_ext_alloc_buf(total);
    if (tmp == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    get_comp_data(tmp, comp, 0);

    uint16_t len;
    uintptr_t data;
    memcpy(&len, (const unsigned char *)tmp + 4, sizeof len);
    memcpy(&data, (const unsigned char *)tmp, sizeof data);
    bt_mesh_ext_buf_simple_add_mem(dst, (const void *)(data + offset),
                                   (size_t)len - offset);
    bt_mesh_ext_free_buf(tmp);
    return 0;
}
