/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern const char *bt_hex(const void *buf, size_t len);
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern void bt_mesh_ext_put_be16(uint16_t value, uint8_t *dst);
extern int bt_mesh_ext_encrypt_be(const uint8_t *key, const uint8_t *input,
                                  uint8_t *output);

/*
 * The disassembly gives the relocations to .LC4 and .LC5, but not the
 * strings themselves. To link this replacement, provide these two arrays
 * with the exact NUL-terminated bytes from crypto.c.o. The original local
 * labels cannot be referenced directly from a separate object.
 */

static void clear_bytes(volatile uint8_t *dst, size_t len)
{
    while (len != 0) {
        *dst++ = 0;
        --len;
    }
}

int bt_mesh_private_beacon_deobfuscate(uint8_t *beacon, const uint8_t *key)
{
    _Alignas(4) uint8_t scratch[16 + 16 + 16 + 26];
    uint8_t *const counter1 = scratch;
    uint8_t *const auth = scratch + 16;
    uint8_t *const block = scratch + 32;
    uint8_t *const packet = scratch + 48;
    uint8_t *const data = packet + 13;
    uint8_t *const tag = packet + 18;
    int rc;

    /* Keep the original external memcpy calls even with builtins enabled. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    clear_bytes(counter1, 16);
    bt_mesh_lib_log_debug("Random %s, PrivateBeaconKey %s", bt_hex(beacon, 13), bt_hex(key, 16));

    copy(packet, beacon, 26);

    counter1[0] = 1;
    copy(counter1 + 1, packet, 13);
    bt_mesh_ext_put_be16(1, counter1 + 14);
    rc = bt_mesh_ext_encrypt_be(key, counter1, counter1);
    if (rc != 0)
        return rc;

    for (size_t i = 0; i < 5; ++i)
        data[i] ^= counter1[i];

    clear_bytes(auth, 32);
    auth[0] = 25;
    copy(auth + 1, packet, 13);
    bt_mesh_ext_put_be16(5, auth + 14);
    rc = bt_mesh_ext_encrypt_be(key, auth, auth);
    if (rc != 0)
        return rc;

    for (size_t i = 0; i < 5; ++i)
        block[i] = data[i];
    clear_bytes(block + 5, 11);
    for (size_t i = 0; i < 16; ++i)
        auth[i] ^= block[i];

    rc = bt_mesh_ext_encrypt_be(key, auth, auth);
    if (rc != 0)
        return rc;

    block[0] = 1;
    copy(block + 1, packet, 13);
    bt_mesh_ext_put_be16(0, block + 14);
    rc = bt_mesh_ext_encrypt_be(key, block, block);
    if (rc != 0)
        return rc;

    for (size_t i = 0; i < 16; ++i)
        auth[i] ^= block[i];

    for (size_t i = 0; i < 8; i += 2) {
        if (tag[i] != auth[i] || tag[i + 1] != auth[i + 1])
            return -1;
    }

    bt_mesh_lib_log_debug("Authentication is successful!");
    copy(beacon, packet, 26);
    return 0;
}
