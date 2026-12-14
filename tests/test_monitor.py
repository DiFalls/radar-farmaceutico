import os
import unittest

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_SECRET_KEY", "test-only")

from monitor.run_monitor import (
    clean, classify, extract_salary, extract_schedule,
    extract_modality, meets_known_filters,
)


class MonitorRulesTests(unittest.TestCase):
    def test_clean_collapses_whitespace_and_html(self):
        self.assertEqual(clean("<p>Farmácia</p>   clínica"), "Farmácia clínica")

    def test_classification(self):
        self.assertEqual(classify("Concurso público para farmacêutico"), "public_exam")
        self.assertEqual(classify("Residência multiprofissional em Farmácia"), "residency")
        self.assertEqual(classify("Vaga de assuntos regulatórios"), "pharma_industry")

    def test_salary_range_uses_minimum_for_filtering(self):
        self.assertEqual(extract_salary("Salário: R$ 2.500,00 a R$ 3.200,00"), (2500.0, 3200.0))
        self.assertEqual(extract_salary("Salário não informado"), (None, None))
        self.assertEqual(extract_salary("Salário não informado; inscrições até 15/12/2026"), (None, None))

    def test_12x36_threshold_is_inclusive(self):
        self.assertTrue(meets_known_filters("clinical_pharmacy", "onsite", "CE", 2000, "12X36"))
        self.assertFalse(meets_known_filters("clinical_pharmacy", "onsite", "CE", 1999, "12X36"))

    def test_other_schedules_require_more_than_2000(self):
        self.assertFalse(meets_known_filters("clinical_pharmacy", "onsite", "CE", 2000, "6H"))
        self.assertTrue(meets_known_filters("clinical_pharmacy", "onsite", "CE", 2001, "6H"))
        self.assertTrue(meets_known_filters("clinical_pharmacy", "onsite", "CE", None, None))

    def test_location_and_modality(self):
        self.assertEqual(extract_modality("Trabalho 100% remoto"), "remote")
        self.assertEqual(extract_modality("Modelo híbrido"), "hybrid")
        self.assertFalse(meets_known_filters("clinical_pharmacy", "onsite", "SP", None, None))


if __name__ == "__main__":
    unittest.main()
