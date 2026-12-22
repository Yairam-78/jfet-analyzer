import unittest

from app import app


class WebAppTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def post_case(self, case_id, **overrides):
        # defaults for common fields; case-specific defaults supplied by test
        data = {"case_id": case_id}
        data.update(overrides)
        return self.client.post("/", data=data)

    def test_form_loads(self):
        r = self.client.get("/")
        body = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("FET Bias &amp; Q-Point Analyzer", body)
        self.assertIn("EE01", body)
        self.assertIn("EE09", body)

    def test_ee02_reference_case_shows_qpoint_and_plots(self):
        r = self.post_case("EE02", vdd_v="15", rd_kohm="2", rs_kohm="1", idss_ma="8", vp_v="-4")
        body = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("2.0000", body)  # IDQ
        self.assertIn("-2.0000", body)  # VGSQ
        self.assertIn("9.0000", body)   # VDSQ
        self.assertIn("VALID_SATURATION", body)
        self.assertEqual(body.count("data:image/png;base64,"), 2)

    def test_low_vdd_reports_not_saturation_warning(self):
        r = self.post_case("EE02", vdd_v="6", rd_kohm="2", rs_kohm="1", idss_ma="8", vp_v="-4")
        body = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("NOT_SATURATION", body)
        self.assertIn("Saturation", body)

    def test_invalid_positive_vp_is_rejected(self):
        r = self.post_case("EE02", vdd_v="15", rd_kohm="2", rs_kohm="1", idss_ma="8", vp_v="4")
        body = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("ต้องติดลบ", body)
        self.assertNotIn("VALID_SATURATION", body)

    def test_empty_field_reports_name(self):
        r = self.post_case("EE02", vdd_v="15", rd_kohm="", rs_kohm="1", idss_ma="8", vp_v="-4")
        body = r.get_data(as_text=True)
        self.assertIn("กรุณากรอก", body)
        self.assertIn("RD", body)

    def test_non_numeric_field_is_rejected(self):
        r = self.post_case("EE02", vdd_v="15", rd_kohm="2", rs_kohm="abc", idss_ma="8", vp_v="-4")
        body = r.get_data(as_text=True)
        self.assertIn("ต้องเป็นตัวเลข", body)

    def test_ee07_cutoff_warning(self):
        r = self.post_case("EE07", vdd_v="15", rd_kohm="2", rs_kohm="0", vg_v="1", vt_v="2", k_ma_per_v2="1")
        body = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("CUTOFF", body)

    def test_ee09_feedback_case(self):
        r = self.post_case("EE09", vdd_v="12", rd_kohm="2", rs_kohm="0", rg_mohm="10", vt_v="2", k_ma_per_v2="1")
        body = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("4.0000", body)
        self.assertIn("VALID_SATURATION", body)

    def test_ee04_dmosfet_positive_vgs_supported(self):
        r = self.post_case("EE04", vdd_v="15", rd_kohm="0.5", rs_kohm="0", vg_v="1", idss_ma="8", vp_v="-4")
        body = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("12.5000", body)
        self.assertIn("VALID_SATURATION", body)


if __name__ == "__main__":
    unittest.main()
