/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;

extern void wifi_disconnect_process(unsigned);
extern void wifi_get_macaddr(unsigned, uint8_t *);
extern void ieee80211_vnd_mesh_update_beacon(unsigned);

/* Use non-builtin identifiers to retain the original external calls. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *mesh_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*lock_fn)(void *);

static inline uint8_t *load_appie(void)
{
    uint8_t *p;
    __builtin_memcpy(&p, __builtin_assume_aligned(esp_mesh_appie, 4), sizeof p);
    return p;
}

static inline unsigned load_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

uint32_t ieee80211_vnd_mesh_quick_set(void *arg0, void *arg1,
                                    void *arg2, void *arg3)
{
    uint8_t *ie = arg0;
    uint8_t *appie;
    uint8_t mac[6] = {0};

    (void)arg2;
    (void)arg3;

    if (ie == NULL)
        return 258;

    appie = load_appie();
    if (appie == NULL)
        return 258;

    if (mesh_memcmp(appie + 10, ie + 8, 6) != 0 && ie[7] != 1)
        wifi_disconnect_process(0);

    if (ie[7] != 1) {
        unsigned saved = load_le16(appie + 22);
        if (saved != 0 && saved != load_le16(ie + 20)) {
            ie[20] = (uint8_t)saved;
            ie[21] = (uint8_t)(saved >> 8);
        }
    }

    wifi_get_macaddr(1, mac);

    if (mesh_memcmp(ie + 31, mac, 6) != 0 || ie[7] != 0) {
        uint8_t value = appie[39];
        if (value != 0x88)
            ie[37] = value;
    }

    if (mesh_memcmp(ie + 38, mac, 6) != 0) {
        uint8_t value = appie[46];
        if (value != 0x88)
            ie[44] = value;
    }

    ie[30] = (uint8_t)((ie[30] & 0xfeu) | (appie[32] & 1u));
    mesh_memcpy(ie + 51, appie + 53, 6);

    {
        int saved = (int8_t)appie[31];
        int current = (int8_t)ie[29];

        if (saved != current && saved != -120 && current != -120) {
            if (saved != 0)
                current = (13 * saved + 3 * current) / 16;
            appie[31] = (uint8_t)current;
            ie[29] = (uint8_t)current;
        }
    }

    ((lock_fn)g_osi_funcs_p[21])(g_wifi_global_lock);

    appie = load_appie();
    mesh_memcpy(appie + 9, ie + 7, 51);
    if (g_mesh_topology != 0 && arg1 != NULL)
        mesh_memcpy(appie + 60, arg1, 4);

    ieee80211_vnd_mesh_update_beacon(0);
    ((lock_fn)g_osi_funcs_p[22])(g_wifi_global_lock);

    return 0;
}
