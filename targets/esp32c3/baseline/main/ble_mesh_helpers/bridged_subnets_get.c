/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The listing does not include the diagnostic string bytes. These declarations
 * reference the original strings rather than substituting new formats. The
 * link must expose these object-local symbols (or equivalent aliases).
 */
static const char brc_get_func_name[] = "bridged_subnets_get";

extern void *brc_server_lock;
extern void *brc_srv;

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void bt_mesh_ext_mutex_lock(void *lock);
extern void bt_mesh_ext_mutex_unlock(void *lock);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern unsigned int bridged_subnets_entry_match(const void *entry,
                                                uint8_t filter,
                                                uint16_t net_idx);

extern void *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_ext_model_msg_init(void *buf, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(void *buf, uint16_t value);
extern void *bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t value);
extern void *bt_mesh_ext_buf_simple_add_mem(void *buf, const void *src,
                                          size_t len);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *buf,
                                  const void *cb, void *cb_data);

extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

typedef const unsigned char *(*brc_get_entry_fn)(void *server, uint8_t index);

static uint16_t brc_get_limit(void)
{
    const unsigned char *config = bt_mesh_ext_config_get();
    uint16_t limit;

    memcpy(&limit, config + 20, sizeof limit);
    return limit;
}

static const unsigned char *brc_get_entry(unsigned int index)
{
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    brc_get_entry_fn get_entry;

    memcpy(&get_entry, funcs + 668, sizeof get_entry);
    return get_entry(brc_srv, (uint8_t)index);
}

void bridged_subnets_get(void *model, void *ctx, void *request)
{
    const uint16_t packed = bt_mesh_ext_buf_simple_pull_le16(request);
    const unsigned int prohibited = (packed >> 2) & 3u;
    const uint8_t start = bt_mesh_ext_buf_simple_pull_u8(request);

    if (prohibited != 0) {
        bt_mesh_lib_log_error("The Prohibited field should not be set, 0x%02x", prohibited);
        return;
    }

    const uint8_t filter = packed & 3u;
    const uint16_t net_idx = packed >> 4;
    uint16_t count = 0;

    bt_mesh_ext_mutex_lock(brc_server_lock);
    for (uint16_t i = 0; i < brc_get_limit(); ++i) {
        const unsigned char *entry = brc_get_entry(i);

        if (entry[0] != 0) {
            count = (uint16_t)(count +
                               bridged_subnets_entry_match(entry, filter,
                                                           net_idx));
        }
    }
    bt_mesh_ext_mutex_unlock(brc_server_lock);

    const int include_entries = start < count;
    uint16_t size = 9;

    if (include_entries) {
        size = (uint16_t)(9u + 3u * (count - start));
    } else if (count != 0) {
        bt_mesh_lib_log_warn("Too large start index %d, entry count %d", start, count);
    }

    bt_mesh_lib_log_debug("count: %d, start_idx: %d, msg_len: %d", count, start, size);
    void *response = bt_mesh_ext_alloc_buf(size);
    if (response == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", brc_get_func_name);
        return;
    }

    bt_mesh_ext_model_msg_init(response, 0x80b8u);
    bt_mesh_ext_buf_simple_add_le16(response, packed);
    bt_mesh_ext_buf_simple_add_u8(response, start);

    if (include_entries) {
        uint16_t skipped = 0;

        bt_mesh_ext_mutex_lock(brc_server_lock);
        for (unsigned int i = 0; i < brc_get_limit(); ++i) {
            const unsigned char *entry = brc_get_entry(i);

            if (entry[0] == 0 ||
                bridged_subnets_entry_match(entry, filter, net_idx) == 0) {
                continue;
            }

            if (skipped < start) {
                ++skipped;
            } else {
                bt_mesh_ext_buf_simple_add_mem(response, entry + 1, 3);
            }
        }
        bt_mesh_ext_mutex_unlock(brc_server_lock);
    }

    if (bt_mesh_ext_model_send(model, ctx, response, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Bridged Subnets List");
    }
    bt_mesh_ext_free_buf(response);
}
