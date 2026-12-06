/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t g_mesh_manual_nwk[8];
extern uint32_t g_mesh_is_root;
extern uint8_t s_is_parent_set;
extern uint8_t g_is_root_fixed;
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t g_mesh_ie[58];

extern void *mesh_malloc(size_t size, const char *func, unsigned line);
extern void mesh_free(void *ptr, const char *func, unsigned line);
extern int esp_wifi_set_config(int interface, void *config);
extern void mesh_set_root_candidate_ie(const void *addr, int rssi,
                                       int layer, int index);
extern void mesh_refresh_ie(void)
    __asm__("esp_mesh_set_ie.constprop.0.isra.0");

/* Keep the explicit call to the external memset symbol. */
extern void *mesh_config_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t (*osi_query_fn)(void);
typedef void (*osi_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t esp_mesh_clear_parent_part_0(void)
    __asm__("esp_mesh_clear_parent.part.0");

uint32_t esp_mesh_clear_parent_part_0(void)
{
    static const char func[] = "esp_mesh_clear_parent";
    void *config = mesh_malloc(184, func, 7960);

    if (config == NULL) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            osi_log_fn log = (osi_log_fn)osi[332 / 4];
            if (log != NULL) {
                uint32_t timestamp = ((osi_query_fn)osi[340 / 4])();
                uint32_t heap = ((osi_query_fn)g_osi_funcs_p[184 / 4])();

                log(1, "mesh",
                    "E (%d) %s: [%s,%d] malloc wifi_config(size:%d)fail, heap:%d\n",
                    (int32_t)timestamp, "mesh", "mesh_parent.c", 7962, 184,
                    (int32_t)heap);
            }
        }
        return UINT32_MAX;
    }

    mesh_config_memset(config, 0, 184);
    if (*(const alias_u32 *)(const void *)g_mesh_manual_nwk != 1)
        *(volatile uint8_t *)(void *)&g_mesh_is_root = 0;

    (void)esp_wifi_set_config(0, config);
    s_is_parent_set = 0;
    mesh_free(config, func, 7973);

    if (g_is_root_fixed == 0) {
        *(volatile alias_u32 *)(void *)(s_mesh_rcandidate + 4) = 0;
        *(volatile alias_u32 *)(void *)s_mesh_rcandidate = 0;
        *(volatile alias_u16 *)(void *)(s_mesh_rcandidate + 8) = 0;
        ((volatile uint8_t *)s_mesh_rcandidate)[6] = 0x88;

        mesh_set_root_candidate_ie(NULL, 0, 0, 0);
        mesh_set_root_candidate_ie(NULL, 0, 0, 1);

        volatile uint8_t *ie = g_mesh_ie;
        ie[46] = 0;
        ie[47] = 0;
        ie[48] = 0;
        ie[49] = 0;
        ie[45] = 0;
    }

    mesh_refresh_ie();
    return 0;
}
