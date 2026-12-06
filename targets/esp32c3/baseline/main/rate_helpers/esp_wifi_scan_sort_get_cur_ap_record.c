/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern void **s_mesh_sort_bss;
extern uint16_t s_mesh_sort_num;
extern uint16_t s_mesh_fetch_num;

extern int wifi_init_completed(void);
extern void free_bss_info(void *);

typedef void (*osi_action_t)(void *);

static void *load_pointer(const unsigned char *src)
{
    void *value;
    __builtin_memcpy(&value, src, sizeof value);
    return value;
}

static void store_word(unsigned char *dst, uint32_t value)
{
    __builtin_memcpy(dst, &value, sizeof value);
}

int esp_wifi_scan_sort_get_cur_ap_record(uint32_t type, void *record, void *extra)
{
    if (!wifi_init_completed())
        return 0x3001;
    if (g_ic[489] <= 1)
        return 0x3002;
    if (record == NULL)
        return 258;

    ((osi_action_t)g_osi_funcs_p[84 / 4])(g_wifi_global_lock);

    void **table = s_mesh_sort_bss;
    int result = -1;

    if (table == NULL) {
        s_mesh_sort_num = 0;
    } else {
        void **slot = &table[s_mesh_fetch_num];
        const unsigned char *bss = *slot;

        if (bss != NULL) {
            unsigned char *out = record;
            unsigned char *aux = extra;
            void *(*volatile clear_bytes)(void *, int, size_t) = memset;
            void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

            clear_bytes(out, 0, 92);
            copy_bytes(out + 6, bss + 10, bss[42]);
            copy_bytes(out, bss + 4, 6);
            out[39] = bss[43];
            store_word(out + 40, bss[44]);
            out[44] = bss[45];
            store_word(out + 48, bss[46]);

            if (aux != NULL) {
                switch (type) {
                case 1:
                case 9:
                case 16:
                case 24: {
                    const void *first = load_pointer(bss + 52);
                    if (first != NULL) {
                        size_t size = (type == 1 || type == 9) ? 58 : 62;
                        copy_bytes(aux, first, size);
                        if (type == 9 || type == 24) {
                            const void *second = load_pointer(bss + 56);
                            if (second != NULL)
                                copy_bytes(aux + size, second, 13);
                        }
                    }
                    break;
                }
                case 8: {
                    const void *second = load_pointer(bss + 56);
                    if (second != NULL)
                        copy_bytes(aux, second, 13);
                    break;
                }
                default:
                    break;
                }
            }

            free_bss_info(*slot);

            uint16_t next = (uint16_t)(s_mesh_fetch_num + 1u);
            uint16_t count = s_mesh_sort_num;
            s_mesh_fetch_num = next;
            if (next >= count) {
                void **finished_table = s_mesh_sort_bss;
                osi_action_t release = (osi_action_t)g_osi_funcs_p[176 / 4];
                s_mesh_fetch_num = 0;
                s_mesh_sort_num = 0;
                release(finished_table);
                s_mesh_sort_bss = NULL;
            }

            result = 0;
        }
    }

    ((osi_action_t)g_osi_funcs_p[88 / 4])(g_wifi_global_lock);
    return result;
}
