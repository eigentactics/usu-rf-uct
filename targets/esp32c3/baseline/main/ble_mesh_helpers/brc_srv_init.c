/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly gives the literal relocations, but not the literal bytes.
 * Bind the brc_srv_init_lcNN symbols below to the corresponding .LCNN
 * objects from brc_srv.c.o, and brc_srv_init_func_name to __func__.0.
 * The two global references must resolve to the original storage; expose
 * those symbols if they are local in the original object.
 */

static const char brc_srv_init_lc16[] = "brc_server_lock";
static const char brc_srv_init_lc17[] = "./core/brc_srv.c";
static const char brc_srv_init_func_name[] = "brc_srv_init";

extern void *brc_srv;
extern void *brc_server_lock;

extern bool bt_mesh_ext_model_in_primary(const void *model);
extern void *bt_mesh_ext_model_get_user_data(const void *model);
extern void bt_mesh_ext_model_set_key(void *model, uint16_t index,
                                     uint16_t key);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_mutex_create(void *lock);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                    const char *function,
                                    const char *expression);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef void *alias_pointer __attribute__((__may_alias__));

int brc_srv_init(void *model)
{
    unsigned char *srv;
    const unsigned char *config;
    void *lock;

    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Bridge Configuration Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Bridge Configuration Server only allowed in primary element");
        return -22;
    }

    srv = bt_mesh_ext_model_get_user_data(model);
    if (srv == NULL) {
        bt_mesh_lib_log_error("No Bridge Configuration Server context provided");
        return -22;
    }

    if (srv[4] > 1u) {
        bt_mesh_lib_log_error("Invalid subnet bridge state 0x%02x", srv[4]);
        return -22;
    }

    if (*(const alias_u16 *)(srv + 6) <= 15u) {
        bt_mesh_lib_log_error("Too small Bridge Table size %d", *(const alias_u16 *)(srv + 6));
        return -22;
    }

    bt_mesh_ext_model_set_key(model, 0, 0xfffeu);
    *(alias_pointer *)srv = model;
    brc_srv = srv;

    config = bt_mesh_ext_config_get();
    lock = bt_mesh_ext_calloc(config[43]);
    brc_server_lock = lock;

    if (lock == NULL) {
        __assert_func(brc_srv_init_lc17, 1004, brc_srv_init_func_name,
                      brc_srv_init_lc16);
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
