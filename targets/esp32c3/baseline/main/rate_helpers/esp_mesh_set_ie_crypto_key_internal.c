/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_ie_crypto_key_set_progress(void *);
extern int ieee80211_ioctl(void *);

int esp_mesh_set_ie_crypto_key_internal(const void *key, uint32_t key_len)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    if (key == NULL)
        return 0x102;

    typedef void *(*zalloc_fn)(size_t);
    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / 4];
    uint8_t *cmd = zalloc(24);
    if (cmd == NULL)
        return 0x101;

    const uint16_t zero = 0;
    int (*handler)(void *) = wifi_mesh_ie_crypto_key_set_progress;

    cmd[0] = 58;
    memcpy(cmd + 8, &zero, sizeof zero);
    cmd[10] = (uint8_t)key_len;
    memcpy(cmd + 12, &key, sizeof key);
    memcpy(cmd + 4, &handler, sizeof handler);

    return ieee80211_ioctl(cmd);
}
