/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <string.h>

extern void *records_list;
extern void bt_mesh_ext_free(void *ptr);

void bt_mesh_node_cert_based_prov_deinit(void)
{
    unsigned char *list = records_list;
    void *const null_ptr = NULL;

    if (list == NULL)
        return;

    for (size_t i = 0; i < 19; ++i) {
        const size_t slot = 4 + 4 * i;
        void *record;
        void *data;

        memcpy(&record, list + slot, sizeof record);
        if (record == NULL)
            continue;

        memcpy(&data, (unsigned char *)record + 4, sizeof data);
        if (data != NULL) {
            bt_mesh_ext_free(data);
            list = records_list;
            memcpy(&record, list + slot, sizeof record);
            memcpy((unsigned char *)record + 4, &null_ptr, sizeof null_ptr);
        }

        bt_mesh_ext_free(record);
        list = records_list;
        memcpy(list + slot, &null_ptr, sizeof null_ptr);
    }

    bt_mesh_ext_free(list);
    records_list = NULL;
}
