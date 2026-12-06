/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_ap_list_find(uint32_t, uint32_t, uint32_t);
extern void *mesh_malloc(size_t, const char *, unsigned);
extern void mesh_free(void *, const char *, unsigned);

/* Use the external symbols without allowing builtin expansion. */
extern void *enqueue_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *enqueue_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*timestamp_fn)(void);
typedef void (*log_fn)(unsigned, const char *, const char *, ...);

static uint32_t load_word(const unsigned char *p)
{
    return *(const volatile alias_u32 *)(const void *)p;
}

static void store_word(unsigned char *p, uint32_t value)
{
    *(volatile alias_u32 *)(void *)p = value;
}

/* The disassembly consumes both a0 and a1 at entry, despite the
   supplied one-parameter prototype. Expose both RV32 ABI arguments. */
uint32_t esp_mesh_ap_enqueue(uint32_t list_addr, uint32_t record_addr)
{
    static const char function_name[] = "esp_mesh_ap_enqueue";
    static const char log_strings[] =
        "mesh_common.c\0\0\0"
        "mesh\0\0\0\0"
        "I (%d) %s: %s %u null args\n";

    if (list_addr == 0 || record_addr == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                log_fn log = (log_fn)osi[83];
                if (log != NULL) {
                    uint32_t stamp = ((timestamp_fn)osi[85])();
                    log(3, log_strings + 16, log_strings + 24, stamp,
                        log_strings + 16, log_strings,
                        list_addr == 0 ? 250u : 251u);
                }
            }
        }
        return 0x4008u;
    }

    if (esp_mesh_ap_list_find(list_addr, record_addr, 0) != 0)
        return 0;

    unsigned char *node = mesh_malloc(116, function_name, 264);
    if (node == NULL)
        return 0;

    enqueue_memset(node, 0, 116);

    const unsigned char *record = (const unsigned char *)(uintptr_t)record_addr;
    unsigned char *mesh_ie = NULL;
    unsigned char *other_ie = NULL;

    if (load_word(record + 92) != 0) {
        mesh_ie = mesh_malloc(58, function_name, 269);
        if (mesh_ie == NULL) {
            mesh_free(node, function_name, 271);
            return 0;
        }
    }

    if (load_word(record + 96) != 0) {
        other_ie = mesh_malloc(13, function_name, 277);
        if (other_ie == NULL) {
            mesh_free(mesh_ie, function_name, 279);
            mesh_free(node, function_name, 280);
            return 0;
        }
    }

    enqueue_memcpy(node, record, 108);
    store_word(node + 104, load_word(record + 104));

    if (mesh_ie != NULL) {
        enqueue_memcpy(mesh_ie,
                       (const void *)(uintptr_t)load_word(record + 92), 58);
        store_word(node + 92, (uint32_t)(uintptr_t)mesh_ie);
        if ((mesh_ie[30] & 8u) != 0 && mesh_ie[7] != 0)
            node[108] = 1;
    }

    if (other_ie != NULL) {
        enqueue_memcpy(other_ie,
                       (const void *)(uintptr_t)load_word(record + 96), 13);
        store_word(node + 96, (uint32_t)(uintptr_t)other_ie);
    }

    unsigned char *list = (unsigned char *)(uintptr_t)list_addr;
    store_word(node + 112, load_word(list));
    unsigned char count = ((volatile unsigned char *)list)[4];
    store_word(list, (uint32_t)(uintptr_t)node);
    ((volatile unsigned char *)list)[4] = (unsigned char)(count + 1u);
    return 0;
}
