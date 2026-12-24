import unittest

from vietraglab.query_formula.numeric_preservation import canonicalize_cardinals, numbers_preserved, numeric_tokens


class NumericPreservationTests(unittest.TestCase):
    def test_same_quantity_and_unit_restore_digits_without_changing_other_text(self):
        source = "Trên điện thoại có 1 công ty không phải của tôi, trên PC không có."
        raw = "Trên điện thoại có một công ty không phải của tôi, trên PC không có."
        normalized, corrections = canonicalize_cardinals(source, raw)
        self.assertEqual(normalized, source)
        self.assertEqual(len(corrections), 1)
        self.assertEqual(numeric_tokens(source), numeric_tokens(normalized))

    def test_equivalent_small_cardinals_are_bound_to_exact_units(self):
        for source, raw in [("2 tài khoản", "hai tài khoản"), ("5 người dùng", "năm người dùng"),
                            ("7 ngày", "bảy ngày"), ("một công ty", "1 công ty")]:
            with self.subTest(source=source):
                normalized, corrections = canonicalize_cardinals(source, raw)
                self.assertEqual(normalized, source)
                self.assertEqual(len(corrections), 1)

    def test_different_values_units_dates_signs_and_unknown_contexts_are_not_repaired(self):
        for source, raw in [("1 công ty", "hai công ty"), ("1 công ty", "một người"),
                            ("1 người dùng", "một người"), ("1 công ty", "một số công ty"),
                            ("Ngày 15/08/2025", "Ngày 15/08/2026"), ("-1 công ty", "một công ty"),
                            ("1.5 triệu", "một triệu"), ("Mã 01", "Mã một")]:
            with self.subTest(source=source, raw=raw):
                normalized, corrections = canonicalize_cardinals(source, raw)
                self.assertEqual(normalized, raw)
                self.assertEqual(corrections, [])
                self.assertNotEqual(numeric_tokens(source), numeric_tokens(normalized))

    def test_duplicate_mentions_are_preserved_and_mixed_spellings_not_guessed(self):
        source, raw = "1 công ty và 1 công ty", "một công ty và một công ty"
        normalized, corrections = canonicalize_cardinals(source, raw)
        self.assertEqual(normalized, source)
        self.assertEqual(len(corrections), 2)
        for source, raw in [("1 công ty", "một công ty và một công ty"),
                            ("1 công ty và một công ty", "một công ty và một công ty")]:
            self.assertEqual(canonicalize_cardinals(source, raw), (raw, []))
        self.assertNotEqual(numeric_tokens("1 công ty và 1 công ty"), numeric_tokens("1 công ty"))

    def test_compound_numeric_tokens_are_literal_and_keep_signs(self):
        for source, changed in [("15/08/2025", "15/08/2026"), ("-1", "1"),
                                ("01", "1"), ("1.000", "1000"), ("2025-08-15", "2025/08/15")]:
            self.assertNotEqual(numeric_tokens(source), numeric_tokens(changed))

    def test_written_counts_and_unit_swaps_are_not_hidden_by_digit_equality(self):
        for source, changed in [("hai công ty", "ba công ty"), ("1 công ty", "1 người"),
                                ("1.5 triệu", "1.5 đồng"), ("2 tài khoản", "2 kênh")]:
            self.assertFalse(numbers_preserved(source, changed))
        self.assertTrue(numbers_preserved("hai công ty", "hai công ty"))
        self.assertTrue(numbers_preserved("Không có 1 công ty", "Không có 1 công ty"))

    def test_ordinals_preserve_value_negation_and_weekday_year_boundary(self):
        for original, raw, expected in [
                ("ứng dụng thứ 3 không chính thức", "ứng dụng thứ ba không chính thức", "ứng dụng thứ 3 không chính thức"),
                ("thứ ba năm 2025", "thứ 3 năm 2025", "thứ ba năm 2025"),
                ("thứ 3 năm 2025", "thứ ba năm 2025", "thứ 3 năm 2025"),
                ("tin thứ 9", "tin thứ chín", "tin thứ 9")]:
            with self.subTest(original=original):
                result, corrections = canonicalize_cardinals(original, raw)
                self.assertEqual(result, expected)
                self.assertEqual(len(corrections), 1)
                self.assertTrue(numbers_preserved(original, result))
        self.assertFalse(numbers_preserved("thứ ba", "thứ tư"))
        self.assertFalse(numbers_preserved("thứ 3 và 3 công ty", "thứ 3 và 2 công ty"))

    def test_compound_written_number_is_never_partially_normalized(self):
        for original, raw in [("3 công ty", "hai mươi ba công ty"),
                              ("3 công ty", "hai trăm không ba công ty"),
                              ("thứ 3", "thứ hai mươi ba"),
                              ("hai mươi ba công ty", "ba công ty"),
                              ("thứ hai mươi ba", "thứ ba")]:
            with self.subTest(original=original, raw=raw):
                normalized, corrections = canonicalize_cardinals(original, raw)
                self.assertEqual((normalized, corrections), (raw, []))
                self.assertFalse(numbers_preserved(original, normalized))

    def test_unknown_unit_expansion_requires_an_unbound_source_literal(self):
        self.assertTrue(numbers_preserved("đăng ký 1th", "đăng ký 1 tháng"))
        self.assertTrue(numbers_preserved("21h", "21 giờ"))
        for original, raw in [("1 công ty", "1 tháng"), ("1th", "2 tháng"),
                              ("1th", "1 tháng và 1 ngày"), ("một số công ty", "một công ty")]:
            self.assertFalse(numbers_preserved(original, raw))


if __name__ == "__main__":
    unittest.main()
