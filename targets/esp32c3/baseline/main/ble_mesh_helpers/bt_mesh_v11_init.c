/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

extern unsigned char mesh_ext_config[144];
extern unsigned char mesh_ext_funcs[744];

/* Use a separate C identifier to keep these as external memcpy calls. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * At link time, provide this symbol as an alias for the original .LC0
 * string in init.c.o. The disassembly contains the relocation but not
 * the string bytes, so the exact format cannot be recovered from it.
 */

int bt_mesh_v11_init(const void *config, size_t config_size,
                     const void *funcs, size_t funcs_size)
{
    if (config == NULL || funcs == NULL)
        return -29;

    if (config_size != 144 || funcs_size != 744) {
        bt_mesh_lib_log_error("Mesh ext info check failed, %u %u %u %u\n",
                              config_size, 144, funcs_size, 744);
        return -30;
    }

    mesh_copy(mesh_ext_config, config, 144);
    mesh_copy(mesh_ext_funcs, funcs, 744);

    if (mesh_ext_config[45] != 4)  return -1;
    if (mesh_ext_config[46] != 8)  return -2;
    if (mesh_ext_config[47] != 4)  return -3;
    if (mesh_ext_config[48] != 12) return -4;
    if (mesh_ext_config[49] != 4)  return -5;
    if (mesh_ext_config[50] != 6)  return -6;
    if (mesh_ext_config[51] != 8)  return -7;
    if (mesh_ext_config[52] != 4)  return -8;
    if (mesh_ext_config[53] != 2)  return -9;
    if (mesh_ext_config[54] != 8)  return -10;
    if (mesh_ext_config[55] != 4)  return -11;
    if (mesh_ext_config[56] != 12) return -12;
    if (mesh_ext_config[57] != 4)  return -13;
    if (mesh_ext_config[58] != 8)  return -14;
    if (mesh_ext_config[61] != 8)  return -17;
    if (mesh_ext_config[62] != 4)  return -18;
    if (mesh_ext_config[63] != 7)  return -19;
    if (mesh_ext_config[64] != 1)  return -20;
    if (mesh_ext_config[65] != 8)  return -21;

    return mesh_ext_config[66] == 4 ? 0 : -22;
}
