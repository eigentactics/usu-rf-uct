/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct bt_mesh_hmac_segment {
    const uint8_t *data;
    size_t len;
};

extern int bt_mesh_ext_hmac_sha_256(
    const uint8_t *key,
    const struct bt_mesh_hmac_segment *segments,
    size_t segment_count,
    uint8_t *out);

int bt_mesh_s2(const char *m, uint8_t out[32])
{
    uint8_t key[32] = {0};
    struct bt_mesh_hmac_segment segment;

    segment.len = strlen(m);
    segment.data = (const uint8_t *)m;

    return bt_mesh_ext_hmac_sha_256(key, &segment, 1, out) != 0;
}
