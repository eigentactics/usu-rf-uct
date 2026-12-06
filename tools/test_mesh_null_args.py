# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
import importlib.util
import unittest
from pathlib import Path


MODULE = Path(__file__).parent / "rv32-capacity" / "mesh_null_args.py"
SPEC = importlib.util.spec_from_file_location("test_mesh_null_args_module", MODULE)
mesh_null_args = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mesh_null_args)


class MeshNullArgsTest(unittest.TestCase):
    def setUp(self):
        self.bufs = [0x402800 + i * 0x180 for i in range(6)]

    def fill(self, idx, bi, byte=0x5a):
        return mesh_null_args.fill(
            "scan_result_print", idx, bi, bytearray([byte]) * 0x160, self.bufs
        )

    def test_scan_record_mesh_ie_is_null_at_low_and_high_log_levels(self):
        for idx in (2, 4, 7):
            self.assertEqual(self.fill(idx, 0)[92:96], bytes(4))

    def test_scan_record_mesh_ie_is_filled_in_other_cases(self):
        self.assertEqual(
            self.fill(1, 0)[92:96], self.bufs[5].to_bytes(4, "little")
        )

    def test_scan_ie_buffer_keeps_searched_case_base_pattern(self):
        self.assertEqual(self.fill(1, 3), bytes([0x5a]) * 0x160)

    def test_remove_nonassociated_children_keeps_level_two_null_list(self):
        args = [1, 2, 3]
        mesh_null_args.apply("esp_mesh_remove_nonassociated_children", 2, args)
        self.assertEqual(args, [1, 0, 3])

    def test_vendor_crypto_new_pointer_arguments_each_get_null_coverage(self):
        for name in ("esp_mesh_encrypt_vnd_ie", "esp_mesh_decrypt_vnd_ie"):
            args = [1, 2, 3, 4]
            mesh_null_args.apply(name, 0, args)
            self.assertEqual(args, [1, 2, 0, 4])

            args = [1, 2, 3, 4]
            mesh_null_args.apply(name, 4, args)
            self.assertEqual(args, [1, 2, 3, 0])

    def test_mesh_ie_callers_cover_new_pointer_without_nulling_ssid_length(self):
        args = [1, 2, 3, 0x21]
        mesh_null_args.apply("ieee80211_add_mesh_ssid_ie", 4, args)
        self.assertEqual(args, [1, 0, 3, 0x21])

        args = [1, 2, 3]
        mesh_null_args.apply("ieee80211_add_mesh_ps_ie", 4, args)
        self.assertEqual(args, [1, 2, 0])

    def test_get_optlen_new_pointer_gets_null_coverage(self):
        args = [1]
        mesh_null_args.apply("esp_mesh_get_optlen", 0, args)
        self.assertEqual(args, [0])


if __name__ == "__main__":
    unittest.main()
