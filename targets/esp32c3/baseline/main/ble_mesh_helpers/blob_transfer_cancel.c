/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * This translation unit uses the RV32 ABI. The supplied disassembly does
 * not establish the source-level return type, so the tail-call paths
 * forward the word returned in a0.
 *
 * The replacement link must make the two original helpers and the exact
 * .LC7 and .LC8 format strings visible under the names below. If they are
 * local to mbt_srv.c.o, they must be exposed when replacing the section.
 * The disassembly does not contain the format-string bytes.
 */
typedef uintptr_t rv32_result_t;
typedef rv32_result_t (*cancel_hook_t)(unsigned int, void *, void *);

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern const unsigned char *bt_mesh_ext_funcs_get(void);
extern rv32_result_t bt_mesh_lib_log_error(const char *format, ...);


extern rv32_result_t send_blob_transfer_status(void *, void *, unsigned int)
    __asm__("send_blob_transfer_status.isra.0");
extern void cancel_blob_receive(void *) __asm__("cancel_blob_receive.isra.0");

/* Use an explicit symbol reference rather than a compiler memcmp builtin. */
extern int compare_blob_id(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint16_t alias_u16_t __attribute__((__may_alias__));
typedef const void *alias_data_ptr_t __attribute__((__may_alias__));
typedef cancel_hook_t alias_cancel_hook_t __attribute__((__may_alias__));

_Static_assert(sizeof(void *) == 4 && sizeof(cancel_hook_t) == 4,
               "blob_transfer_cancel requires the RV32 ILP32 layout");

rv32_result_t blob_transfer_cancel(void *model, void *ctx, const void *buf)
{
    const unsigned char *const buffer = buf;
    const uint16_t len = *(const alias_u16_t *)(buffer + 4);

    if (len != 8)
        return bt_mesh_lib_log_error("Invalid BLOB Transfer Cancel (len %d)", (int)len);

    if (model == NULL)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    unsigned char *const state = bt_mesh_ext_model_get_user_data(model);
    if (state == NULL)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    if (state[54] == 0) {
        (void)send_blob_transfer_status(state, ctx, 0);

        const unsigned char *const config = bt_mesh_ext_config_get();
        const unsigned int selector = config[110];
        const unsigned char *const funcs = bt_mesh_ext_funcs_get();
        const cancel_hook_t hook = *(const alias_cancel_hook_t *)(funcs + 740);
        return hook(selector, model, ctx);
    }

    const void *const data = *(const alias_data_ptr_t *)buffer;
    if (compare_blob_id(state + 55, data, 8) != 0)
        return send_blob_transfer_status(state, ctx, 6);

    cancel_blob_receive(state);
    return send_blob_transfer_status(state, ctx, 0);
}
