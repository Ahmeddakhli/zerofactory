import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from zerofactory.intake import build_prd
from zerofactory.preview import preview_html


class TestInteractivePreview(unittest.TestCase):
    def test_arabic_rtl_booking_dashboard(self):
        page = preview_html(build_prd("منصة حجز مواعيد عيادة أسنان"))
        self.assertIn('lang="ar" dir="rtl"', page)
        for marker in ("booking-form", "لوحة إدارة المواعيد", "renderSlots",
                       "تأكيد الحجز التجريبي", "data-action"):
            self.assertIn(marker, page)
        self.assertNotIn("https://", page)
        self.assertNotIn("localStorage", page)

    def test_escapes_idea(self):
        page = preview_html(build_prd("عيادة <script>alert(1)</script>"))
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)


if __name__ == "__main__":
    unittest.main()
