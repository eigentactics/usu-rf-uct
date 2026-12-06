/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

/*
 * The disassembly does not include the log strings or the cancellation
 * helper's body. To link this replacement, expose the following symbols
 * from the pinned member under unique global names:
 *
 *   cancel_blob_receive.isra.0 -> mbt_srv_cancel_blob_receive_impl
 *   .LC53                      -> mbt_srv_cancel_log_invalid_arg
 *   .LC8                       -> mbt_srv_cancel_log_no_user_data
 *   .LC33                      -> mbt_srv_cancel_log_requested_id
 *   .LC34                      -> mbt_srv_cancel_log_current_id
 *
 * Keep the helper and string data, but rename or remove the member's
 * original bt_mesh_cancel_blob_receive definition.
 */

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern const char *bt_hex(const void *data, size_t len);
extern void bt_mesh_lib_log_error(const char *format, ...);

extern void cancel_blob_receive(void *user_data)
    __asm__("cancel_blob_receive.isra.0");
extern const char mbt_srv_cancel_log_invalid_arg[];
extern const char mbt_srv_cancel_log_no_user_data[];
extern const char mbt_srv_cancel_log_requested_id[];
extern const char mbt_srv_cancel_log_current_id[];

/* Use a C alias so the compiler retains the external memcmp call. */
extern int mesh_blob_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

struct mesh_blob_cancel_request_prefix {
    void *model;
} __attribute__((__may_alias__));

_Static_assert(sizeof(void *) == 4, "Requires the pinned ILP32 ABI");

int bt_mesh_cancel_blob_receive(const void *request)
{
    void *model;
    unsigned char *user_data;
    const unsigned char *requested_id;
    const unsigned char *current_id;

    if (request == NULL ||
        (model = ((const struct mesh_blob_cancel_request_prefix *)request)
                     ->model) == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    user_data = bt_mesh_ext_model_get_user_data(model);
    if (user_data == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Server state provided");
        return -22;
    }

    requested_id = (const unsigned char *)request + 4;
    current_id = user_data + 55;

    if (mesh_blob_memcmp(current_id, requested_id, 8) != 0) {
        bt_mesh_lib_log_error("Invalid BLOB ID:%s",
                              bt_hex(requested_id, 8));
        bt_mesh_lib_log_error("Expected:%s",
                              bt_hex(current_id, 8));
        return -22;
    }

    cancel_blob_receive(user_data);
    return 0;
}
