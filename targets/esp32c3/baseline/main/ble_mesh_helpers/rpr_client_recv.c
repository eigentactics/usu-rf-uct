/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct bt_mesh_ext_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

typedef void (*rpr_recv_callback_t)(uint32_t opcode, uint32_t selector,
                                    void *model, void *ctx,
                                    void *data, size_t len);

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4,
               "This implementation requires ILP32");
_Static_assert(sizeof(struct bt_mesh_ext_buf_simple) == 12 &&
               offsetof(struct bt_mesh_ext_buf_simple, __buf) == 8,
               "Unexpected buffer layout");
_Static_assert(sizeof(rpr_recv_callback_t) == 4,
               "Unexpected function pointer layout");

extern void *rpr_client_lock;

/*
 * The listing gives the relocation to .LC9 but not its contents.
 * Export the original literal as rpr_client_recv_lc9, or define this
 * symbol with the exact bytes from the original object.
 */
extern const char rpr_client_recv_lc9[];

extern void bt_mesh_ext_mutex_lock(void *lock);
/* Capture the a0 value left by unlock, which the original forwards. */
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);

extern void bt_mesh_ext_buf_simple_init_with_data(
    struct bt_mesh_ext_buf_simple *buf, void *data, size_t len);
extern void *bt_mesh_ext_is_client_recv_publish_msg(
    void *model, void *ctx, struct bt_mesh_ext_buf_simple *buf, int flag);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern const void *bt_mesh_ext_config_get(void);
extern void bt_mesh_lib_log_info(const char *format, ...);
extern void *bt_mesh_ext_client_node_get_timer(void *node);
extern int bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_client_free_node(void *node);
extern const void *bt_mesh_ext_funcs_get(void);

uintptr_t rpr_client_recv(void *model, void *ctx, void *data, size_t len)
{
    struct bt_mesh_ext_buf_simple buf = {0};

    bt_mesh_ext_mutex_lock(rpr_client_lock);
    bt_mesh_ext_buf_simple_init_with_data(&buf, data, len);

    void *node = bt_mesh_ext_is_client_recv_publish_msg(model, ctx, &buf, 1);
    if (node != NULL) {
        uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
        uint32_t index = opcode - UINT32_C(0x804f);
        uint32_t selector = UINT32_C(255);

        if (index <= 11 && ((UINT32_C(0x0e1d) >> index) & 1u) != 0) {
            const unsigned char *config = bt_mesh_ext_config_get();
            selector = config[125];
        }

        bt_mesh_lib_log_info("RprCliRecv:%08lx", opcode);
        void *timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) == 0) {
            bt_mesh_ext_client_free_node(node);

            const unsigned char *funcs = bt_mesh_ext_funcs_get();
            rpr_recv_callback_t callback;
            memcpy(&callback, funcs + 720, sizeof(callback));
            callback(opcode, selector, model, ctx, data, len);
        }
    }

    return bt_mesh_ext_mutex_unlock(rpr_client_lock);
}
