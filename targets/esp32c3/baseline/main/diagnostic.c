/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "esp_chip_info.h"
#include "esp_clk_tree.h"
#include "esp_cpu.h"
#include "esp_efuse.h"
#include "esp_err.h"
#include "esp_check.h"
#include "esp_event.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_ota_ops.h"
#include "esp_partition.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

#ifdef C3_RATE_PROBE
extern esp_err_t rate_probe(void);
#endif
#ifdef C3_REPLACE_SCAN_CHECK_HIDDEN
#include "scan_check_hidden.h"
#endif
#ifdef C3_REPLACE_CHECK_BSS_QUEUE
#include "check_bss_queue.h"
#endif
#ifdef C3_COMPARE_AP_RECORD
#include "scan_record.h"
#endif
#ifdef C3_GETTER_PILOT
#include "scan_getter_probe.h"
#endif
#ifdef C3_PHY_CAL
#include "esp_phy_init.h"
#include "nvs.h"
#include "nvs_flash.h"
#endif

static void print_identity(void)
{
    esp_chip_info_t chip;
    uint32_t cpu_hz = 0;
    uint32_t jedec_id = 0;
    uint32_t physical_size = 0;
    uint32_t configured_size = 0;

    esp_chip_info(&chip);
    esp_err_t clock_result = esp_clk_tree_src_get_freq_hz(
        SOC_MOD_CLK_CPU, ESP_CLK_TREE_SRC_FREQ_PRECISION_EXACT, &cpu_hz);
    esp_err_t id_result = esp_flash_read_id(NULL, &jedec_id);
    esp_err_t physical_result = esp_flash_get_physical_size(NULL, &physical_size);
    esp_err_t configured_result = esp_flash_get_size(NULL, &configured_size);

    printf("IDF=%s model=%d revision=%u.%u cores=%u package_code=%" PRIu32
           " features=0x%08" PRIx32 " reset_reason=%d\n",
           esp_get_idf_version(), chip.model, chip.revision / 100,
           chip.revision % 100, chip.cores, esp_efuse_get_pkg_ver(),
           chip.features, esp_reset_reason());
    printf("CPU configured_hz=%" PRIu32 " (%s) internal_free=%zu internal_largest=%zu\n",
           cpu_hz, esp_err_to_name(clock_result),
           heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
           heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
    printf("FLASH id=0x%06" PRIx32 " (%s) physical_bytes=%" PRIu32
           " (%s) configured_bytes=%" PRIu32 " (%s)\n",
           jedec_id, esp_err_to_name(id_result), physical_size,
           esp_err_to_name(physical_result), configured_size,
           esp_err_to_name(configured_result));
}

static bool check_cpu(void)
{
    // CRC-32/ISO-HDLC known-answer test.
    static const volatile uint8_t vector[] = "123456789";
    uint32_t crc = UINT32_MAX;
    for (size_t i = 0; i < sizeof(vector) - 1; ++i) {
        crc ^= vector[i];
        for (unsigned bit = 0; bit < 8; ++bit) {
            crc = (crc >> 1) ^ (0xedb88320u & (0u - (crc & 1u)));
        }
    }
    crc ^= UINT32_MAX;

    int64_t start_us = esp_timer_get_time();
    uint32_t start_cycles = esp_cpu_get_cycle_count();
    while (esp_timer_get_time() - start_us < 20000) {
        // Keep the core active during the cycle-counter measurement.
    }
    uint32_t cycles = esp_cpu_get_cycle_count() - start_cycles;
    int64_t elapsed_us = esp_timer_get_time() - start_us;
    bool pass = crc == 0xcbf43926u && elapsed_us > 0 && cycles > 0;
    printf("CPU %s crc32=%08" PRIx32 " cycles_per_us=%.2f elapsed_us=%" PRId64 "\n",
           pass ? "PASS" : "FAIL", crc, elapsed_us > 0 ? (double)cycles / elapsed_us : 0,
           elapsed_us);
    return pass;
}

static bool check_ram(void)
{
    const uint32_t patterns[] = {0, UINT32_MAX, 0xaaaaaaaau, 0x55555555u, 0x9e3779b9u};
    // Hold 128 KiB simultaneously while allowing for the scan's fragmented heap.
    const size_t block_bytes = 32 * 1024;
    const size_t block_words = block_bytes / sizeof(uint32_t);
    const uint32_t caps = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
    volatile uint32_t *blocks[4];
    const size_t block_count = sizeof(blocks) / sizeof(blocks[0]);
    for (size_t i = 0; i < block_count; ++i) {
        blocks[i] = heap_caps_malloc(block_bytes, caps);
        if (blocks[i] == NULL) {
            printf("RAM FAIL could not allocate block %zu/%zu free=%zu largest=%zu\n",
                   i + 1, block_count, heap_caps_get_free_size(caps),
                   heap_caps_get_largest_free_block(caps));
            while (i > 0) {
                heap_caps_free((void *)blocks[--i]);
            }
            return false;
        }
    }

    const size_t words = block_count * block_words;
    bool pass = true;
    for (size_t p = 0; p < sizeof(patterns) / sizeof(patterns[0]) && pass; ++p) {
        for (size_t i = 0; i < words; ++i) {
            blocks[i / block_words][i % block_words] =
                p == 4 ? patterns[p] * (uint32_t)i : patterns[p];
        }
        for (size_t i = 0; i < words; ++i) {
            uint32_t expected = p == 4 ? patterns[p] * (uint32_t)i : patterns[p];
            uint32_t actual = blocks[i / block_words][i % block_words];
            if (actual != expected) {
                printf("RAM FAIL pattern=%zu word=%zu expected=%08" PRIx32
                       " actual=%08" PRIx32 "\n", p, i, expected, actual);
                pass = false;
                break;
            }
        }
    }
    for (size_t i = 0; i < block_count; ++i) {
        heap_caps_free((void *)blocks[i]);
    }
    if (pass) {
        printf("RAM PASS bytes=%zu patterns=5 blocks=%zu\n", block_count * block_bytes, block_count);
    }
    return pass;
}

static bool check_flash(void)
{
    static uint8_t buffer[4096];
    const esp_partition_t *app = esp_ota_get_running_partition();
    const void *mapped;
    esp_partition_mmap_handle_t handle;
    if (app == NULL) {
        puts("FLASH READ FAIL running partition unavailable");
        return false;
    }
    esp_err_t err = esp_partition_mmap(app, 0, sizeof(buffer),
                                     ESP_PARTITION_MMAP_DATA, &mapped, &handle);
    if (err != ESP_OK) {
        printf("FLASH READ FAIL mmap=%s\n", esp_err_to_name(err));
        return false;
    }

    unsigned reads = 0;
    int64_t start = esp_timer_get_time();
    for (; reads < 32; ++reads) {
        err = esp_partition_read(app, 0, buffer, sizeof(buffer));
        if (err != ESP_OK || memcmp(buffer, mapped, sizeof(buffer)) != 0) {
            break;
        }
    }
    int64_t elapsed = esp_timer_get_time() - start;
    esp_partition_munmap(handle);
    bool pass = reads == 32 && buffer[0] == 0xe9;
    printf("FLASH READ %s matches=%u/32 bytes_per_read=%zu image_magic=0x%02x"
           " read_status=%s elapsed_us=%" PRId64 "\n",
           pass ? "PASS" : "FAIL", reads, sizeof(buffer), buffer[0], esp_err_to_name(err),
           elapsed);
    return pass;
}

enum { CAPTURE_MS = 1000, MAX_BEACONS = 16, MAX_FRAME_BYTES = 2352 };

typedef struct {
    uint16_t length;
    int8_t rssi;
    uint8_t channel;
    uint32_t timestamp;
    uint8_t bytes[MAX_FRAME_BYTES];
} beacon_t;

static QueueHandle_t beacons;
static beacon_t received;
static uint8_t seen_bssids[MAX_BEACONS][6];
static size_t seen_count;

static void receive_beacon(void *buffer, wifi_promiscuous_pkt_type_t type)
{
    if (type != WIFI_PKT_MGMT || seen_count == MAX_BEACONS) {
        return;
    }
    const wifi_promiscuous_pkt_t *packet = buffer;
    const uint8_t *frame = packet->payload;
    size_t length = packet->rx_ctrl.sig_len;
    // 24-byte management header, 12 fixed beacon bytes, and 4-byte FCS.
    if (packet->rx_ctrl.rx_state != 0 || length < 40 || length > MAX_FRAME_BYTES ||
        frame[0] != 0x80) {
        return;
    }
    const uint8_t *bssid = frame + 16;
    for (size_t i = 0; i < seen_count; ++i) {
        if (memcmp(seen_bssids[i], bssid, sizeof(seen_bssids[i])) == 0) {
            return;
        }
    }
    received.length = length;
    received.rssi = packet->rx_ctrl.rssi;
    received.channel = packet->rx_ctrl.channel;
    received.timestamp = packet->rx_ctrl.timestamp;
    memcpy(received.bytes, frame, length);
    if (xQueueSend(beacons, &received, 0) == pdTRUE) {
        memcpy(seen_bssids[seen_count++], bssid, sizeof(seen_bssids[0]));
    }
}

static void print_hex(const uint8_t *bytes, size_t length)
{
    static const char digits[] = "0123456789abcdef";
    for (size_t i = 0; i < length; ++i) {
        putchar(digits[bytes[i] >> 4]);
        putchar(digits[bytes[i] & 15]);
    }
}

/* Other BSSes' identities never leave the board: BEACON, STOCK and SCANPROF records print the
 * BSSID, SSID and frame bytes only for the rig's own BSSes (C3_AP_BSSID, or one of the SSIDs this
 * image was built for). Every other BSS is reported by channel (and, for scan profiles, by index and
 * RSSI, which the eviction comparison ranks) without identity. */
static const uint8_t own_bssid[6] = {C3_AP_BSSID_BYTES};
static const char *const own_ssids[] = {
    C3_AP_SSID, C3_PROBE_SSID,
#ifdef C3_SCAN_PROFILES
    C3_OWE_OPEN_SSID, C3_OWE_SSID,
#endif
};

static bool own_bss(const uint8_t *bssid, const uint8_t *ssid, size_t ssid_len)
{
    if (memcmp(bssid, own_bssid, sizeof(own_bssid)) == 0) {
        return true;
    }
#ifdef C3_OWE_BSSID_BYTES
    /* The rig's hidden OWE BSS: its beacons and scan records carry no SSID to match. */
    static const uint8_t own_owe_bssid[6] = {C3_OWE_BSSID_BYTES};
    if (memcmp(bssid, own_owe_bssid, sizeof(own_owe_bssid)) == 0) {
        return true;
    }
#endif
    for (size_t i = 0; i < sizeof(own_ssids) / sizeof(own_ssids[0]); ++i) {
        size_t len = strlen(own_ssids[i]);
        if (len && len == ssid_len && memcmp(ssid, own_ssids[i], len) == 0) {
            return true;
        }
    }
    return false;
}

/* Count of other BSSes per channel (1..14; 0 for anything else), printed as one line per channel. */
static void print_other_counts(const char *tag, const uint16_t counts[15])
{
    for (unsigned channel = 0; channel < 15; ++channel) {
        if (counts[channel]) {
            printf("%s other count=%u channel=%u\n", tag, counts[channel], channel);
        }
    }
}

static uint8_t channel_slot(unsigned channel)
{
    return channel >= 1 && channel <= 14 ? channel : 0;
}

static esp_err_t capture_beacons(void)
{
    uint16_t others[15] = {0};
    static beacon_t sample;
    const wifi_promiscuous_filter_t filter = { .filter_mask = WIFI_PROMIS_FILTER_MASK_MGMT };
    ESP_RETURN_ON_ERROR(esp_wifi_set_channel(C3_SCAN_CHANNEL, WIFI_SECOND_CHAN_NONE), "capture", "channel");
    ESP_RETURN_ON_ERROR(esp_wifi_set_promiscuous_filter(&filter), "capture", "filter");
    ESP_RETURN_ON_ERROR(esp_wifi_set_promiscuous_rx_cb(receive_beacon), "capture", "callback");
    seen_count = 0;
    ESP_RETURN_ON_ERROR(esp_wifi_set_promiscuous(true), "capture", "enable");
    vTaskDelay(pdMS_TO_TICKS(CAPTURE_MS));
    ESP_RETURN_ON_ERROR(esp_wifi_set_promiscuous(false), "capture", "disable");

    while (xQueueReceive(beacons, &sample, 0) == pdTRUE) {
        // Management header (24) and fixed beacon fields (12), then the SSID element (id 0).
        const uint8_t *ssid = NULL;
        size_t ssid_len = 0;
        if (sample.length >= 38 && sample.bytes[36] == 0 && 38u + sample.bytes[37] <= sample.length) {
            ssid = sample.bytes + 38;
            ssid_len = sample.bytes[37];
        }
        if (!own_bss(sample.bytes + 16, ssid, ssid_len)) {
            others[channel_slot(sample.channel)]++;
            continue;
        }
        printf("BEACON channel=%u rssi=%d timestamp_us=%" PRIu32 " sig_len=%u frame_hex=",
               sample.channel, sample.rssi, sample.timestamp, sample.length);
        print_hex(sample.bytes, sample.length);
        putchar('\n');
    }
    print_other_counts("BEACON", others);
    return ESP_OK;
}

static esp_err_t print_stock_scan(uint16_t *found)
{
    const wifi_scan_config_t scan = {
        .channel = C3_SCAN_CHANNEL,
        .show_hidden = true,
        .scan_type = WIFI_SCAN_TYPE_PASSIVE,
        .scan_time.passive = CAPTURE_MS,
    };
#ifdef C3_REPLACE_CHECK_BSS_QUEUE
    if (!check_bss_queue_self_test(false, false)) {
        return ESP_FAIL;
    }
    uint32_t before_scan = check_bss_queue_call_count();
#endif
    esp_err_t err = esp_wifi_scan_start(&scan, true);
    ESP_RETURN_ON_ERROR(err, "capture", "scan");
#ifdef C3_REPLACE_CHECK_BSS_QUEUE
    uint32_t calls = check_bss_queue_call_count() - before_scan;
    printf("BSS ABI stock_scan_calls=%" PRIu32 "\n", calls);
    const bool require_later = true;
    if (!check_bss_queue_self_test(true, require_later) || calls == 0) {
        esp_wifi_clear_ap_list();
        return ESP_FAIL;
    }
#endif
    err = esp_wifi_scan_get_ap_num(found);
#ifdef C3_COMPARE_AP_RECORD
    scan_record_reset();
#endif
    uint16_t others[15] = {0};
    for (uint16_t i = 0; err == ESP_OK && i < *found; ++i) {
        wifi_ap_record_t ap;
        err = esp_wifi_scan_get_ap_record(&ap);
        if (err == ESP_OK && !own_bss(ap.bssid, ap.ssid, strnlen((const char *)ap.ssid, sizeof(ap.ssid)))) {
            others[channel_slot(ap.primary)]++;
        } else if (err == ESP_OK) {
            fputs("STOCK bssid=", stdout);
            print_hex(ap.bssid, sizeof(ap.bssid));
            fputs(" ssid_hex=", stdout);
            print_hex(ap.ssid, strnlen((const char *)ap.ssid, sizeof(ap.ssid)));
            printf(" channel=%u rssi=%d authmode=%d pairwise=%d group=%d\n",
                   ap.primary, ap.rssi, ap.authmode, ap.pairwise_cipher, ap.group_cipher);
        }
    }
    print_other_counts("STOCK", others);
#ifdef C3_COMPARE_AP_RECORD
    if (err == ESP_OK && !scan_record_report()) {
        err = ESP_FAIL;
    }
#endif
    esp_err_t clear_err = esp_wifi_clear_ap_list();
    return err == ESP_OK ? clear_err : err;
}

#ifdef C3_SCAN_PROFILES
/*
 * SCANPROF: scan profiles for the board comparison of retail and C scan handling
 * (tools/verify-scan-profiles.py). Every profile scans only C3_SCAN_CHANNEL and prints
 * its whole result list in queue order. After a plain passive show_hidden scan the station
 * is configured for the rig's open OWE-transition SSID with OWE enabled (when the rig has
 * the pair), so the transition elements of both BSSes are parsed; the configuration is
 * restored before the later workloads.
 */
enum { PROFILE_ACTIVE_MIN_MS = 120, PROFILE_ACTIVE_MAX_MS = 300, PROFILE_PASSIVE_MS = 600,
       PROFILE_EVICTION_CAP = 2 };

static uint8_t profile_ap_ssid[] = C3_AP_SSID;
static uint8_t profile_owe_ssid[] = C3_OWE_SSID;

/*
 * A specific-SSID scan sends one probe request per channel visit, and the rig's hidden BSS
 * answers it on the air only most of the time (job 20261128T181227-e58da1: the sniffer saw a
 * probe request and no response). Such a profile repeats the scan, up to empty_retries more
 * times, while it finds nothing, in both images; each repeat prints a SCANPROF retry line.
 */
static esp_err_t scan_profile_retrying(const char *name, wifi_scan_config_t config, unsigned empty_retries)
{
    config.channel = C3_SCAN_CHANNEL;
    if (config.scan_type == WIFI_SCAN_TYPE_ACTIVE) {
        config.scan_time.active.min = PROFILE_ACTIVE_MIN_MS;
        config.scan_time.active.max = PROFILE_ACTIVE_MAX_MS;
    } else {
        config.scan_time.passive = PROFILE_PASSIVE_MS;
    }
    printf("SCANPROF begin profile=%s type=%s show_hidden=%d cap=%u ssid_hex=", name,
           config.scan_type == WIFI_SCAN_TYPE_ACTIVE ? "active" : "passive", config.show_hidden,
           config.max_scan_ap_num);
    if (config.ssid) {
        print_hex(config.ssid, strlen((const char *)config.ssid));
    }
    putchar('\n');
    esp_err_t err = esp_wifi_scan_start(&config, true);
    uint16_t count = 0, records = 0;
    if (err == ESP_OK) {
        err = esp_wifi_scan_get_ap_num(&count);
    }
    for (unsigned attempt = 1; err == ESP_OK && count == 0 && attempt <= empty_retries; ++attempt) {
        printf("SCANPROF retry profile=%s attempt=%u previous_count=0\n", name, attempt + 1);
        err = esp_wifi_clear_ap_list();
        if (err == ESP_OK) {
            err = esp_wifi_scan_start(&config, true);
        }
        if (err == ESP_OK) {
            err = esp_wifi_scan_get_ap_num(&count);
        }
    }
    for (uint16_t i = 0; err == ESP_OK && i < count; ++i) {
        wifi_ap_record_t ap;
        err = esp_wifi_scan_get_ap_record(&ap);
        if (err == ESP_OK && !own_bss(ap.bssid, ap.ssid, strnlen((const char *)ap.ssid, sizeof(ap.ssid)))) {
            printf("SCANPROF ap profile=%s index=%u other channel=%u rssi=%d\n", name, i, ap.primary, ap.rssi);
            records++;
        } else if (err == ESP_OK) {
            printf("SCANPROF ap profile=%s index=%u bssid=", name, i);
            print_hex(ap.bssid, sizeof(ap.bssid));
            fputs(" ssid_hex=", stdout);
            print_hex(ap.ssid, strnlen((const char *)ap.ssid, sizeof(ap.ssid)));
            printf(" channel=%u rssi=%d authmode=%d pairwise=%d group=%d\n",
                   ap.primary, ap.rssi, ap.authmode, ap.pairwise_cipher, ap.group_cipher);
            records++;
        }
    }
    printf("SCANPROF end profile=%s count=%u records=%u status=%s\n", name, count, records,
           esp_err_to_name(err));
    esp_err_t clear_err = esp_wifi_clear_ap_list();
    return err == ESP_OK ? clear_err : err;
}

static esp_err_t scan_profile(const char *name, wifi_scan_config_t config)
{
    return scan_profile_retrying(name, config, 0);
}

enum { PROFILE_SPECIFIC_EMPTY_RETRIES = 2 };

static esp_err_t run_scan_profiles(void)
{
    static wifi_config_t saved, station;
    ESP_RETURN_ON_ERROR(esp_wifi_get_config(WIFI_IF_STA, &saved), "scanprof", "get config");
    const wifi_scan_config_t passive = {.scan_type = WIFI_SCAN_TYPE_PASSIVE};
    const wifi_scan_config_t active = {.scan_type = WIFI_SCAN_TYPE_ACTIVE};
    wifi_scan_config_t config = passive;
    config.show_hidden = true;
    esp_err_t err = scan_profile("passive_hidden_plain", config);

    const char open_ssid[] = C3_OWE_OPEN_SSID;
    if (err == ESP_OK && open_ssid[0]) {
        station = saved;
        memset(&station.sta, 0, sizeof(station.sta));
        _Static_assert(sizeof(open_ssid) <= sizeof(station.sta.ssid) + 1, "C3_OWE_OPEN_SSID is too long");
        memcpy(station.sta.ssid, open_ssid, strlen(open_ssid));
        station.sta.owe_enabled = 1;
        err = esp_wifi_set_config(WIFI_IF_STA, &station);
        printf("SCANPROF station owe_enabled=1 ssid_hex=");
        print_hex(station.sta.ssid, strnlen((const char *)station.sta.ssid, sizeof(station.sta.ssid)));
        printf(" status=%s\n", esp_err_to_name(err));
    } else if (err == ESP_OK) {
        puts("SCANPROF station owe_enabled=0 reason=no-owe-pair-configured");
    }
    if (err == ESP_OK) {
        config = active;
        config.show_hidden = true;
        err = scan_profile("active_wildcard", config);
    }
    if (err == ESP_OK) {
        config = active;
        config.ssid = profile_ap_ssid;
        err = scan_profile_retrying("active_specific_ap", config, PROFILE_SPECIFIC_EMPTY_RETRIES);
    }
    if (err == ESP_OK && profile_owe_ssid[0]) {
        config = active;
        config.ssid = profile_owe_ssid;
        err = scan_profile_retrying("active_specific_owe", config, PROFILE_SPECIFIC_EMPTY_RETRIES);
    }
    if (err == ESP_OK) {
        err = scan_profile("passive_visible", passive);
    }
    if (err == ESP_OK) {
        config = passive;
        config.show_hidden = true;
        err = scan_profile("passive_hidden", config);
    }
    if (err == ESP_OK) {
        config = passive;
        config.max_scan_ap_num = PROFILE_EVICTION_CAP;
        err = scan_profile("eviction", config);
    }
    esp_err_t restore_err = esp_wifi_set_config(WIFI_IF_STA, &saved);
    printf("SCANPROF done status=%s restore=%s\n", esp_err_to_name(err), esp_err_to_name(restore_err));
    return err == ESP_OK ? restore_err : err;
}
#endif

#ifdef C3_PHY_CAL
/* C3_PHY_CAL (opt-in, evidence/c3-snowball-08/libphy): with CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE,
 * ESP-IDF loads PHY calibration data from NVS at PHY init and stores it after a full calibration; that
 * needs NVS initialised before Wi-Fi starts. C3_PHY_CAL_ERASE erases the stored data once through the
 * public esp_phy_erase_cal_data_in_nvs(), on the first boot only (marker in our own namespace), so
 * that boot calibrates fully and stores, and the next boot takes the stored-data path. */
static void phy_cal_prepare(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        err = nvs_flash_erase();
        if (err == ESP_OK)
            err = nvs_flash_init();
    }
    printf("PHYCAL nvs_init=%s\n", esp_err_to_name(err));
#ifdef C3_PHY_CAL_ERASE
    nvs_handle_t handle;
    uint8_t done = 0;
    err = nvs_open("c3phycal", NVS_READWRITE, &handle);
    if (err == ESP_OK) {
        nvs_get_u8(handle, "erased", &done);
        if (done) {
            puts("PHYCAL erase=skipped (already erased on an earlier boot)");
        } else {
            esp_err_t erase = esp_phy_erase_cal_data_in_nvs();
            err = nvs_set_u8(handle, "erased", 1);
            if (err == ESP_OK)
                err = nvs_commit(handle);
            printf("PHYCAL erase=%s marker=%s\n", esp_err_to_name(erase), esp_err_to_name(err));
        }
        nvs_close(handle);
    } else {
        printf("PHYCAL erase=not-run nvs_open=%s\n", esp_err_to_name(err));
    }
#endif
}
#endif

static bool check_wifi(void)
{
#ifdef C3_PHY_CAL
    phy_cal_prepare();
#endif
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
#ifdef C3_GETTER_PILOT
    scan_getter_probe_init(&init);
#endif
    init.nvs_enable = 0;
    beacons = xQueueCreate(MAX_BEACONS, sizeof(beacon_t));
    if (beacons == NULL) {
        puts("WIFI FAIL allocating beacon queue");
        return false;
    }
    uint16_t found = 0;
    esp_err_t err = esp_event_loop_create_default();
    if (err == ESP_OK) {
        err = esp_wifi_init(&init);
        if (err == ESP_OK) {
            err = esp_wifi_set_mode(WIFI_MODE_STA);
            if (err == ESP_OK) {
                err = esp_wifi_start();
                if (err == ESP_OK) {
                    err = esp_wifi_set_ps(WIFI_PS_NONE);
#ifndef C3_MESH_SCENARIOS  // no beacon capture or scan: nothing foreign is logged in the mesh rounds
                    if (err == ESP_OK) {
                        err = capture_beacons();
                    }
                    if (err == ESP_OK) {
#ifdef C3_REPLACE_SCAN_CHECK_HIDDEN
                        uint32_t before_scan = scan_check_hidden_call_count();
#endif
                        err = print_stock_scan(&found);
#ifdef C3_REPLACE_SCAN_CHECK_HIDDEN
                        uint32_t calls = scan_check_hidden_call_count() - before_scan;
                        printf("HIDDEN ABI stock_scan_calls=%" PRIu32 "\n", calls);
                        if (err == ESP_OK && calls == 0) {
                            err = ESP_FAIL;
                        }
#endif
                    }
#else
                    (void)capture_beacons; (void)print_stock_scan; (void)found;
#endif  // C3_MESH_SCENARIOS
#ifdef C3_GETTER_PILOT
                    if (err == ESP_OK) {
                        printf("GETTER PILOT image=%s\n", C3_GETTER_PILOT);
                        if (!scan_getter_probe_run()) {
                            err = ESP_FAIL;
                        }
                    }
#endif
#if defined(C3_SCAN_PROFILES) && !defined(C3_MESH_SCENARIOS)
                    if (err == ESP_OK) {
                        err = run_scan_profiles();
                    }
#elif defined(C3_SCAN_PROFILES)
                    (void)run_scan_profiles;
#endif
#ifdef C3_RATE_PROBE
                    if (err == ESP_OK) {
                        err = rate_probe();
                    }
#endif
                    esp_wifi_stop();
                }
            }
            esp_wifi_deinit();
        }
        esp_event_loop_delete_default();
    }
    vQueueDelete(beacons);
    printf("WIFI %s passive_ap_count=%u status=%s\n",
           err != ESP_OK ? "FAIL" : found > 0 ? "PASS" : "INCONCLUSIVE",
           found, esp_err_to_name(err));
    return err == ESP_OK;
}

void app_main(void)
{
    // Give the USB serial monitor time to attach after a reset.
    vTaskDelay(pdMS_TO_TICKS(2000));
#ifdef C3_REPLACE_SCAN_CHECK_HIDDEN
    if (!check_scan_check_hidden()) {
        puts("=== diagnostic failed ===");
        return;
    }
#endif
    for (;;) {
        puts("\n=== ESP32-C3 diagnostic ===");
        print_identity();
        bool cpu_ok = check_cpu();
        bool ram_ok = check_ram();
        bool flash_ok = check_flash();
        bool wifi_ok = check_wifi();
        printf("=== diagnostic %s ===\n", cpu_ok && ram_ok && flash_ok && wifi_ok
               ? "finished without test errors" : "failed");
#ifdef C3_MESH_SCENARIOS
        // One run only, then stay silent (Wi-Fi is deinitialised) until the host parks the board.
        puts("=== mesh scenario done ===");
        for (;;) {
            vTaskDelay(pdMS_TO_TICKS(60000));
        }
#endif
        vTaskDelay(pdMS_TO_TICKS(15000));
    }
}
