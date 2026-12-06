/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern int32_t esp_mesh_set_router_bssid(const uint8_t *bssid);

/* Keep these as external calls even when compiling with builtins enabled. */
extern int router_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *router_memcpy(void *, const void *, size_t)
    __asm__("memcpy");
extern void *router_memset(void *, int, size_t)
    __asm__("memset");
extern size_t router_strnlen(const char *, size_t)
    __asm__("strnlen");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static mesh_log_fn router_logger(void ***table_out)
{
    if (g_log_level <= 2)
        return NULL;

    void **table = g_osi_funcs_p;
    if (table == NULL || table[83] == NULL)
        return NULL;

    *table_out = table;
    return (mesh_log_fn)table[83];
}

uint32_t mesh_set_router(uint32_t addr)
{
    static const char tag[] = "mesh";
    const uint8_t *router = (const uint8_t *)(uintptr_t)addr;
    void **osi;

    if (addr == 0) {
        mesh_log_fn log = router_logger(&osi);
        if (log != NULL) {
            int timestamp = (int)((mesh_timestamp_fn)osi[85])();
            log(3, tag, "I (%d) %s: %s %u null args\n",
                timestamp, tag, "mesh_io.c", 269u);
        }
        return UINT32_C(0x4008);
    }

    g_mesh_ext_cfg[196] |= 2u;

    const uint8_t *bssid = router + 33;
    unsigned ssid_len = router[32];
    if ((ssid_len == 0 || ssid_len > 32) &&
        router_memcmp(bssid, MESH_ZERO_ADDR, 6) == 0) {
        mesh_log_fn log = router_logger(&osi);
        if (log != NULL) {
            int timestamp = (int)((mesh_timestamp_fn)osi[85])();
            log(3, tag,
                "I (%d) %s: [CONFIG]invalid router settings, "
                "ssid_len:%d, ssid:%s, bssid:%02x:%02x:%02x:%02x:%02x:%02x\n",
                timestamp, tag, (int)router[32], (const char *)router,
                (unsigned)bssid[0], (unsigned)bssid[1], (unsigned)bssid[2],
                (unsigned)bssid[3], (unsigned)bssid[4], (unsigned)bssid[5]);
        }
        return UINT32_C(0x4008);
    }

    const char *password = (const char *)(router + 39);
    size_t password_len = router_strnlen(password, 64);
    if (password_len != 0 && password_len < 8) {
        mesh_log_fn log = router_logger(&osi);
        if (log != NULL) {
            int timestamp = (int)((mesh_timestamp_fn)osi[85])();
            int logged_len = (int)router_strnlen(password, 64);
            log(3, tag,
                "I (%d) %s: [CONFIG]invalid router password, "
                "len:%d, password:%s\n",
                timestamp, tag, logged_len, password);
        }
        return UINT32_C(0x4008);
    }

    uint8_t *saved_router = g_mesh_ext_cfg + 12;
    if (router_memcmp(router, saved_router, 104) != 0) {
        router_memcpy(saved_router, router, 104);
        router_memset(saved_router, 0, 32);
        router_memcpy(saved_router, router, router[32]);
    }

    unsigned has_bssid = 0;
    if (router_memcmp(bssid, MESH_ZERO_ADDR, 6) != 0) {
        uint8_t *saved_bssid = g_mesh_ext_cfg + 190;
        router_memcpy(saved_bssid, bssid, 6);
        (void)esp_mesh_set_router_bssid(saved_bssid);
        has_bssid = 1;
    }

    g_mesh_ext_cfg[196] =
        (uint8_t)((g_mesh_ext_cfg[196] & 0xfcu) | has_bssid);
    return 0;
}
