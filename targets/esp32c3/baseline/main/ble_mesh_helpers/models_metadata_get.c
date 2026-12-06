/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The listing gives the relocations for .LC4 through .LC8, but not the
 * string bytes. For exact logging behavior, supply the original bytes
 * (including the terminating NUL) under these link-visible data symbols.
 */

/*
 * These declarations model the RV32 ABI. The word return type on the
 * terminal callees preserves the value left in a0 by the original tail
 * calls; it does not imply a source-level return type for those APIs.
 */
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);
extern uintptr_t bt_mesh_lib_log_warn(const char *format, ...);
extern uintptr_t bt_mesh_ext_free_buf(void *buf);

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint32_t bt_mesh_metadata_page_check(uint32_t page, uint32_t flag);
extern uint32_t bt_mesh_get_models_metadata_size(uint32_t page);
extern uint32_t bt_mesh_ext_get_tx_sdu_max(void);
extern void *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_model_msg_init(void *buf, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint32_t value);
extern void bt_mesh_ext_buf_simple_add_le16(void *buf, uint32_t value);
extern int bt_mesh_get_models_metadata(void *buf, uint32_t page,
                                       uint32_t offset);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *buf,
                                  const void *cb, void *cb_data);

uintptr_t models_metadata_get(void *model, void *ctx, void *request)
{
    const unsigned char *bytes = request;
    uint32_t len = (uint32_t)bytes[4] | ((uint32_t)bytes[5] << 8);

    if (len != 3)
        return bt_mesh_lib_log_error("Invalid Models Metadata Get (len %d)", len);

    uint32_t page = bt_mesh_ext_buf_simple_pull_u8(request);
    uint32_t offset = bt_mesh_ext_buf_simple_pull_le16(request);

    page = bt_mesh_metadata_page_check(page, 0);
    if (page == 255)
        return bt_mesh_lib_log_warn("Models Metadata Page not found");

    uint32_t total = bt_mesh_get_models_metadata_size(page);
    int include_metadata = offset < total;
    uint16_t alloc_size = 11;

    if (!include_metadata) {
        bt_mesh_lib_log_warn("Too large offset %d, metadata page %d, size %d", offset, page, total);
    } else {
        uint32_t remaining = total - offset;
        uint32_t limit = bt_mesh_ext_get_tx_sdu_max();

        if (limit <= 379)
            limit = bt_mesh_ext_get_tx_sdu_max();
        else
            limit = 380;

        if ((int32_t)remaining < (int32_t)limit) {
            alloc_size = (uint16_t)(remaining + 11u);
        } else if (bt_mesh_ext_get_tx_sdu_max() > 379) {
            alloc_size = 391;
        } else {
            alloc_size = (uint16_t)(bt_mesh_ext_get_tx_sdu_max() + 11u);
        }
    }

    void *response = bt_mesh_ext_alloc_buf(alloc_size);
    if (response == 0)
        return bt_mesh_lib_log_error("%s, Out of memory", __func__);

    bt_mesh_ext_model_msg_init(response, 0x8077);
    bt_mesh_ext_buf_simple_add_u8(response, page);
    bt_mesh_ext_buf_simple_add_le16(response, offset);
    bt_mesh_ext_buf_simple_add_le16(response, total);

    if (include_metadata &&
        bt_mesh_get_models_metadata(response, page, offset) != 0)
        return bt_mesh_ext_free_buf(response);

    if (bt_mesh_ext_model_send(model, ctx, response, 0, 0) != 0)
        bt_mesh_lib_log_error("Failed to send Models Metadata Status");

    return bt_mesh_ext_free_buf(response);
}
