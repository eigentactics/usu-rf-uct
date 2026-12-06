/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*nvds_read_fn)(uint32_t offset, uint32_t length, uint8_t *dst);
typedef uint32_t (*nvds_write_fn)(uint32_t offset, uint32_t length,
                                  const uint8_t *src);

struct nvds_io {
    nvds_read_fn read;
    nvds_write_fn write;
};

struct nvds_walk_state {
    uint8_t header[4];
    uint32_t next;
};

_Static_assert(offsetof(struct nvds_io, write) == 4, "RV32 callback layout");
_Static_assert(offsetof(struct nvds_walk_state, next) == 4, "RV32 walk layout");

/*
 * These relocations name object-local data. When this translation unit is
 * linked separately, expose .LANCHOR0 and .LC0 from nvds.o under these names.
 */
extern struct nvds_io nvds_io_slots __asm__("w59_nvds_LANCHOR0");
extern const char nvds_assert_file[] __asm__("w59_nvds_LC0");

extern uint32_t r_nvds_walk_tag(uint32_t offset, uint8_t *header,
                                uint32_t *next);
extern void r_nvds_init_memory(void);
extern void r_assert_err(const char *condition, const char *file, int line);

/* Use a distinct C identifier so the three-byte copy remains an external call. */
extern void *nvds_copy_header(void *dst, const void *src, size_t length)
    __asm__("memcpy");

uint32_t r_nvds_purge(uint32_t capacity, uint8_t *buffer)
{
    struct nvds_walk_state state;
    uint8_t *out = buffer;
    uint32_t used = 0;

    state.next = 4;
    for (;;) {
        uint32_t offset = state.next;

        if (r_nvds_walk_tag(offset, state.header, &state.next) != 0)
            break;
        if ((state.header[1] & 5u) != 4u)
            continue;

        used += 3u + state.header[2];
        if (used > capacity)
            r_assert_err(NULL, nvds_assert_file, 524);

        nvds_copy_header(out, state.header, 3);
        nvds_read_fn read = nvds_io_slots.read;
        out += 3;
        read(offset + 3u, state.header[2], out);
        out += state.header[2];
    }

    r_nvds_init_memory();
    return nvds_io_slots.write(4u, used, buffer);
}
