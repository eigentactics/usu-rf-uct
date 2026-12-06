# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""image_identity.py: identical apart from esp_app_desc time/date passes; every other difference fails."""
import copy
import runpy
import unittest
from pathlib import Path

identity = runpy.run_path(str(Path(__file__).resolve().parent / "archive-out" / "image_identity.py"),
                          run_name="test_image_identity")
compare = identity["compare"]

APP_DESC_ADDR = 0x3C090020


def image():
    app_desc = bytearray(256)
    app_desc[0:4] = b"\x32\x54\xcd\xab"
    app_desc[16:16 + 6] = b"v1.0.0"
    app_desc[80:88] = b"10:00:00"
    app_desc[96:107] = b"Dec  1 2026"
    return {
        "entry": 0x40380080,
        "sections": {
            ".iram0.text": ("PROGBITS", 0x40380000, 16, bytes(range(16))),
            ".flash.appdesc": ("PROGBITS", APP_DESC_ADDR, 256, bytes(app_desc)),
            ".dram0.bss": ("NOBITS", 0x3FC90000, 64, None),
        },
        "symbols": {
            ("call_start_cpu0", 0x40380080): (8, "FUNC", "GLOBAL", "1"),
            ("helper", 0x40380000): (8, "FUNC", "LOCAL", "1"),
            ("esp_app_desc", APP_DESC_ADDR): (256, "OBJECT", "GLOBAL", "2"),
            ("g_ic", 0x3FC90000): (64, "OBJECT", "GLOBAL", "3"),
            ("phy_param_rom", 0x3FCDF830): (4, "OBJECT", "GLOBAL", "ABS"),
        },
    }


def patched(section, offset, value):
    img = image()
    kind, addr, size, data = img["sections"][section]
    data = bytearray(data)
    data[offset] = value
    img["sections"][section] = (kind, addr, size, bytes(data))
    return img


class ImageIdentity(unittest.TestCase):
    def test_same_image(self):
        report = compare(image(), image())
        self.assertTrue(report["identical"], report["problems"])
        self.assertEqual(report["allowed_app_desc_bytes"], 0)

    def test_app_desc_time_and_date_allowed(self):
        out = patched(".flash.appdesc", 80 + 7, ord("9"))       # time "10:00:09"
        out2 = copy.deepcopy(out)
        kind, addr, size, data = out2["sections"][".flash.appdesc"]
        data = bytearray(data)
        data[96 + 4] = ord("2")                                  # date "Dec  2 2026"
        out2["sections"][".flash.appdesc"] = (kind, addr, size, bytes(data))
        report = compare(image(), out2)
        self.assertTrue(report["identical"], report["problems"])
        self.assertEqual(report["allowed_app_desc_bytes"], 2)

    def test_app_desc_other_fields_fail(self):
        # version (offset 16) and idf_ver (offset 112) are not build-time fields.
        for offset in (16, 112, 79):
            report = compare(image(), patched(".flash.appdesc", offset, 0x7A))
            self.assertFalse(report["identical"], offset)
            self.assertIn("esp_app_desc", " ".join(report["problems"]))

    def test_code_byte_fails_and_is_attributed(self):
        report = compare(image(), patched(".iram0.text", 3, 0xFF))
        self.assertFalse(report["identical"])
        self.assertIn("1 byte(s) differ in helper", report["problems"][0])

    def test_section_size_or_address_fails(self):
        out = image()
        out["sections"][".dram0.bss"] = ("NOBITS", 0x3FC90000, 68, None)   # bss grew
        self.assertFalse(compare(image(), out)["identical"])
        out = image()
        out["sections"][".iram0.text"] = ("PROGBITS", 0x40380004, 16, bytes(range(16)))
        self.assertFalse(compare(image(), out)["identical"])

    def test_extra_or_missing_section_fails(self):
        out = image()
        out["sections"][".rodata.extra"] = ("PROGBITS", 0x3C000000, 4, b"abcd")
        self.assertIn("section .rodata.extra only in out", compare(image(), out)["problems"])
        out = image()
        del out["sections"][".dram0.bss"]
        self.assertIn("section .dram0.bss only in base", compare(image(), out)["problems"])

    def test_entry_point_fails(self):
        out = image()
        out["entry"] = 0x40380084
        self.assertFalse(compare(image(), out)["identical"])

    def test_symbol_table_differences_fail(self):
        # A retail diagnostic alias left behind, a moved symbol, a changed size or binding.
        out = image()
        out["symbols"][("coex_bt_release_retail", 0x40380000)] = (8, "FUNC", "GLOBAL", "1")
        self.assertFalse(compare(image(), out)["identical"])
        out = image()
        del out["symbols"][("g_ic", 0x3FC90000)]
        out["symbols"][("g_ic", 0x3FC90004)] = (64, "OBJECT", "GLOBAL", "3")
        self.assertFalse(compare(image(), out)["identical"])
        out = image()
        out["symbols"][("helper", 0x40380000)] = (8, "FUNC", "GLOBAL", "1")
        self.assertFalse(compare(image(), out)["identical"])


class SymbolMetaExemption(unittest.TestCase):
    """Ruling #839: a named symbol may differ in st_type/st_size only."""
    def script_symbol(self, **change):
        out = image()
        size, kind, bind, ndx = out["symbols"][("phy_param_rom", 0x3FCDF830)]
        values = {"size": 0, "kind": "NOTYPE", "bind": bind, "ndx": ndx, **change}
        out["symbols"][("phy_param_rom", 0x3FCDF830)] = (values["size"], values["kind"], values["bind"], values["ndx"])
        return out

    def test_type_and_size_pass_only_when_named(self):
        self.assertFalse(compare(image(), self.script_symbol())["identical"])
        report = compare(image(), self.script_symbol(), {"phy_param_rom"})
        self.assertTrue(report["identical"], report["problems"])
        self.assertEqual(len(report["allowed_symbol_meta"]), 1)

    def test_other_name_does_not_exempt(self):
        self.assertFalse(compare(image(), self.script_symbol(), {"g_ic"})["identical"])

    def test_value_difference_fails_even_when_named(self):
        out = image()
        del out["symbols"][("phy_param_rom", 0x3FCDF830)]
        out["symbols"][("phy_param_rom", 0x3FCDF834)] = (0, "NOTYPE", "GLOBAL", "ABS")
        self.assertFalse(compare(image(), out, {"phy_param_rom"})["identical"])

    def test_binding_or_section_difference_fails_even_when_named(self):
        self.assertFalse(compare(image(), self.script_symbol(bind="WEAK"), {"phy_param_rom"})["identical"])
        self.assertFalse(compare(image(), self.script_symbol(ndx="7"), {"phy_param_rom"})["identical"])


def esp_bin(app_desc, code=b"\x13\x00\x00\x00" * 4):
    """A minimal ESP32-C3 app image: header, DROM segment (app desc first), IRAM segment, checksum, digest."""
    import hashlib
    header = bytearray(24)
    header[0], header[1], header[23] = 0xE9, 2, 1
    body = bytearray(header)
    checksum = 0xEF
    for address, data in ((APP_DESC_ADDR, app_desc), (0x40380000, code)):
        body += address.to_bytes(4, "little") + len(data).to_bytes(4, "little") + data
        for byte in data:
            checksum ^= byte
    body += bytes(15 - len(body) % 16) + bytes([checksum])
    return bytes(body + hashlib.sha256(body).digest())


class BinCrossCheck(unittest.TestCase):
    compare_bin = staticmethod(identity["compare_bin"])

    def app_desc(self, time=b"10:00:00", elf_sha=b"\x11" * 32):
        _, _, _, data = image()["sections"][".flash.appdesc"]
        data = bytearray(data)
        data[80:80 + len(time)] = time
        data[144:176] = elf_sha
        return bytes(data)

    def test_identical(self):
        b = esp_bin(self.app_desc())
        self.assertTrue(self.compare_bin(b, b, APP_DESC_ADDR)["identical"])

    def test_time_with_derived_fields_passes(self):
        base = esp_bin(self.app_desc())
        out = esp_bin(self.app_desc(time=b"10:00:09", elf_sha=b"\x22" * 32))
        report = self.compare_bin(base, out, APP_DESC_ADDR)
        self.assertTrue(report["identical"], report["problems"])
        self.assertGreater(report["derived_bytes"], 32)     # time, ELF hash, checksum, digest

    def test_code_byte_fails(self):
        base = esp_bin(self.app_desc())
        out = esp_bin(self.app_desc(), code=b"\x13\x00\x00\x00" * 3 + b"\x13\x01\x00\x00")
        self.assertFalse(self.compare_bin(base, out, APP_DESC_ADDR)["identical"])

    def test_stale_digest_fails(self):
        base = esp_bin(self.app_desc())
        out = bytearray(esp_bin(self.app_desc(time=b"10:00:09")))
        out[-1] ^= 1                                        # digest no longer matches the image
        report = self.compare_bin(base, bytes(out), APP_DESC_ADDR)
        self.assertFalse(report["identical"])
        self.assertIn("out bin appended SHA-256 invalid", report["problems"])


if __name__ == "__main__":
    unittest.main()
