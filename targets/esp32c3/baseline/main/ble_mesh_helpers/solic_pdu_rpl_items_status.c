/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly gives the literal relocations, not their contents.
 * Expose the original .LC8 and .LC9 data as link-visible symbols when
 * linking this replacement. Substituting guessed strings would change
 * the logging calls.
 */

extern void *srpl_client_lock;

extern uint32_t bt_mesh_raw_uar_size_le(const uint8_t *);
extern uint32_t bt_mesh_raw_uar_valid_le(const uint8_t *);
extern uint32_t bt_mesh_raw_uar_len_present_le(const uint8_t *);
extern uint32_t bt_mesh_raw_uar_range_start_le(const uint8_t *);
extern uint32_t bt_mesh_raw_uar_range_length(const uint8_t *);

extern const char *bt_hex(const void *, size_t);
extern void bt_mesh_ext_mutex_lock(void *);

/*
 * These declarations capture the RV32 a0 value left by the last call.
 * The original returns that register unchanged, even if a callee's
 * source-level declaration is void. Compile separately, without LTO.
 */
extern uint32_t bt_mesh_lib_log_error(const char *, ...);
extern uint32_t bt_mesh_ext_mutex_unlock(void *);

struct simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *base;
};

struct status_payload {
    uint16_t start_and_length_present;
    uint8_t range_length;
    uint8_t reserved;
};

typedef void (*status_callback)(uint32_t, uint32_t, void *, void *,
                                void *, size_t);

extern void bt_mesh_ext_buf_simple_init_with_data(struct simple_buf *,
                                                   void *, size_t);
extern void *bt_mesh_ext_is_client_recv_publish_msg(void *, void *,
                                                    struct simple_buf *,
                                                    uint32_t);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *);
extern void *bt_mesh_ext_client_node_get_timer(void *);
extern uint32_t bt_mesh_ext_timer_free(void *);
extern void bt_mesh_ext_client_free_node(void *);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(status_callback) == 4, "RV32 function pointer required");
_Static_assert(offsetof(struct simple_buf, len) == 4, "buffer length offset");
_Static_assert(sizeof(struct simple_buf) == 12, "buffer size");
_Static_assert(offsetof(struct status_payload, range_length) == 2,
               "range length offset");
_Static_assert(sizeof(struct status_payload) == 4, "status payload size");

static inline const uint8_t *status_input_data(const void *buf)
{
    const uint8_t *data;
    memcpy(&data, buf, sizeof data);
    return data;
}

static inline uint16_t status_input_len(const void *buf)
{
    uint16_t len;
    memcpy(&len, (const unsigned char *)buf + 4, sizeof len);
    return len;
}

uint32_t solic_pdu_rpl_items_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) struct status_payload status = {0};
    uint32_t expected_size = bt_mesh_raw_uar_size_le(status_input_data(buf));
    uint16_t len = status_input_len(buf);

    if (expected_size != len)
        return bt_mesh_lib_log_error("Invalid Solic PDU RPL Items Status (len) %d", (unsigned int)len);

    uint32_t valid = bt_mesh_raw_uar_valid_le(status_input_data(buf));
    const uint8_t *data = status_input_data(buf);

    if (valid == 0) {
        return bt_mesh_lib_log_error("Invalid UAR:%s", bt_hex(data, status_input_len(buf)));
    }

    uint32_t present = bt_mesh_raw_uar_len_present_le(data) & UINT32_C(1);
    status.start_and_length_present = (uint16_t)present;

    uint32_t start = bt_mesh_raw_uar_range_start_le(status_input_data(buf));
    status.start_and_length_present = (uint16_t)((start << 1) | present);

    if (present != 0) {
        status.range_length =
            (uint8_t)bt_mesh_raw_uar_range_length(status_input_data(buf));
    }

    struct simple_buf payload_buf = {0};
    bt_mesh_ext_mutex_lock(srpl_client_lock);
    bt_mesh_ext_buf_simple_init_with_data(&payload_buf, &status, sizeof status);

    void *node =
        bt_mesh_ext_is_client_recv_publish_msg(model, ctx, &payload_buf, 1);

    if (node != NULL) {
        uint32_t event = 255;
        if (bt_mesh_ext_client_node_get_opcode(node) == UINT32_C(0x8078)) {
            const unsigned char *config = bt_mesh_ext_config_get();
            event = config[137];
        }

        void *timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) == 0) {
            uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
            bt_mesh_ext_client_free_node(node);

            const unsigned char *funcs = bt_mesh_ext_funcs_get();
            status_callback callback;
            memcpy(&callback, funcs + 732, sizeof callback);
            callback(opcode, event, model, ctx, &status, sizeof status);
        }
    }

    return bt_mesh_ext_mutex_unlock(srpl_client_lock);
}
