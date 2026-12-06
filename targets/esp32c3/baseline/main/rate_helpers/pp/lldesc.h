/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * The Wi-Fi MAC DMA descriptor used by libpp.a for RX buffers (wdev.o) and
 * for each esf_buf's data block (esf_buf.o).
 *
 * The layout is ESP-IDF v6.1.1 lldesc_t (components/esp_rom/include/
 * esp_rom_lldesc.h, with the masks from esp32c3/rom/lldesc.h): word 0 packs
 * size:12, length:12, offset:5, sosf:1, eof:1, owner:1, then the buffer
 * pointer and the next-descriptor link. The reconstructions read-modify-write
 * word 0 with masks exactly as retail does, so it stays a plain word here
 * rather than the ROM header's bit-fields.
 */
#ifndef PP_LLDESC_H
#define PP_LLDESC_H

#include <stddef.h>
#include <stdint.h>

/* Same values as LLDESC_*_MASK / _SHIFT in esp32c3/rom/lldesc.h. */
#define PP_LLDESC_SIZE_MASK   0x00000fffu
#define PP_LLDESC_LENGTH_MASK 0x00fff000u
#define PP_LLDESC_LENGTH_SHIFT 12
#define PP_LLDESC_SOSF_MASK   0x20000000u
#define PP_LLDESC_EOF_MASK    0x40000000u
#define PP_LLDESC_OWNER_MASK  0x80000000u /* set: owned by the hardware */

struct pp_lldesc {
    uint32_t ctrl;           /* size, length, offset, sosf, eof, owner */
    uint8_t *buf;
    struct pp_lldesc *next;
};

_Static_assert(offsetof(struct pp_lldesc, ctrl) == 0, "ctrl");
_Static_assert(offsetof(struct pp_lldesc, buf) == 4, "buf");
_Static_assert(offsetof(struct pp_lldesc, next) == 8, "next");
_Static_assert(sizeof(struct pp_lldesc) == 12, "lldesc_t is 12 bytes");

#endif
