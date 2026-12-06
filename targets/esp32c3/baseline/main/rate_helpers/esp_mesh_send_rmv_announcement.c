/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_rmv_opt[77];

extern uint32_t esp_mesh_send_mgmt(const void *destination, uint32_t type,
                                  void *announcement, int32_t selector,
                                  uint32_t flags);
extern void mesh_free(void *ptr, const char *function, int line);

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned level, const char *tag,
                            const char *format, ...);

static const char mesh_tag[] = "mesh";
static const char source_file[] = "mesh_parent.c";
static const char function_name[] = "esp_mesh_send_rmv_announcement";
static const char null_format[] = "I (%d) %s: %s %u null args\n";
static const char warning_format[] = "W (%d) %s: [%s,%d] err:0x%x\n";
static const char error_format[] = "E (%d) %s: [%s,%d] pandora\n\n";

static uint32_t load_packed_pointer(const uint8_t *p)
{
    return (uint32_t)p[3] |
           ((uint32_t)p[4] << 8) |
           ((uint32_t)p[5] << 16) |
           ((uint32_t)p[6] << 24);
}

static void log_announcement(unsigned level, const char *format, int line,
                             uint32_t status)
{
    void **ops = g_osi_funcs_p;
    if (ops == 0)
        return;

    mesh_log_fn log = (mesh_log_fn)ops[332 / 4];
    if (log == 0)
        return;

    mesh_timestamp_fn timestamp = (mesh_timestamp_fn)ops[340 / 4];
    uint32_t now = timestamp();

    if (level == 2)
        log(level, mesh_tag, format, (int)now, mesh_tag, source_file, line,
            (unsigned)status);
    else if (level == 3)
        log(level, mesh_tag, format, (int)now, mesh_tag, source_file,
            (unsigned)line);
    else
        log(level, mesh_tag, format, (int)now, mesh_tag, source_file, line);
}

static uint32_t rmv_announcement_impl(uint32_t index, uint32_t address,
                                     uint32_t incoming_a2)
    __asm__("rmv_announcement_impl") __attribute__((used, noinline));

static uint32_t rmv_announcement_impl(uint32_t index, uint32_t address,
                                     uint32_t incoming_a2)
{
    uint8_t *announcement = (uint8_t *)(uintptr_t)address;
    int invalid_line;

    if (address == 0)
        invalid_line = 0xba0;
    else if (load_packed_pointer(announcement) == 0)
        invalid_line = 0xba1;
    else if (incoming_a2 == 0)
        invalid_line = 0xba2;
    else {
        int32_t selector = (int32_t)(index & 0xffu);
        if (selector >= 128)
            selector -= 256;

        uint32_t status = esp_mesh_send_mgmt(0, 8, announcement, selector, 0);
        if (status == 0)
            return 0;

        uint8_t *slot = (uint8_t *)((uintptr_t)g_mesh_rmv_opt + index * 7u);
        mesh_free((void *)(uintptr_t)load_packed_pointer(slot),
                  function_name, 0xbaf);

        volatile uint8_t *bytes = slot;
        bytes[3] = 0;
        bytes[4] = 0;
        bytes[5] = 0;
        bytes[6] = 0;

        if (status != 0x400b && status != 0x400d && status != 0x4004) {
            log_announcement(2, warning_format, 0xbb4, status);
            log_announcement(1, error_format, 0xbb5, 0);
        }
        return status;
    }

    if (g_log_level > 2)
        log_announcement(3, null_format, invalid_line, 0);
    return 0x4008;
}

/* The original reads entry register a2 despite the two-argument prototype.
 * Tail-jump before a compiler-generated prologue can clobber it. */
__attribute__((naked))
uint32_t esp_mesh_send_rmv_announcement(uint32_t index, uint32_t address)
{
    __asm__("tail rmv_announcement_impl");
}
