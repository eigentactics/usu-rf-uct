/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct bt_mesh_model;
struct bt_mesh_blob_capabilities;

extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *model);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies these format strings by relocation label but
 * does not give their bytes. Supply the original NUL-terminated strings
 * under the names below when linking. The original .LC labels are local
 * to mbt_srv.c.o and cannot be imported directly.
 */

/* Native integer representation is little-endian on the pinned target. */
static uint16_t load_u16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const unsigned char *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u16(unsigned char *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

static void store_u32(unsigned char *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

int bt_mesh_set_blob_capabilities(
    struct bt_mesh_model *model,
    const struct bt_mesh_blob_capabilities *capabilities)
{
    const unsigned char *src = (const unsigned char *)capabilities;

    if (model == NULL || src == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    const int min_log = src[0];
    if (min_log < 6 || min_log > 32) {
        bt_mesh_lib_log_error("Invalid Min Block Size Log 0x%02x", min_log);
        return -22;
    }

    const int max_log = src[1];
    if (max_log < 6 || max_log > 32) {
        bt_mesh_lib_log_error("Invalid Max Block Size Log 0x%02x", max_log);
        return -22;
    }

    if (max_log < min_log) {
        bt_mesh_lib_log_error("Min Block Size Log 0x%02x larger than Max Block Size Log 0x%02x", min_log, max_log);
        return -22;
    }

    if (load_u16(src + 2) == 0) {
        bt_mesh_lib_log_error("Invalid Max Total Chunks 0x%04x", 0);
        return -22;
    }

    const int chunk_size = load_u16(src + 4);
    if (chunk_size <= 7) {
        bt_mesh_lib_log_error("Invalid Max Chunk Size 0x%04x", chunk_size);
        return -22;
    }

    if (load_u32(src + 8) == 0) {
        bt_mesh_lib_log_error("Invalid Max BLOB Size 0x%08lx", 0);
        return -22;
    }

    const int mtu_size = load_u16(src + 12);
    if (mtu_size <= 19) {
        bt_mesh_lib_log_error("Invalid Server MTU Size 0x%04x", mtu_size);
        return -22;
    }

    const int modes = src[14];
    if ((modes & 3) == 0) {
        bt_mesh_lib_log_error("Invalid Supported Transfer Mode 0x%02x", modes);
        return -22;
    }

    unsigned char *dst = bt_mesh_ext_model_get_user_data(model);
    if (dst == NULL) {
        /* The original leaves the restored capabilities pointer in a1. */
        bt_mesh_lib_log_error("No BLOB Transfer Server state provided", capabilities);
        return -22;
    }

    const int state = dst[54];
    if (state != 0) {
        bt_mesh_lib_log_error("Invalid Transfer Phase 0x%02x for setting capabilities", state);
        return -5;
    }

    /*
     * Re-read the source after the external call. Preserve the grouping
     * of loads and stores if the source overlaps the destination.
     */
    store_u16(dst + 84, load_u16(src));

    const uint16_t copy_mtu = load_u16(src + 12);
    const uint16_t copy_chunk_count = load_u16(src + 2);
    const uint16_t copy_chunk_size = load_u16(src + 4);
    const uint32_t copy_blob_size = load_u32(src + 8);

    store_u16(dst + 86, copy_chunk_count);
    store_u16(dst + 88, copy_chunk_size);
    store_u32(dst + 92, copy_blob_size);
    store_u16(dst + 96, copy_mtu);
    dst[98] = src[14];

    return 0;
}
