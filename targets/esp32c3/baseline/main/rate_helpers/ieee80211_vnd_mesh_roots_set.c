/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t esp_mesh_appie[64];
extern uint16_t g_mesh_max_layer;
extern void **g_osi_funcs_p;

extern uint32_t _mesh_roots_process_stop(void *);
extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);
extern void *_wifi_vnd_ext_mesh_roots_malloc(uint32_t, uint32_t);
extern void _wifi_vnd_ext_mesh_roots_free(uint32_t);
extern const char *roots_type2str(uint32_t);
extern void _mesh_roots_process_announce(uint32_t);
extern void _mesh_reset_window_open_time(uint32_t, uint32_t, uint32_t);
extern void _mesh_roots_process_yield(uint32_t, uint32_t);
extern void _mesh_roots_process_gone(uint32_t, uint32_t, uint32_t);
extern void _mesh_roots_process_conflict_table(uint32_t);
extern void ieee80211_vnd_mesh_update_beacon(uint32_t);
extern int mesh_is_new_found_conflict_root(void *, int32_t *, uint32_t,
                                           const char *);
extern void esp_mesh_update_conflict_root(void *, int32_t, uint32_t,
                                          const char *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Keep the library calls explicit, including the copies after comparisons. */
extern void *roots_copy(void *, const void *, size_t) __asm__("memcpy");
extern int roots_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t roots_word __attribute__((__may_alias__));
typedef uint32_t (*osi_query_fn)(void);
typedef void (*osi_log_fn)(unsigned, const char *, const char *, uint32_t, ...);

static inline uint8_t *load_pointer(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)*(const roots_word *)p;
}

static inline void store_pointer(uint8_t *p, const void *value)
{
    *(roots_word *)p = (uint32_t)(uintptr_t)value;
}

static inline uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_quick.c";
static const char mismatch_format[] = "E (%d) %s: [%s,%d] pandora\n\n";
static const char recv_yield[] = "recv yield";

static void log_count_mismatch(uint32_t line)
{
    void **osi = g_osi_funcs_p;
    if (osi != NULL && osi[83] != NULL) {
        osi_log_fn log = (osi_log_fn)osi[83];
        uint32_t timestamp = ((osi_query_fn)osi[85])();
        log(1, mesh_tag, mismatch_format, timestamp, mesh_tag, mesh_file, line);
    }
}

static void log_append_failure(uint32_t type, uint32_t bytes)
{
    void **osi = g_osi_funcs_p;
    if (osi != NULL && osi[83] != NULL) {
        osi_log_fn log = (osi_log_fn)osi[83];
        uint32_t timestamp = ((osi_query_fn)osi[85])();
        const char *type_name = roots_type2str(type);
        uint32_t heap = ((osi_query_fn)g_osi_funcs_p[46])();

        log(1, mesh_tag,
            "E (%d) %s: [%s,%d] <alloc>fail to malloc new_mroots for %s, size:%d, heap:%d\n",
            timestamp, mesh_tag, mesh_file, 1645, type_name, bytes, heap);
    }
}

uint32_t ieee80211_vnd_mesh_roots_set(void *type_arg, void *roots_arg,
                                      uint32_t count, uint32_t unused)
{
    uint32_t type = (uint32_t)(uintptr_t)type_arg;
    uint8_t *incoming = roots_arg;
    uint8_t *table = wifi_vnd_ext_mesh_roots;
    (void)unused;

    if (type > 4 || count == 0)
        return UINT32_MAX;
    if (type == 4)
        return _mesh_roots_process_stop(roots_arg);

    _Alignas(4) uint8_t local_addr[6] = {0};
    uint8_t *slot = table + 8 * type;
    uint32_t old_count = slot[1];
    uint8_t *old_roots = load_pointer(slot + 4);

    /* Retail rejects a slot already holding more than four roots (bltu 4, old). */
    if (old_count > 4)
        return UINT32_MAX;

    int32_t capped_count = (int32_t)count;
    if (capped_count > 5)
        capped_count = 5;

    slot[0] = (uint8_t)((slot[0] & 1u) | (type << 1));
    ieee80211_mesh_quick_get(
        (const void *)((uintptr_t)load_pointer(esp_mesh_appie) + 2u),
        15, local_addr);

    if (old_count == 0) {
        if (type == 0 && count == 1 &&
            roots_compare(incoming + 4, local_addr, 6) == 0)
            return 0;

        uint8_t new_count = (uint8_t)capped_count;
        uint32_t bytes = (uint8_t)(12u * new_count);
        uint8_t *new_roots = _wifi_vnd_ext_mesh_roots_malloc(type, bytes);
        store_pointer(slot + 4, new_roots);
        if (new_roots != NULL) {
            roots_copy(new_roots, incoming, bytes);
            slot[1] = new_count;
        }
    } else if (type == 1) {
        if (old_count != 2 || count != old_count) {
            wifi_log(1, 0x200000, 2,
                     "%d<error>%s mcount:%d != 2, roots_count:%d",
                     1559, "yield", (int)old_count, capped_count);
            log_count_mismatch(1563);
            return 0;
        }

        roots_copy(old_roots, incoming, 24);
        if (roots_compare(incoming + 4, old_roots + 4, 6) == 0 &&
            roots_compare(incoming + 16, old_roots + 16, 6) == 0) {
            if (load_le16(incoming) >= load_le16(old_roots)) {
                roots_copy(old_roots, incoming, 12);
                roots_copy(old_roots + 12, incoming + 12, 12);
            }
        } else {
            roots_copy(load_pointer(table + 12), incoming, 24);
        }
    } else {
        if (count != 1) {
            const char *type_name = roots_type2str(type);
            wifi_log(1, 0x200000, 2,
                     "%d<error>%s mcount:%d, roots_count:%d",
                     1585, type_name, (int)old_count, capped_count);
            log_count_mismatch(1589);
            return UINT32_MAX;
        }

        if (roots_compare(incoming + 4, local_addr, 6) != 0 ||
            (type == 2 && load_le16(incoming + 2) == 0x7fff)) {
            uint32_t i;
            for (i = 0; i < old_count; ++i) {
                uint8_t *entry = old_roots + 12u * i;
                if (roots_compare(incoming + 4, entry + 4, 6) == 0) {
                    if (type != 2 && load_le16(incoming) >= load_le16(entry))
                        roots_copy(entry, incoming, 12);
                    break;
                }
            }

            if (i == old_count) {
                uint8_t new_count = (uint8_t)(old_count + 1u);
                uint32_t bytes = (uint8_t)(12u * new_count);
                uint8_t *new_roots =
                    _wifi_vnd_ext_mesh_roots_malloc(type, bytes);
                if (new_roots == NULL) {
                    log_append_failure(type, bytes);
                    return UINT32_MAX;
                }

                size_t old_bytes = 12u * old_count;
                roots_copy(new_roots, old_roots, old_bytes);
                roots_copy(new_roots + old_bytes, incoming, 12);
                _wifi_vnd_ext_mesh_roots_free(type);
                store_pointer(slot + 4, new_roots);
                slot[1] = new_count;
            }
        }
    }

    if (slot[1] != 0) {
        if (type != 0)
            slot[0] |= 1u;

        if (type == 2) {
            if (count == 1 &&
                (int32_t)load_le16(incoming) == (int32_t)g_mesh_max_layer - 1)
                _mesh_reset_window_open_time(2, 1, 1665);
            _mesh_roots_process_yield(2, 1668);
            _mesh_roots_process_gone(2, 0, 0);
            _mesh_roots_process_conflict_table(2);
        } else if (type == 3) {
            _mesh_reset_window_open_time(3, 1, 1682);
            _mesh_roots_process_yield(3, 1685);
            _mesh_roots_process_conflict_table(3);
        }

        _mesh_roots_process_announce(type);
    }

    uint8_t flags = table[0];
    table[0] = (uint8_t)((flags & 0xfeu) | (table[1] != 0));
    ieee80211_vnd_mesh_update_beacon(1);

    if (type == 1) {
        for (int32_t i = 0; i < capped_count; ++i) {
            uint8_t *entry = incoming + 12 * i;
            int32_t index = -1;
            if (mesh_is_new_found_conflict_root(entry, &index, 1716,
                                                recv_yield) == 0)
                esp_mesh_update_conflict_root(entry, index, 1720, recv_yield);
        }
    }

    return 0;
}
