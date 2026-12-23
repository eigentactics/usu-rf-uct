/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
/* Characterize the IQ estimator in internal loopback. Buffer the readings
 * until calibration finishes. These private PHY calls require the C3 ABI. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "esp_cpu.h"
#include "esp_event.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_rom_sys.h"
#include "phy/phy_funcs.h"
#include "esp_idf_version.h"

#if !CONFIG_IDF_TARGET_ESP32C3 || ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(6, 1, 1)
#error "The PHY table and calibration call sites are pinned to ESP-IDF v6.1.1 on ESP32-C3"
#endif
#if CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ != 160 || CONFIG_ESP_PHY_MAX_WIFI_TX_POWER > 10 || CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE
#error "Use the supplied clock, power and volatile calibration settings"
#endif

extern void phy_ftm_delay_cal(int32_t *, uint32_t);
extern uint32_t phy_rx_gain_check(uint32_t);
extern uint32_t phy_force_rx_gain(uint32_t, uint32_t);
extern uint32_t phy_fft_scale_force(uint32_t, uint32_t);
extern uint32_t start_tx_tone_step(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t stop_tx_tone(uint32_t);
extern float phy_delay_cal_phase(uint32_t, uint32_t, uint32_t);

#define READ32(address) (*(volatile const uint32_t *)(address))
#define FE(off) READ32(0x60006000u + (off))
#define GAIN (READ32(0x6001c02cu) >> 23)
#define SCALE ((READ32(0x6001cc00u) >> 19) & 511u)
#define COUNT 24
#include "adc.h"
typedef uint32_t (*measure_fn)(uint32_t, uint32_t, int32_t *);
typedef uint32_t (*start_fn)(uint32_t, uint32_t);
typedef void (*stop_fn)(uint32_t);

typedef struct {
    uint32_t t, cycles, window, tone, gain_in, gain_out, scale, power;
    int32_t i, q;
    float phase;
} observation;
static observation data[COUNT];
static measure_fn saved_dc;
static unsigned used, calls;
static char experiment;
static portMUX_TYPE guard = portMUX_INITIALIZER_UNLOCKED;

static start_fn saved_start;
static stop_fn saved_rx;
static unsigned rx_calls;
static int32_t delay[2];

static uint32_t observe(uint32_t mode, uint32_t window)
{
    if (used >= COUNT || (experiment == 't' && window != 16383))
        return saved_start(mode, window);
    observation *s = &data[used++];
    s->window = window;
    s->gain_in = GAIN;
    s->t = esp_cpu_get_cycle_count();
    uint32_t ret = saved_start(mode, window);
    s->cycles = esp_cpu_get_cycle_count() - s->t;
    s->i = (int32_t)(FE(0x148) + FE(0x154));
    s->q = (int32_t)(FE(0x150) - FE(0x14c));
    s->power = FE(0x164);
    s->gain_out = GAIN;
    s->scale = SCALE;
    s->tone = FE(0x40);
    s->phase = -1;
    return ret;
}

// Keep the FTM calibration inside loopback between its two RX calls.
// The second call follows clock shutdown. Stop the tone before releasing
// loopback, even though the stock routine also stops it on return.
static void loopback_rx(uint32_t value)
{
    if (rx_calls++ == 0) {
        saved_rx(value);
        ((stop_fn)g_phyFuns->loopback_mode_en)(1);
    } else {
        stop_tx_tone(1);
        ((stop_fn)g_phyFuns->loopback_mode_en)(0);
        saved_rx(value);
    }
}

static void sample(unsigned window, unsigned tone, unsigned att)
{
    if (experiment == 'p') {
        unsigned idx = used;
        g_phyFuns->iq_est_enable = (phy_func_t)observe;
        float phase = phy_delay_cal_phase(tone, att, 0);
        g_phyFuns->iq_est_enable = (phy_func_t)saved_start;
        if (used == idx + 1) data[idx].phase = phase;
    } else {
        uint32_t ret = observe(1, window);
        ((stop_fn)g_phyFuns->iq_est_disable)(ret);
    }
}

static bool adc_mode(char op)
{
    return strchr("dejkuvx", op) != NULL;
}

/* Work at the first of the two calibration gains. No UART, allocation,
 * MAC traffic, PA enable or calls to the radiating TX-test entry points. */
static uint32_t measure(uint32_t a, uint32_t b, int32_t *out)
{
    // DC offset compensation also uses this hook, with a different window.
    if (a == 1 && b == 4096 && (FE(0x40) & (1u << 18)) && calls++ == 0) {
        if (adc_mode(experiment)) {
            unsigned tone = experiment == 'e' ? 64 : experiment == 'j' ? 80 : 128;
            if (experiment == 'u') tone = 65;
            if (experiment == 'v') tone = 66;
            if (experiment == 'x') tone = 67;
            phy_force_rx_gain(1, 32);
            start_tx_tone_step(1, tone, 64, 0, 0, 0);
            esp_rom_delay_us(5);
            adc_capture(experiment == 'k' ? 2048 : 8192, tone);
            start_tx_tone_step(1, 128, 64, 0, 0, 0);
            esp_rom_delay_us(5);
            return saved_dc(a, b, out);
        }
        const unsigned start = esp_cpu_get_cycle_count();
        for (unsigned n = 0; n < COUNT; ++n) {
            unsigned tone = 128, att = 64, window = 16383;
            if (experiment == 'w') window = (1u << (9 + n % 6)) - 1u;
            if (experiment == 'f') tone = n % 2 ? 80 : 64;
            if (experiment == 'a') att += 8 * (n % 4);
            phy_force_rx_gain(1, experiment == 'g' && n % 2 ? 24 : 32);
            if (experiment == 'z' || experiment == 'r')
                stop_tx_tone(1);
            if (experiment == 'r' || experiment == 'f' || experiment == 'a') {
                start_tx_tone_step(1, tone, att, 0, 0, 0);
                esp_rom_delay_us(5);
            }
            sample(window, tone, att);
            if (esp_cpu_get_cycle_count() - start > 160u * 24000u)
                break;
        }
        if (experiment == 'g') phy_force_rx_gain(1, 32);
        if (strchr("zraf", experiment)) {
            start_tx_tone_step(1, 128, 64, 0, 0, 0);
            esp_rom_delay_us(5);
        }
    }
    return saved_dc(a, b, out);
}

static bool config_ok(unsigned expected)
{
    int8_t power = 0;
    uint8_t ch = 0;
    wifi_second_chan_t second = (wifi_second_chan_t)0xff; /* Driver can write just the low byte. */
    ESP_ERROR_CHECK(esp_wifi_get_max_tx_power(&power));
    ESP_ERROR_CHECK(esp_wifi_get_channel(&ch, &second));
    printf("ASTRA cfg ch=%u second=%u qdbm=%d gain=%u fft=%u wide=%u\n", ch, (unsigned)second, power,
           (unsigned)GAIN, (unsigned)SCALE, (unsigned)(FE(0x40) >> 29) & 1);
    return ch == expected && (ch == 1 || ch == 6) && second == WIFI_SECOND_CHAN_NONE &&
           power > 0 && power <= 40 && GAIN == 65 && SCALE == 65;
}

static void run(char op, unsigned ch)
{
    ESP_ERROR_CHECK(esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE));
    phy_force_rx_gain(1, 32);
    phy_fft_scale_force(1, 32);
    if (!config_ok(ch)) {
        printf("ASTRA rejected\n");
        return;
    }
    if (op == 's') return;
    used = calls = 0;
    experiment = op;
    samples = duration = done = setting = 0;
    if (adc_mode(op) && (uintptr_t)_heap_start <= BLOCK)
        memset((void *)BANK, 0xab, 65536);
    int64_t t = esp_timer_get_time();
    portENTER_CRITICAL(&guard);
    saved_start = (start_fn)g_phyFuns->iq_est_enable;
    if (op == 't') {
        rx_calls = 0;
        saved_rx = (stop_fn)g_phyFuns->pbus_xpd_rx_on;
        g_phyFuns->pbus_xpd_rx_on = (phy_func_t)loopback_rx;
        g_phyFuns->iq_est_enable = (phy_func_t)observe;
        phy_ftm_delay_cal(delay, 0);
        g_phyFuns->iq_est_enable = (phy_func_t)saved_start;
        g_phyFuns->pbus_xpd_rx_on = (phy_func_t)saved_rx;
        calls = rx_calls;
    } else {
        saved_dc = (measure_fn)g_phyFuns->dc_iq_est;
        g_phyFuns->dc_iq_est = (phy_func_t)measure;
        phy_rx_gain_check(0);
        g_phyFuns->dc_iq_est = (phy_func_t)saved_dc;
    }
    portEXIT_CRITICAL(&guard);
    int64_t elapsed = esp_timer_get_time() - t;
    printf("ASTRA burst %c %u %u %u %lld %lld\n", op, ch, calls, used, t, elapsed);
    if (adc_mode(op)) adc_report();
    if (op == 't') printf("DELAY %d %d\n", (int)delay[0], (int)delay[1]);
    for (unsigned j = 0; j < used; ++j) {
        const observation *s = &data[j];
        printf("IQ %u %u %u %u %u %u %u %u %d %d %u %.7f\n", j,
               (unsigned)(s->t - data[0].t), (unsigned)s->cycles, (unsigned)s->window,
               (unsigned)s->tone, (unsigned)s->gain_in, (unsigned)s->gain_out,
               (unsigned)s->scale, (int)s->i, (int)s->q, (unsigned)s->power, s->phase);
    }
    phy_force_rx_gain(1, 32);
    config_ok(ch);
    vTaskDelay(pdMS_TO_TICKS(100));
}

void app_main(void)
{
    usb_serial_jtag_driver_config_t usb = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
    usb_serial_jtag_vfs_use_driver();
    setvbuf(stdout, NULL, _IOLBF, 0);
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    cfg.nvs_enable = 0;
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_NULL));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(8));
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    printf("ASTRA waiting\n");
    char line[32];
    for (;;) {
        if (fgets(line, sizeof line, stdin) == NULL) {
            clearerr(stdin);
            vTaskDelay(1);
            continue;
        }
        line[strcspn(line, "\r\n")] = 0;
        if (strlen(line) != 8 || strncmp(line, "astra ", 6) ||
            !strchr("shwfrpagzdejkuvxt", line[6]) || !strchr("16", line[7])) continue;
        run(line[6], line[7] - '0');
        printf("ASTRA done\n");
    }
}
