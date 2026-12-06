/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

extern void **g_osi_funcs_p;
extern void *SC_TAG;
extern uint8_t SnifGlob[32];
extern uint32_t g_SC_Select;
extern const uint8_t SC_VERSION[];

extern int sc_printf(const char *, ...);
extern int32_t esp_wifi_get_mode(uint32_t *);
extern int32_t esp_wifi_disconnect(void);
extern int32_t esp_wifi_set_promiscuous(bool);
extern uint32_t smartconfig_get_status(void);
extern void sc_init_sniffer_glob(void);
extern void TOUCH_Init_guide_glob(void);
extern void KISS_Init_guide_glob(void);
extern void TOUCH_v2_init_glob(void);
extern void sc_aes_crypt_init(void);
extern void sc_set_key(const char *, uint8_t);
extern void sc_system_init_done(void);

typedef void (*sc_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*sc_timestamp_fn)(void);
typedef uint32_t (*sc_ms_to_ticks_fn)(uint32_t);
typedef void (*sc_delay_fn)(uint32_t);

typedef uint16_t sc_halfword_t __attribute__((__may_alias__));
typedef uint32_t sc_word_t __attribute__((__may_alias__));

static void sc_start_log(int level, const char *format,
                         const uint32_t *mode, const char *version)
{
    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    sc_log_fn log = (sc_log_fn)osi[332 / 4];
    if (log == NULL)
        return;

    const char *tag = SC_TAG;
    sc_timestamp_fn timestamp = (sc_timestamp_fn)osi[340 / 4];
    int time = (int)timestamp();
    const char *message_tag = SC_TAG;

    if (mode != NULL)
        log(level, tag, format, time, message_tag, (int)*mode);
    else if (version != NULL)
        log(level, tag, format, time, message_tag, version);
    else
        log(level, tag, format, time, message_tag);
}

uint32_t esp_smartconfig_start_local(uint32_t config_addr)
{
    if (config_addr == 0) {
        sc_start_log(1, "E (%d) %s: config is NULL\n", NULL, NULL);
        return 258;
    }

    const uint8_t *config = (const uint8_t *)(uintptr_t)config_addr;
    uint32_t mode;
    if (esp_wifi_get_mode(&mode) != 0) {
        sc_start_log(1, "E (%d) %s: get mode err\n", NULL, NULL);
        return UINT32_MAX;
    }

    if (mode == 2) {
        sc_start_log(1, "E (%d) %s: sys mode:%d\n", &mode, NULL);
        return UINT32_MAX;
    }

    if (smartconfig_get_status() != 0) {
        sc_start_log(1, "E (%d) %s: smartconfig busy\n", NULL, NULL);
        return UINT32_MAX;
    }

    int32_t err = esp_wifi_disconnect();
    if (err != 0)
        sc_printf("smartconfig errno %d@%s %u\n",
                  (int)err, "sc_sniffer.c", 573u);

    void **osi = g_osi_funcs_p;
    sc_delay_fn delay = (sc_delay_fn)osi[156 / 4];
    sc_ms_to_ticks_fn ms_to_ticks = (sc_ms_to_ticks_fn)osi[160 / 4];
    delay(ms_to_ticks(50));

    volatile uint8_t *sniffer = SnifGlob;
    sniffer[24] = config[0];
    sc_start_log(3, "I (%d) %s: SC version: %s\n",
                 NULL, (const char *)SC_VERSION);

    *(volatile sc_halfword_t *)(sniffer + 16) = 0;
    sniffer[18] = 0;
    sniffer[25] = 0;

    if (esp_wifi_set_promiscuous(false) != 0)
        sc_start_log(1, "E (%d) %s: set promiscuous fail\n", NULL, NULL);

    sc_init_sniffer_glob();

    switch (g_SC_Select) {
    case 0:
        TOUCH_Init_guide_glob();
        break;
    case 1:
        KISS_Init_guide_glob();
        break;
    case 2:
        TOUCH_Init_guide_glob();
        KISS_Init_guide_glob();
        break;
    case 3:
        TOUCH_v2_init_glob();
        if (config[1] != 0) {
            const sc_word_t *key_slot = (const sc_word_t *)(config + 4);
            if (*key_slot != 0) {
                sc_aes_crypt_init();
                const char *key = (const char *)(uintptr_t)*key_slot;
                sc_set_key(key, (uint8_t)strlen(key));
            }
        }
        break;
    default:
        break;
    }

    sc_system_init_done();
    sniffer[17] = 1;
    return 0;
}
