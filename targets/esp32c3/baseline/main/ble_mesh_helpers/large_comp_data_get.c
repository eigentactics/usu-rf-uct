/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * Link these four arrays to the original NUL-terminated strings from
 * lcd_srv.c.o. The disassembly identifies the relocations but does not
 * contain the string bytes. The original .LC labels are object-local.
 */

/*
 * These declarations describe the RV32 call interface. In particular,
 * the return from a tail-called logger or buffer release is the word
 * left in a0, even if the SDK declares that routine void.
 */
extern uint32_t bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern uint32_t bt_mesh_ext_buf_simple_pull_u8(void *);
extern uint32_t bt_mesh_ext_buf_simple_pull_le16(void *);
extern uint32_t bt_mesh_comp_page_check(uint32_t, uint32_t);
extern uint32_t bt_mesh_get_comp_data_size(uint32_t);
extern uint32_t bt_mesh_ext_get_tx_sdu_max(void);
extern void *bt_mesh_ext_alloc_buf(uint16_t);
extern uint32_t bt_mesh_ext_free_buf(void *);
extern void bt_mesh_ext_model_msg_init(void *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_u8(void *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_le16(void *, uint32_t);
extern int bt_mesh_get_comp_data(void *, uint32_t, uint32_t, uint32_t);
extern int bt_mesh_ext_model_send(void *, void *, void *, const void *, void *);

uint32_t large_comp_data_get(void *model, void *ctx, void *request)
{
    uint16_t request_len;
    memcpy(&request_len, (const unsigned char *)request + 4,
           sizeof request_len);
    if (request_len != 3)
        return bt_mesh_lib_log_error("Invalid Large Comp Data Get (len %d)", (int)request_len);

    uint32_t page = bt_mesh_ext_buf_simple_pull_u8(request);
    const uint32_t offset = bt_mesh_ext_buf_simple_pull_le16(request);
    page = bt_mesh_comp_page_check(page, 0);
    const uint32_t total = bt_mesh_get_comp_data_size(page);

    const int include_data = offset < total;
    uint16_t capacity = 11;

    if (!include_data) {
        bt_mesh_lib_log_warn("Too large offset %d, comp_data page %d, size %d", offset, page, total);
    } else {
        const int32_t remaining = (int32_t)(total - offset);
        const uint32_t first_max = bt_mesh_ext_get_tx_sdu_max();
        int32_t limit = 380;

        /* Each query is a separate external call, as in the original. */
        if (first_max <= 379u)
            limit = (int32_t)bt_mesh_ext_get_tx_sdu_max();

        if (remaining < limit) {
            capacity = (uint16_t)(total + 11u - offset);
        } else if (bt_mesh_ext_get_tx_sdu_max() > 379u) {
            capacity = 391;
        } else {
            capacity = (uint16_t)(bt_mesh_ext_get_tx_sdu_max() + 11u);
        }
    }

    void *response = bt_mesh_ext_alloc_buf(capacity);
    if (response == 0)
        return bt_mesh_lib_log_error("%s, Out of memory", __func__);

    bt_mesh_ext_model_msg_init(response, 0x8075u);
    bt_mesh_ext_buf_simple_add_u8(response, page);
    bt_mesh_ext_buf_simple_add_le16(response, offset);
    bt_mesh_ext_buf_simple_add_le16(response, total);

    if (include_data && bt_mesh_get_comp_data(response, page, offset, 0) != 0)
        return bt_mesh_ext_free_buf(response);

    if (bt_mesh_ext_model_send(model, ctx, response, 0, 0) != 0)
        (void)bt_mesh_lib_log_error("Failed to send Large Comp Data Status");

    return bt_mesh_ext_free_buf(response);
}
