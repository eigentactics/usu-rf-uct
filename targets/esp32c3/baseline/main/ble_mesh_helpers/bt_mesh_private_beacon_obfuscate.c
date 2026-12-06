/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const char *bt_hex(const void *buf, size_t len);
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern void bt_mesh_ext_put_be16(uint16_t value, uint8_t *dst);
extern int bt_mesh_ext_encrypt_be(const uint8_t *key,
                                  const uint8_t *input, uint8_t *output);

/* A separate C identifier keeps these calls from being folded as builtins. */
extern void *beacon_memcpy(void *dst, const void *src, size_t len)
    __asm__("memcpy");

/*
 * The disassembly identifies the log format as .LC4 but does not include its
 * bytes. Supply the original format bytes under a link-visible .LC4 symbol;
 * the local label in crypto.c.o cannot resolve this reference by itself.
 */

int bt_mesh_private_beacon_obfuscate(uint8_t *beacon, const uint8_t *key)
{
    _Alignas(4) uint8_t scratch[32] = {0};
    uint8_t *block = scratch;
    uint8_t *other = scratch + 16;
    int err;

    bt_mesh_lib_log_debug("Random %s, PrivateBeaconKey %s", bt_hex(beacon, 13), bt_hex(key, 16));

    block[0] = 0x19;
    beacon_memcpy(block + 1, beacon, 13);
    bt_mesh_ext_put_be16(5, block + 14);
    err = bt_mesh_ext_encrypt_be(key, block, block);
    if (err != 0)
        return err;

    for (size_t i = 0; i < 5; ++i)
        other[i] = beacon[13 + i];
    for (size_t i = 5; i < 16; ++i)
        other[i] = 0;
    for (size_t i = 0; i < 16; ++i)
        block[i] ^= other[i];

    err = bt_mesh_ext_encrypt_be(key, block, block);
    if (err != 0)
        return err;

    other[0] = 1;
    beacon_memcpy(other + 1, beacon, 13);
    bt_mesh_ext_put_be16(0, other + 14);
    err = bt_mesh_ext_encrypt_be(key, other, other);
    if (err != 0)
        return err;

    for (size_t i = 0; i < 16; ++i)
        block[i] ^= other[i];
    for (size_t i = 0; i < 8; ++i)
        beacon[18 + i] = block[i];

    block[0] = 1;
    beacon_memcpy(block + 1, beacon, 13);
    bt_mesh_ext_put_be16(1, block + 14);
    err = bt_mesh_ext_encrypt_be(key, block, block);
    if (err != 0)
        return err;

    for (size_t i = 0; i < 5; ++i)
        beacon[13 + i] ^= block[i];

    return 0;
}
