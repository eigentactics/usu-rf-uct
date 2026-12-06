# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Read the chip and flash size an ESP-IDF app image was built for, from its image header.

esp_image_header_t (bootloader_support/include/esp_app_format.h): magic 0xE9 at byte 0, the
flash size in the high nibble of byte 3 (spi_size; esptool's FLASH_SIZES order), and the
esp_chip_id_t at bytes 12-13. boardq and capture-passive-pair.py use it to refuse an image
built for another chip (a C3 image submitted to an S3 rig) or for more flash than the board has.
"""
from pathlib import Path

MAGIC = 0xE9
# esp_chip_id_t values; the rigs only carry these two.
CHIP_IDS = {"esp32c3": 5, "esp32s3": 9}
FLASH_SIZES = ("1MB", "2MB", "4MB", "8MB", "16MB", "32MB", "64MB", "128MB")


def header(path):
    """(chip, flash size) for an app image; chip is a name, or "chip id N" for other chips.

    Raises ValueError when the file is not an ESP app image."""
    head = Path(path).read_bytes()[:24]
    if len(head) < 24 or head[0] != MAGIC:
        raise ValueError("not an ESP app image (no 0xE9 header)")
    chip_id = int.from_bytes(head[12:14], "little")
    chip = next((name for name, value in CHIP_IDS.items() if value == chip_id), f"chip id {chip_id}")
    size_code = head[3] >> 4
    size = FLASH_SIZES[size_code] if size_code < len(FLASH_SIZES) else f"size code {size_code}"
    return chip, size


def megabytes(size):
    return int(size.removesuffix("MB"))


def mismatch(path, chip, flash_size=None):
    """Why an image cannot run on a board of this chip and flash size, or None if it can."""
    try:
        image_chip, image_size = header(path)
    except (ValueError, OSError) as exc:
        return f"{Path(path).name}: {exc}"
    if image_chip != chip:
        return f"{Path(path).name} is built for {image_chip}, not {chip}"
    if flash_size and (image_size not in FLASH_SIZES or megabytes(image_size) > megabytes(flash_size)):
        return f"{Path(path).name} is built for {image_size} of flash; the board has {flash_size}"
    return None
