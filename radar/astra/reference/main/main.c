/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
// Two board comparison. No scan, association, promiscuous mode or raw TX.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "esp_cpu.h"
#include "esp_event.h"
#include "esp_now.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "esp_idf_version.h"
#include "pair.h"
#include "phy/phy_funcs.h"

#if !CONFIG_IDF_TARGET_ESP32C3 || ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(6, 1, 1)
#error "Only tested on the pinned ESP32-C3 PHY"
#endif
#if CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ != 160 || CONFIG_ESP_PHY_MAX_WIFI_TX_POWER != 10 || CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE
#error "Use the supplied clock, power and volatile calibration settings"
#endif

extern int esp_wifi_internal_set_retry_counter(uint8_t, uint8_t);
extern uint32_t phy_force_rx_gain(uint32_t, uint32_t);
extern uint32_t phy_fft_scale_force(uint32_t, uint32_t);
#define REG32(address) (*(volatile uint32_t *)(address))
#define FE(off) REG32(0x60006000u + (off))
#define GAIN (REG32(0x6001c02cu) >> 23)
#define SCALE ((REG32(0x6001cc00u) >> 19) & 511u)
#define MAC_US REG32(0x60035000u)
#define CHANNEL 1
#define LIMIT 8
static const uint8_t reference[48] = "astra reference";
static bool sender;
static unsigned sent;
static volatile unsigned received, tx_done;
static volatile uint32_t rx_time, rx_callback, tx_time, rx_gain, rx_fft, rx_len, rx_rate, tx_rate;
static volatile int rx_rssi;
static unsigned gain = 32;
static portMUX_TYPE guard = portMUX_INITIALIZER_UNLOCKED;

static bool locked(void)
{
    return GAIN == (gain * 2 + 1) && SCALE == 1;
}

static bool configure(void)
{
    int8_t power = 0;
    uint8_t ch = 0;
    wifi_second_chan_t second = (wifi_second_chan_t)0xff;
    phy_force_rx_gain(1, gain);
    phy_fft_scale_force(1, 0);
    ESP_ERROR_CHECK(esp_wifi_get_max_tx_power(&power));
    ESP_ERROR_CHECK(esp_wifi_get_channel(&ch, &second));
    printf("REF cfg role=%c ch=%u side=%u qdbm=%d gain=%u fft=%u sent=%u\n",
           sender ? 's' : 'w', ch, (unsigned)second, power, (unsigned)GAIN, (unsigned)SCALE, sent);
    return ch == CHANNEL && second == WIFI_SECOND_CHAN_NONE && power == 40 && locked();
}

static void on_receive(const esp_now_recv_info_t *info, const uint8_t *data, int len)
{
    uint32_t now = MAC_US;
    if (len != sizeof reference || memcmp(info->src_addr, source, 6) ||
        memcmp(info->des_addr, witness, 6) || memcmp(data, reference, sizeof reference)) return;
    const wifi_pkt_rx_ctrl_t *r = info->rx_ctrl;
    if (r->channel != CHANNEL || r->rx_state) return;
    uint32_t word;
    memcpy(&word, (const uint8_t *)r + 20, sizeof word);
    rx_time = r->timestamp;
    rx_callback = now;
    rx_gain = word >> 24;
    rx_fft = (word >> 16) & 255;
    rx_len = r->sig_len;
    rx_rate = r->rate;
    rx_rssi = r->rssi;
    received++;
}

static void on_send(const esp_now_send_info_t *info, esp_now_send_status_t status)
{
    tx_time = MAC_US;
    tx_rate = info->rate;
    tx_done = status == ESP_NOW_SEND_SUCCESS ? 1 : 2;
}

// The full send-to-callback time includes backoff, MAC retries and ACK.
static bool send_one(void)
{
    if (sent >= LIMIT) return false;
    tx_done = 0;
    sent++;
    uint32_t start = MAC_US;
    int64_t deadline = esp_timer_get_time() + 150000;
    esp_err_t rc = esp_now_send(witness, reference, sizeof reference);
    while (!rc && !tx_done && esp_timer_get_time() < deadline) {}
    unsigned elapsed = (tx_done ? tx_time : MAC_US) - start;
    printf("REF sent id=%u rc=%d result=%u rate=%u elapsed=%u\n",
           sent, rc, tx_done, (unsigned)tx_rate, elapsed);
    if (rc || tx_done != 1 || !elapsed || elapsed > 9000 || tx_rate != WIFI_PHY_RATE_1M_L) {
        sent = LIMIT;
        return false;
    }
    return true;
}

// Integrate power only. Follow the C3 front-end window setup without the
// library's gain trigger. Restore both registers and time out on stale done.
typedef struct { uint32_t at, power; } bin;
#define N 1024
static int32_t phase_i, phase_q;
static bin recent[N];
static unsigned total, errors;

static void integrate(void)
{
    portENTER_CRITICAL(&guard);
    uint32_t t = esp_cpu_get_cycle_count();
    uint32_t ctl = FE(0x140), cfg = FE(0x144);
    FE(0x140) = (ctl & ~0x0c000000u) | 0x04000000u;
    uint32_t window = (cfg & ~0x19ffffu) | 0x100000u | (1023u << 2);
    FE(0x144) = window | 1;
    while (esp_cpu_get_cycle_count() - t < 200) {}
    bool clear = !(FE(0x174) & 0x10000u);
    uint32_t at = MAC_US;
    FE(0x144) = window | 3;
    while (!(FE(0x174) & 0x10000u) && esp_cpu_get_cycle_count() - t < 160*40) {}
    uint32_t power = FE(0x164);
    bool ok = clear && (FE(0x174) & 0x10000u) && locked() && MAC_US - at >= 10;
    if (sender && ok) {
        phase_i = (int32_t)(FE(0x148) + FE(0x154));
        phase_q = (int32_t)(FE(0x150) - FE(0x14c));
    }
    FE(0x144) = cfg;
    FE(0x140) = ctl;
    portEXIT_CRITICAL(&guard);
    if (ok) recent[total++ % N] = (bin){at, power};
    else ++errors;
}

static int ascending(const void *a, const void *b)
{
    uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b;
    return (x > y) - (x < y);
}

static void summary(const char *label, uint32_t start, unsigned width)
{
    static uint32_t p[N];
    unsigned count = 0;
    for (unsigned i = 0; i < total && i < N; ++i)
        if (recent[i].at - start < width) p[count++] = recent[i].power;
    printf("REF %s n=%u", label, count);
    if (count) {
        qsort(p, count, sizeof *p, ascending);
        printf(" lo=%u med=%u hi=%u", (unsigned)p[0], (unsigned)p[count/2], (unsigned)p[count-1]);
    }
    printf("\n");
    memset(p, 0, sizeof p);
}

// We use the same first calibration tone as the internal experiment.
// Keep the chip in the library's loopback throughout. Never select test TX.
#define OFFSET 60000u
#define HOLD 4400u
extern uint32_t phy_rx_gain_check(uint32_t);
extern uint32_t stop_tx_tone(uint32_t);
typedef uint32_t (*dc_fn)(uint32_t, uint32_t, int32_t *);
static dc_fn saved_dc;
static unsigned pulses, at_us, held_us, tone_word, sample_us;
static bool marker_ok;

static uint32_t hold_first(uint32_t mode, uint32_t count, int32_t *result)
{
    if (mode == 1 && count == 4096 && (FE(0x40) & (1u << 18))) {
        const uint32_t start = esp_cpu_get_cycle_count();
        if (pulses++ == 0 && FE(0x40) == 0x20070020u && (FE(0x50) & 3) == 0) {
            tone_word = FE(0x40);
            at_us = MAC_US - tx_time;
            // Bounded IQ window at a fixed time. No polling vendor calls
            // during the hold. Never read IQ at the independent witness.
            while (esp_cpu_get_cycle_count() - start < 160u * 2500) {}
            sample_us = (esp_cpu_get_cycle_count() - start) / 160;
            integrate();
            while (esp_cpu_get_cycle_count() - start < 160u * HOLD) {}
            held_us = (esp_cpu_get_cycle_count() - start) / 160;
        }
        // End even the library's brief second tone before the original
        // estimator, which can wait indefinitely. Discard its calibration.
        stop_tx_tone(1);
    }
    return saved_dc(mode, count, result);
}

static void calibration(void)
{
    sent = LIMIT;
    gain = 32;
    phy_force_rx_gain(1, gain);
    phy_fft_scale_force(1, 0);
    if (!locked() || (FE(0x40) & (1u << 18))) return;
    portENTER_CRITICAL(&guard);
    saved_dc = (dc_fn)g_phyFuns->dc_iq_est;
    g_phyFuns->dc_iq_est = (phy_func_t)hold_first;
    uint32_t t = esp_cpu_get_cycle_count();
    phy_rx_gain_check(0);
    unsigned duration = (esp_cpu_get_cycle_count() - t) / 160;
    g_phyFuns->dc_iq_est = (phy_func_t)saved_dc;
    stop_tx_tone(1);
    portEXIT_CRITICAL(&guard);
    printf("REF loopback calls=%u tone=%u at=%u hold=%u entire=%u off=%u sample=%u i=%d q=%d ok=%u\n",
           pulses, tone_word, at_us, held_us, duration, (unsigned)!(FE(0x40) & (1u << 18)),
           sample_us, (int)phase_i, (int)phase_q, total == 1 && !errors);
}

// Dry run uses a second ordinary packet. A comparison requires a completed
// dry run in this boot, explicit host command and a fresh acknowledged frame.
static void timed(bool dry)
{
    if (gain != 79 || (!dry && !marker_ok) || sent > LIMIT - 2) return;
    marker_ok = false;
    if (!send_one()) return;
    int64_t until = esp_timer_get_time() + OFFSET + 1000;
    while (MAC_US - tx_time < OFFSET && esp_timer_get_time() < until) {}
    if (MAC_US - tx_time < OFFSET || MAC_US - tx_time > OFFSET + 50 || !locked()) return;
    if (dry) marker_ok = send_one();
    else calibration();
}

static void announce_frame(void)
{
    printf("REF match delay=%u gain=%u fft=%u len=%u rate=%u rssi=%d\n",
           (unsigned)(rx_callback - rx_time), (unsigned)rx_gain, (unsigned)rx_fft,
           (unsigned)rx_len, (unsigned)rx_rate, rx_rssi);
    summary("prior", rx_time - 1500, 1000);
    summary("frame", rx_time + 64, 600);
}

static void listen(bool wait)
{
    total = errors = received = 0;
    printf("REF ready\n");
    int64_t deadline = esp_timer_get_time() + (wait ? 90000 : 3500);
    while (!received && esp_timer_get_time() < deadline && errors < 8) integrate();
    printf("REF stats own=%u bins=%u errors=%u\n", received, total, errors);
    if (received == 1 && !errors) {
        uint32_t target = rx_callback + OFFSET;
        announce_frame();
        total = errors = received = 0;
        deadline = esp_timer_get_time() + OFFSET + 10000;
        while ((int32_t)(MAC_US - target) < -4000 && esp_timer_get_time() < deadline) {}
        while ((int32_t)(MAC_US - target) < 9000 && esp_timer_get_time() < deadline && errors < 8)
            integrate();
        printf("REF gated own=%u bins=%u errors=%u locked=%u\n", received, total, errors, locked());
        if (received == 1) {
            printf("REF marker offset=%d\n", (int)(rx_time-target));
            announce_frame();
        }
        summary("before", target - 3000, 2000);
        summary("early", target + 1000, 1000);
        summary("middle", target + 2000, 1000);
        summary("late", target + 3000, 1000);
        summary("after", target + 6000, 2000);
    } else if (!wait && total) summary("quiet", recent[(total-1)%N].at-3000, 3001);
    memset(recent, 0, sizeof recent);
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
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    uint8_t own[6];
    ESP_ERROR_CHECK(esp_wifi_get_mac(WIFI_IF_STA, own));
    sender = !memcmp(own, source, 6);
    if ((!sender && memcmp(own, witness, 6)) || !memcmp(source, witness, 6) ||
        (witness[0] & 1) || (source[0] & 1)) return;
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_max_tx_power(40));
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    ESP_ERROR_CHECK(esp_wifi_set_channel(CHANNEL, WIFI_SECOND_CHAN_NONE));
    ESP_ERROR_CHECK(esp_now_init());
    if (sender) {
        ESP_ERROR_CHECK(esp_wifi_internal_set_retry_counter(1, 1));
        esp_now_peer_info_t peer = {.channel=CHANNEL, .ifidx=WIFI_IF_STA};
        memcpy(peer.peer_addr, witness, 6);
        ESP_ERROR_CHECK(esp_now_add_peer(&peer));
        esp_now_rate_config_t rate = {.phymode=WIFI_PHY_MODE_11B, .rate=WIFI_PHY_RATE_1M_L};
        ESP_ERROR_CHECK(esp_now_set_peer_rate_config(witness, &rate));
        ESP_ERROR_CHECK(esp_now_register_send_cb(on_send));
    } else ESP_ERROR_CHECK(esp_now_register_recv_cb(on_receive));
    char line[32], op[12], extra;
    unsigned index;
    for (;;) {
        if (!fgets(line, sizeof line, stdin)) { clearerr(stdin); vTaskDelay(1); continue; }
        if (sscanf(line, "ref %11s %u %c", op, &index, &extra) != 2 || index > 79) continue;
        gain = index;
        if (!configure()) printf("REF rejected\n");
        else if (sender && !strcmp(op, "dry")) timed(true);
        else if (sender && !strcmp(op, "compare")) timed(false);
        else if (sender && !strcmp(op, "frame")) send_one();
        else if (!sender && !strcmp(op, "listen")) listen(true);
        else if (!sender && !strcmp(op, "idle")) listen(false);
        else if (strcmp(op, "check")) printf("REF rejected\n");
        printf("REF done\n");
        vTaskDelay(pdMS_TO_TICKS(250));
    }
}
