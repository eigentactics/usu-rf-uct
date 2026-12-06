/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern void **g_osi_funcs_p;

extern void *esp_mesh_create_context(uint32_t, const char *, unsigned);
extern void esp_mesh_free_context(void *, const char *, unsigned);
extern uint32_t esp_mesh_push_to_tx_queue(void **, uint32_t);
extern uint32_t esp_mesh_get_child_num(void);
extern uint32_t is_mesh_child(const void *);
extern uint32_t esp_mesh_match_self(const void *);
extern uint32_t esp_mesh_is_my_group(const void *);
extern uint32_t esp_mesh_delivery_toSelf(void *);

static const char bcast_function[] = "esp_mesh_process_bcast";

static uint32_t bcast_load16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t bcast_load32(const uint8_t *p)
{
    return bcast_load16(p) | (bcast_load16(p + 2) << 16);
}

static void *bcast_payload(const uint8_t *context)
{
    return (void *)(uintptr_t)bcast_load32(context);
}

static void bcast_log(unsigned line)
{
    typedef void (*log_fn)(unsigned, const char *, const char *, ...);
    typedef uint32_t (*timestamp_fn)(void);
    static const char tag[] = "mesh";

    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return;

    log_fn log = (log_fn)osi[83];
    uint32_t timestamp = ((timestamp_fn)osi[85])();

    if (line == 0) {
        log(3, tag, "I (%d) %s: mesh is not started\n",
            (int)timestamp, tag);
    } else {
        log(3, tag, "I (%d) %s: %s %u null args\n",
            (int)timestamp, tag, "mesh_main.c", line);
    }
}

static void bcast_copy_context(uint8_t *dst, const uint8_t *src,
                               int use_dst_length)
{
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    copy(dst + 4, src + 4, 44);
    copy(bcast_payload(dst), bcast_payload(src),
         bcast_load16((use_dst_length ? dst : src) + 4));
}

static void bcast_set_direction(uint8_t *context, uint8_t direction)
{
    void *(*volatile fill)(void *, int, size_t) = memset;

    context[18] = direction;
    fill(context + 6, 255, 6);
}

static uint32_t bcast_enqueue(void **slot)
{
    typedef uint32_t (*queue_arg_fn)(uint32_t);
    queue_arg_fn get_arg = (queue_arg_fn)g_osi_funcs_p[40];
    uint32_t arg = get_arg(bcast_load32((const uint8_t *)*slot + 36));

    return esp_mesh_push_to_tx_queue(slot, arg);
}

uint32_t esp_mesh_process_bcast(void *context, void *unused,
                               uint32_t unused2, uint32_t unused3)
{
    void *copy = NULL;
    uint8_t *packet;
    unsigned direction;
    unsigned create_line = 0;
    unsigned free_line = 0;

    (void)unused;
    (void)unused2;
    (void)unused3;

    if (!g_is_mesh_started) {
        bcast_log(0);
        return 0x4004;
    }
    if (context == NULL) {
        bcast_log(719);
        return 0x4008;
    }

    packet = bcast_payload(context);
    if (packet == NULL) {
        bcast_log(720);
        return 0x4008;
    }

    direction = ((const uint8_t *)context)[18];
    if (direction > 3)
        return 0x4013;

    if (direction == 1) {
        create_line = 747;
        free_line = 757;
    } else if (direction == 0) {
        if (is_mesh_child(packet + 28))
            return 0x4015;
        if (!(bcast_load32((const uint8_t *)context + 40) & 1u) &&
            esp_mesh_match_self(packet + 28))
            return 0x4015;
    } else {
        if (!(bcast_load32((const uint8_t *)context + 40) & 1u))
            return 0x4013;
        create_line = 830;
        free_line = 840;
    }

    if (create_line != 0 && *(const unsigned char *)&g_mesh_is_root == 0) {
        copy = esp_mesh_create_context(
            bcast_load16((const uint8_t *)context + 4),
            bcast_function, create_line);
        if (copy != NULL) {
            bcast_copy_context(copy, context, 0);
            bcast_set_direction(copy, 0);
            if (bcast_enqueue(&copy) != 0)
                esp_mesh_free_context(copy, bcast_function, free_line);
        }
    }

    if (esp_mesh_get_child_num() <= (direction == 1 ? 1u : 0u)) {
        if ((bcast_load32(packet + 18) & UINT32_C(0x08000000)) &&
            !esp_mesh_is_my_group(packet + 22))
            return 0x4015;
        return esp_mesh_delivery_toSelf(context);
    }

    bcast_set_direction(context, 1);
    if (!(bcast_load32(packet + 18) & UINT32_C(0x08000000)) ||
        esp_mesh_is_my_group(packet + 22)) {
        copy = esp_mesh_create_context(
            bcast_load16((const uint8_t *)context + 4),
            bcast_function, 868);
        if (copy != NULL) {
            bcast_copy_context(copy, context, 1);
            if (esp_mesh_delivery_toSelf(copy) != 0)
                esp_mesh_free_context(copy, bcast_function, 875);
        }
    }

    return bcast_enqueue(&context);
}
