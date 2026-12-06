/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t ecc_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

/* Keep these as external calls even when compiler builtins are enabled. */
extern void *ecc_memset(void *, int, size_t) __asm__("memset");

typedef struct {
    uint16_t limbs[17];
    uint16_t padding;
    uint32_t extra[2];
} ecc_coordinate;

_Static_assert(offsetof(ecc_coordinate, extra) == 36, "coordinate layout");
_Static_assert(sizeof(ecc_coordinate) == 44, "coordinate size");

#define MODULE_SLOT(offset, type) \
    ((type)r_modules_funcs_p[(offset) / 4u])

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

uint32_t r_ecc_multiplication_event_handler(void)
{
    uint8_t *job;
    uint32_t result;

    MODULE_SLOT(236, void (*)(uint32_t))(1);
    job = MODULE_SLOT(64, uint8_t *(*)(void *))(ecc_env);

    if (job == NULL) {
        result = ((uint32_t (*)(uint32_t, const char *, uint32_t))
                  r_plf_funcs_p[2])(0, "ecc_p256.c", 0x857);
    } else if (load_le32(job + 4) != 0) {
        MODULE_SLOT(900, void (*)(void *))(job);
        result = MODULE_SLOT(68, uint32_t (*)(void *, void *))(ecc_env, job);
    } else {
        uint32_t destination = load_le16(job + 318);

        result = (uint32_t)(uintptr_t)job;
        if (destination != 255) {
            ecc_coordinate x, y;
            uint8_t *message;
            uint32_t auxiliary;

            message = MODULE_SLOT(200, uint8_t *(*)(uint32_t, uint32_t,
                                                   uint32_t, uint32_t))(
                load_le16(job + 316), destination, 255, 64);

            ecc_memset(x.limbs, 0, 34);
            x.extra[0] = 0;
            x.extra[1] = 0;
            ecc_memset(y.limbs, 0, 34);
            y.extra[0] = 0;
            y.extra[1] = 0;

            MODULE_SLOT(912, void (*)(void *, ecc_coordinate *,
                                      ecc_coordinate *))(job + 8, &x, &y);

            auxiliary = load_le32(job + 328);
            if (auxiliary != 0)
                MODULE_SLOT(272, void (*)(void *))((void *)(uintptr_t)auxiliary);
            MODULE_SLOT(272, void (*)(void *))(job);

            for (unsigned i = 0; i < 16; ++i) {
                uint16_t limb = x.limbs[i + 1];
                unsigned offset = 30 - 2 * i;
                message[offset + 1] = (uint8_t)(limb >> 8);
                message[offset] = (uint8_t)limb;
            }
            for (unsigned i = 0; i < 16; ++i) {
                uint16_t limb = y.limbs[i + 1];
                unsigned offset = 62 - 2 * i;
                message[offset + 1] = (uint8_t)(limb >> 8);
                message[offset] = (uint8_t)limb;
            }

            result = MODULE_SLOT(224, uint32_t (*)(void *))(message);
        }
    }

    if (load_le32(ecc_env) != 0)
        return MODULE_SLOT(264, uint32_t (*)(uint32_t))(1);
    return result;
}
