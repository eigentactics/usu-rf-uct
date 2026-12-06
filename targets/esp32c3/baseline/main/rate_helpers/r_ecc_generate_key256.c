/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern uint8_t ecc_env[];

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static inline uint16_t get16(const void *p)
{
    return *(const u16_alias *)p;
}

static inline uint32_t get32(const void *p)
{
    return *(const u32_alias *)p;
}

static inline void put16(void *p, uint16_t v)
{
    *(u16_alias *)p = v;
}

static inline void put32(void *p, uint32_t v)
{
    *(u32_alias *)p = v;
}

/* Keep the archive's libc calls even when their sizes are constant. */
static inline void call_copy(void *dst, const void *src, size_t n)
{
    void *(*volatile fn)(void *, const void *, size_t) = memcpy;
    (void)fn(dst, src, n);
}

static inline void call_zero(void *dst, size_t n)
{
    void *(*volatile fn)(void *, int, size_t) = memset;
    (void)fn(dst, 0, n);
}

static uint32_t limb_count(const uint8_t *p)
{
    for (uint32_t i = 1; i != 17; ++i) {
        if (get16(p + 2 * i) != 0)
            return 17 - i;
    }
    return 0;
}

static uint32_t generate_body(uint32_t mode, uint32_t scalar_addr,
                              void *x_bytes, uint32_t y_addr,
                              void *tag0, uint32_t tag1, uint8_t *frame)
    __asm__("r_ecc_generate_key256_c_body")
    __attribute__((__used__, __noinline__, __noclone__));

static uint32_t generate_body(uint32_t mode, uint32_t scalar_addr,
                              void *x_bytes, uint32_t y_addr,
                              void *tag0, uint32_t tag1, uint8_t *frame)
{
    typedef uint32_t (*validate_fn)(const void *, const void *);
    typedef void *(*allocate_fn)(uint32_t, uint32_t);
    typedef void (*enqueue_fn)(void *, void *);
    typedef void (*event_fn)(uint32_t);

    const uint8_t *scalar_bytes = (const uint8_t *)(uintptr_t)scalar_addr;
    const uint8_t *xb = x_bytes;
    const uint8_t *yb = (const uint8_t *)(uintptr_t)y_addr;
    uint8_t *scalar = frame + 28;
    uint8_t *scratch = frame + 72;
    uint8_t *x = frame + 116;
    uint8_t *y = frame + 160;
    uint8_t *tx = frame + 204;
    uint8_t *ty = frame + 248;
    uint8_t *tz = frame + 292;

    put16(scalar, 0);
    put16(x, 0);
    put16(y, 0);
    for (unsigned i = 0; i != 16; ++i) {
        unsigned j = 31 - 2 * i;
        unsigned off = 2 + 2 * i;
        put16(scalar + off, (uint16_t)((scalar_bytes[j] << 8) | scalar_bytes[j - 1]));
        put16(x + off, (uint16_t)((xb[j] << 8) | xb[j - 1]));
        put16(y + off, (uint16_t)((yb[j] << 8) | yb[j - 1]));
    }

    uint32_t scalar_count = limb_count(scalar);
    put32(scalar + 36, scalar_count);
    put32(x + 36, limb_count(x));
    put32(y + 36, limb_count(y));
    put32(x + 40, 0);
    put32(y + 40, 0);

    if (((validate_fn)r_modules_funcs_p[892 / 4])(x, y) == 0)
        return 18;

    uint8_t *job = ((allocate_fn)r_modules_funcs_p[288 / 4])(332, 3);
    put16(job + 318, (uint16_t)tag1);
    put32(job + 328, 0);
    job[324] = (uint8_t)mode;
    put16(job + 316, (uint16_t)(uintptr_t)tag0);

    call_zero(scratch, 32);
    put16(scratch + 32, 1);
    call_copy(tx, x, 34);
    uint32_t x_count = get32(x + 36);
    uint32_t x_flag = get32(x + 40);
    put32(tx + 36, x_count);
    put32(frame + 12, x_count);
    put32(tx + 40, x_flag);

    call_copy(ty, y, 34);
    uint32_t y_count = get32(y + 36);
    uint32_t y_flag = get32(y + 40);
    put32(ty + 36, y_count);
    put32(ty + 40, y_flag);

    call_copy(tz, scratch, 34);
    put32(tz + 36, 1);
    put32(tz + 40, 0);

    call_copy(job + 140, tx, 34);
    put32(job + 180, x_flag);
    put32(job + 176, get32(frame + 12));
    call_copy(job + 184, ty, 34);
    put32(job + 220, y_count);
    put32(job + 224, y_flag);
    call_copy(job + 228, tz, 34);
    put32(job + 264, 1);
    put32(job + 268, 0);

    call_copy(job + 272, scalar, 34);
    /* The original copies this stack word without initializing it. */
    put32(job + 312, *(const volatile u32_alias *)(frame + 68));
    put32(job + 308, scalar_count);

    call_zero(scratch, 34);
    call_copy(job + 8, scratch, 34);
    put32(job + 44, 1);
    put32(job + 48, 0);
    put16(scratch + 32, 1);
    call_copy(job + 52, scratch, 34);
    put32(job + 88, 1);
    put32(job + 92, 0);
    put16(scratch + 32, 0);
    call_copy(job + 96, scratch, 34);

    put32(job + 320, UINT32_C(0x003f0000));
    put32(job + 132, 1);
    put32(job + 136, 0);
    put32(job + 4, 17);

    if (mode == 2) {
        uint8_t *table = ((allocate_fn)r_modules_funcs_p[288 / 4])(1980, 3);
        put32(job + 328, (uint32_t)(uintptr_t)table);

        call_copy(table, job + 140, 34);
        put32(table + 36, get32(job + 176));
        put32(table + 40, get32(job + 180));
        call_copy(table + 44, job + 184, 34);
        put32(table + 80, get32(job + 220));
        put32(table + 84, get32(job + 224));
        call_copy(table + 88, job + 228, 34);
        put32(table + 124, get32(job + 264));
        put32(table + 128, get32(job + 268));

        job[324] = 3;
        put16(job + 322, 0);
    }

    ((enqueue_fn)r_modules_funcs_p[68 / 4])(ecc_env, job);
    ((event_fn)r_modules_funcs_p[264 / 4])(1);
    return 0;
}

/* Keep the original frame offsets, including the untouched word at sp+68. */
__attribute__((__naked__))
uint32_t r_ecc_generate_key256(uint32_t mode, uint32_t scalar_addr,
                              void *x_bytes, uint32_t y_addr,
                              void *tag0, uint32_t tag1)
{
    __asm__(
        "addi sp, sp, -400\n\t"
        "sw ra, 396(sp)\n\t"
        "mv a6, sp\n\t"
        "call r_ecc_generate_key256_c_body\n\t"
        "lw ra, 396(sp)\n\t"
        "addi sp, sp, 400\n\t"
        "ret\n\t"
    );
}
