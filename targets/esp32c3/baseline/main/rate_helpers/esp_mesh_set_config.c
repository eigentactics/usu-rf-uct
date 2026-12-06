/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_is_mesh_started;
extern uint8_t g_is_root_fixed;
extern uint8_t g_is_standalone_sta;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t s_mesh_ext_crypto_config[36];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t g_mesh_self_map_addr[6];
extern uint8_t s_mesh_ie_crypto_plain_key[65];

extern uint32_t esp_mesh_set_router(const void *);
extern uint32_t chm_check_channel_is_valid(uint8_t);
extern uint32_t esp_mesh_channel_enable_jp(void);
extern uint32_t esp_mesh_set_ap_connections(uint8_t);
extern uint32_t esp_mesh_set_non_mesh_connections(uint8_t);
extern uint32_t esp_mesh_get_beacon_interval(void *);
extern uint32_t esp_wifi_set_mode(unsigned);
extern uint32_t esp_wifi_get_mac(unsigned, uint8_t *);
extern uint32_t esp_wifi_get_config(unsigned, void *);
extern uint32_t esp_wifi_set_config(unsigned, const void *);
extern uint32_t esp_wifi_set_non_mesh_connections(uint8_t);
extern void *mesh_malloc(size_t, const char *, unsigned);
extern void mesh_free(void *, const char *, unsigned);
extern void mesh_encrypt_ie_plain_key(const void *, const void *);

/* Keep these as calls to the original external symbols, not built-ins. */
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern size_t call_strnlen(const char *, size_t) __asm__("strnlen");
extern int call_sprintf(char *, const char *, ...) __asm__("sprintf");

/* The word fields accessed below are aligned on the pinned target. */
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint32_t load_word(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static void store_word(uint8_t *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

enum config_log_reason {
    NOT_INITIALIZED,
    NULL_CONFIG,
    INVALID_CHANNEL,
    INVALID_MESH_LIMIT,
    INVALID_NON_MESH_LIMIT,
    INVALID_TOTAL_LIMIT
};

typedef void (*log_writer)(unsigned, const char *, const char *, ...);
typedef uint32_t (*log_timestamp)(void);

static void log_config_error(enum config_log_reason reason, const uint8_t *cfg)
{
    static const char tag[] = "mesh";
    void **osi;
    log_writer write;
    uint32_t timestamp;

    if (g_log_level <= 2)
        return;
    osi = g_osi_funcs_p;
    if (osi == NULL)
        return;
    write = (log_writer)osi[83];
    if (write == NULL)
        return;
    timestamp = ((log_timestamp)osi[85])();

    switch (reason) {
    case NOT_INITIALIZED:
        write(3, tag, "I (%d) %s: mesh is not inited\n", timestamp, tag);
        break;
    case NULL_CONFIG:
        write(3, tag, "I (%d) %s: %s %u null args\n",
              timestamp, tag, "mesh.c", 1522u);
        break;
    case INVALID_CHANNEL:
        write(3, tag, "I (%d) %s: invalid channel:%d\n",
              timestamp, tag, (int)cfg[0]);
        break;
    case INVALID_MESH_LIMIT:
        write(3, tag, "I (%d) %s: invalid set(max:%d), mesh_max_connection:%d\n",
              timestamp, tag, 10, (int)cfg[176]);
        break;
    case INVALID_NON_MESH_LIMIT:
        write(3, tag, "I (%d) %s: invalid set(max:%d), nonmesh_max_connection:%d\n",
              timestamp, tag, 10, (int)cfg[177]);
        break;
    case INVALID_TOTAL_LIMIT:
        write(3, tag,
              "I (%d) %s: invalid set(max:%d), mesh_max_connection:%d, "
              "nonmesh_max_connection:%d\n",
              timestamp, tag, 10, (int)cfg[176], (int)cfg[177]);
        break;
    }
}

/* The disassembly uses a0 as a configuration pointer, not a void parameter. */
uint32_t esp_mesh_set_config(const void *config)
{
    static const char function_name[] = "esp_mesh_set_config";
    const uint8_t *cfg = config;
    uint8_t *ext = g_mesh_ext_cfg;
    uint8_t *ap;
    uint8_t channel, mesh_limit, non_mesh_limit;
    uint32_t result;
    size_t length;

    if (!g_is_mesh_inited) {
        log_config_error(NOT_INITIALIZED, NULL);
        return 0x4002u;
    }
    if (g_is_mesh_started)
        return 0x4006u;
    if (cfg == NULL) {
        log_config_error(NULL_CONFIG, NULL);
        return 0x4008u;
    }

    result = esp_mesh_set_router(cfg + 8);
    if (result != 0 && !g_is_root_fixed)
        return result;

    channel = cfg[0];
    if (channel != 0) {
        if (!chm_check_channel_is_valid(channel)) {
            log_config_error(INVALID_CHANNEL, cfg);
            return 0x4008u;
        }
        if (cfg[0] == 14 && esp_mesh_channel_enable_jp() != 0)
            return 0x4008u;
    }

    mesh_limit = cfg[176];
    ext[5] = cfg[1];
    if ((uint8_t)(mesh_limit - 1) > 9) {
        log_config_error(INVALID_MESH_LIMIT, cfg);
        return 0x4008u;
    }
    non_mesh_limit = cfg[177];
    if (non_mesh_limit > 9) {
        log_config_error(INVALID_NON_MESH_LIMIT, cfg);
        return 0x4008u;
    }
    if ((uint8_t)(mesh_limit + non_mesh_limit - 1) > 9) {
        log_config_error(INVALID_TOTAL_LIMIT, cfg);
        return 0x4008u;
    }

    result = esp_mesh_set_ap_connections(mesh_limit);
    if (result != 0)
        return result;
    result = esp_mesh_set_non_mesh_connections(cfg[177]);
    if (result != 0)
        return result;

    store_word(s_mesh_ext_crypto_config + 32, load_word(cfg + 180));
    ext[4] = cfg[0];
    if (call_memcmp(cfg + 2, ext + 6, 6) != 0)
        call_memcpy(ext + 6, cfg + 2, 6);

    result = esp_wifi_set_mode(3);
    if (result != 0)
        return result;

    (void)esp_wifi_get_mac(0, g_mesh_self_sta_addr);
    (void)esp_wifi_get_mac(1, g_mesh_self_map_addr);

    ap = mesh_malloc(184, function_name, 1590);
    if (ap == NULL)
        return 0x4007u;

    call_memset(ap, 0, 184);
    (void)esp_wifi_get_config(1, ap);
    call_memset(ap, 0, 32);
    call_sprintf((char *)ap, "ESPM_%02X%02X%02X",
                 (unsigned)g_mesh_self_sta_addr[3],
                 (unsigned)g_mesh_self_sta_addr[4],
                 (unsigned)g_mesh_self_sta_addr[5]);
    ap[96] = (uint8_t)call_strnlen((const char *)ap, 32);

    if (load_word(ext + 200) != 0 &&
        call_memcmp(cfg + 112, ap + 32, 64) != 0)
        call_memcpy(ap + 32, cfg + 112, 64);

    ap[97] = cfg[0];
    if (ext[204] & 1u) {
        store_word(ap + 100, load_word(ext + 200));
    } else {
        store_word(ap + 100, 0);
        call_memset(ap + 32, 0, 64);
    }

    store_word(ap + 120, 0);
    ap[105] = ext[180];
    ap[104] = 1;
    (void)esp_mesh_get_beacon_interval(ap + 106);

    result = esp_wifi_set_config(1, ap);
    if (result != 0) {
        mesh_free(ap, function_name, 1622);
        return result;
    }

    if (load_word(ap + 100) != 0) {
        length = call_strnlen((const char *)ap + 32, 64);
        call_memcpy(s_mesh_ie_crypto_plain_key, ap + 32, length);
        length = call_strnlen((const char *)ap + 32, 64);
        s_mesh_ie_crypto_plain_key[length] = 0;
    }

    mesh_encrypt_ie_plain_key(s_mesh_ie_crypto_plain_key, ext + 6);
    mesh_free(ap, function_name, 1646);
    (void)esp_wifi_set_non_mesh_connections(ext[188]);

    if (load_word(ext + 200) != 0)
        call_memcpy(ext + 116, cfg + 112, 64);

    if (g_is_standalone_sta) {
        result = esp_wifi_set_mode(1);
        if (result != 0)
            return result;
    }

    ext[0] = 1;
    return 0;
}
