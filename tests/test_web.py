"""HTTP-level checks for the Flask front end.

Run from the project root:
    python -m unittest discover -s tests -v
"""

import unittest

from app import app

VALID = {
    "idss_ma": "8",
    "vp_v": "-4",
    "vdd_v": "15",
    "rd_kohm": "2",
    "rs_kohm": "1",
}


class WebAppTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def post(self, **overrides: str):
        data = dict(VALID)
        data.update(overrides)
        return self.client.post("/", data=data)

    def test_form_loads(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("IDSS", response.get_data(as_text=True))

    def test_valid_input_shows_qpoint_and_plot(self) -> None:
        response = self.post()
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("2.000", body)
        self.assertIn("PASS", body)
        self.assertIn("data:image/png;base64,", body)

    def test_low_vdd_reports_warning_instead_of_success(self) -> None:
        body = self.post(vdd_v="6").get_data(as_text=True)
        self.assertIn("FAIL", body)
        self.assertIn("ไม่อยู่ในบริเวณอิ่มตัว", body)

    def test_positive_vp_is_rejected_with_thai_message(self) -> None:
        response = self.post(vp_v="4")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("ต้องติดลบ", body)
        self.assertNotIn("จุดทำงาน Q", body)

    def test_empty_field_names_the_field(self) -> None:
        body = self.post(idss_ma="").get_data(as_text=True)
        self.assertIn("กรุณากรอก IDSS", body)

    def test_non_numeric_field_is_rejected(self) -> None:
        body = self.post(rs_kohm="abc").get_data(as_text=True)
        self.assertIn("ต้องเป็นตัวเลข", body)

    def test_vgs_check_returns_transfer_current(self) -> None:
        body = self.post(vgs_check="-2").get_data(as_text=True)
        self.assertIn("ตรวจ Transfer ที่ VGS เดี่ยว", body)
        self.assertIn("2.000", body)

    def test_vgs_above_zero_is_rejected_but_qpoint_still_shown(self) -> None:
        body = self.post(vgs_check="1").get_data(as_text=True)
        self.assertIn("อยู่นอกขอบเขตแบบจำลอง", body)
        self.assertIn("PASS", body)


if __name__ == "__main__":
    unittest.main()
