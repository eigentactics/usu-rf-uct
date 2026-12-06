/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_SC_Select;
extern void *g_config_data;
extern void *SC_TAG;
extern void **g_osi_funcs_p;

typedef void (*sc_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*sc_timestamp_fn)(void);

uint32_t esp_smartconfig_get_rvd_data(void);

/*
 * The supplied prototype has no parameters, but the retail RV32 entry
 * consumes a0 as the destination and a1 as the capacity. Forward both
 * registers unchanged to the C implementation.
 */
static uint32_t get_rvd_data_impl(uint8_t *, uint32_t)
    __asm__("sc_get_rvd_data_impl") __attribute__((used, noinline));

__asm__(
    ".pushsection .text.esp_smartconfig_get_rvd_data,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl esp_smartconfig_get_rvd_data\n"
    ".type esp_smartconfig_get_rvd_data,@function\n"
    "esp_smartconfig_get_rvd_data:\n"
    "tail sc_get_rvd_data_impl\n"
    ".size esp_smartconfig_get_rvd_data, .-esp_smartconfig_get_rvd_data\n"
    ".popsection\n"
);

static uint32_t get_rvd_data_impl(uint8_t *dst, uint32_t capacity)
{
    enum {
        LOG_SLOT = 332 / 4,
        TIMESTAMP_SLOT = 340 / 4,
        LENGTH_OFFSET = 0xa41,
        DATA_OFFSET = 0xaac
    };

    if (g_SC_Select != 3) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            sc_log_fn log = (sc_log_fn)osi[LOG_SLOT];
            if (log != NULL) {
                const char *tag = SC_TAG;
                uint32_t now = ((sc_timestamp_fn)osi[TIMESTAMP_SLOT])();
                log(1, tag, "E (%d) %s: Smartconfig type is not ESP_TOUCH_V2\n",
                    (int)now, (const char *)SC_TAG);
            }
        }
        return UINT32_MAX;
    }

    if (dst == NULL)
        return UINT32_MAX;

    const uint8_t *config = g_config_data;
    if (config[LENGTH_OFFSET] >= capacity) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            sc_log_fn log = (sc_log_fn)osi[LOG_SLOT];
            if (log != NULL) {
                const char *tag = SC_TAG;
                uint32_t now = ((sc_timestamp_fn)osi[TIMESTAMP_SLOT])();
                const uint8_t *logged_config = g_config_data;
                log(3, tag, "I (%d) %s: Reserved data length:%d\n",
                    (int)now, (const char *)SC_TAG,
                    (int)logged_config[LENGTH_OFFSET]);
            }
        }
    }

    config = g_config_data;
    uint32_t count = config[LENGTH_OFFSET];
    if (count >= capacity)
        count = (uint8_t)(capacity - 1u);

    memcpy(dst, config + DATA_OFFSET, count);
    dst[count] = 0;
    return 0;
}
