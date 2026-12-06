/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    uint32_t opaque[20];
} TxtIterator;

typedef struct {
    const char *key;
    const uint8_t *value;
    uint16_t value_length;
} TxtEntry;

typedef struct {
    char *key;
    uint8_t *value;
    uint8_t value_length;
} TxtItem;

extern void otDnsInitTxtEntryIterator(TxtIterator *, const uint8_t *, uint16_t);
extern int otDnsGetNextTxtEntry(TxtIterator *, TxtEntry *);
extern void free_txt_list_with_explicit_value_len(TxtItem *, uint8_t);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);
extern size_t strnlen(const char *, size_t);

uint32_t alloc_txt_list_with_explicit_value_len(uint32_t data_addr,
                                              uint32_t data_length,
                                              uint32_t count_addr)
{
    const uint8_t *data = (const uint8_t *)(uintptr_t)data_addr;
    uint8_t *out_count = (uint8_t *)(uintptr_t)count_addr;
    TxtIterator iterator;
    TxtEntry entry;
    uint8_t count = 0;
    uint8_t used = 0;
    TxtItem *items;
    int error_line;

    if (out_count == NULL) {
        error_line = 72;
        goto log_error;
    }

    *out_count = 0;
    if (data == NULL || data_length == 0) {
        error_line = 74;
        goto log_error;
    }

    otDnsInitTxtEntryIterator(&iterator, data, (uint16_t)data_length);
    while (otDnsGetNextTxtEntry(&iterator, &entry) == 0)
        ++count;

    if (count == 0) {
        error_line = 80;
        goto log_error;
    }

    items = calloc(count, sizeof(*items));
    if (items == NULL) {
        error_line = 83;
        goto log_error;
    }

    otDnsInitTxtEntryIterator(&iterator, data, (uint16_t)data_length);
    while (otDnsGetNextTxtEntry(&iterator, &entry) == 0) {
        const char *key = entry.key;
        const uint8_t *value = entry.value;
        uint16_t raw_length = entry.value_length;
        uint8_t value_length = (uint8_t)raw_length;
        size_t key_length;
        char *key_copy;
        uint8_t *value_copy = NULL;

        if (key != NULL) {
            key_length = strnlen(key, 65);
        } else {
            size_t i = 0;
            while (i < raw_length && value[i] != '=')
                ++i;

            key_length = (i < raw_length) ? i : 0;
            key = (const char *)value;
            value_length = (uint8_t)(value_length - 1 - key_length);
            value = (const uint8_t *)((uintptr_t)value + key_length + 1);
        }

        if (key_length == 0 || key_length > 64 || key == NULL)
            continue;

        key_copy = malloc(key_length + 1);
        if (key_copy == NULL) {
            error_line = 114;
            goto cleanup_error;
        }
        memcpy(key_copy, key, key_length);
        key_copy[key_length] = '\0';

        if (value_length != 0 && value_length <= 64 && value != NULL) {
            value_copy = malloc((size_t)value_length + 1);
            if (value_copy == NULL) {
                free(key_copy);
                error_line = 123;
                goto cleanup_error;
            }
            memcpy(value_copy, value, value_length);
            value_copy[value_length] = 0;
        } else {
            value_length = 0;
        }

        items[used].key = key_copy;
        items[used].value = value_copy;
        items[used].value_length = value_length;
        ++used;
    }

    *out_count = used;
    return (uint32_t)(uintptr_t)items;

cleanup_error:
    esp_log(1, "OPENTHREAD", (error_line == 114 ? "E (%lu) %s: %s(%d): Failed to allocate memory for TXT key\n" : "E (%lu) %s: %s(%d): Failed to allocate memory for TXT value\n"), esp_log_timestamp(), "OPENTHREAD", "alloc_txt_list_with_explicit_value_len", error_line);
    free_txt_list_with_explicit_value_len(items, used);
    return 0;

log_error:
    esp_log(1, "OPENTHREAD", (error_line == 72 ? "E (%lu) %s: %s(%d): txt_items_count is null\n" : error_line == 74 ? "E (%lu) %s: %s(%d): raw TXT data is invalid\n" : error_line == 80 ? "E (%lu) %s: %s(%d): Failed to get TXT items\n" : "E (%lu) %s: %s(%d): Failed to allocate TXT items array\n"), esp_log_timestamp(), "OPENTHREAD", "alloc_txt_list_with_explicit_value_len", error_line);
    return 0;
}
