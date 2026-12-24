import pathlib, subprocess, sys, unittest

SCRIPTS = pathlib.Path(__file__).parent.parent / ".claude/skills/instagram-caption/scripts"


def run(name, text=""):
    r = subprocess.run([sys.executable, str(SCRIPTS / name)], input=text, capture_output=True, text=True)
    return r.returncode, r.stdout


class Facts(unittest.TestCase):
    def test_reads_both_pages(self):
        code, out = run("facts.py")
        self.assertEqual(code, 0)
        for fact in ("흑임자 크림 라떼", "5,500원", "8:30–17:30", "말렌카 허니 케이크", "0507-1363-9621"):
            self.assertIn(fact, out)
        self.assertNotIn("<", out)


class Check(unittest.TestCase):
    def test_good_caption_passes(self):
        code, out = run("check.py", "흑임자 크림 라떼 5,500원.\n\n#내안의커피 #목포카페")
        self.assertEqual(code, 0, out)

    def test_too_long_fails(self):
        code, out = run("check.py", "가" * 301 + "\n\n#내안의커피")
        self.assertEqual(code, 1)
        self.assertIn("301", out)

    def test_hashtags_do_not_count_toward_length(self):
        self.assertEqual(run("check.py", "가" * 300 + "\n\n#내안의커피 #목포카페")[0], 0)

    def test_six_hashtags_fail(self):
        self.assertEqual(run("check.py", "글\n\n#가 #나 #다 #라 #마 #바")[0], 1)

    def test_price_not_on_site_fails(self):
        for price in ("4,900원", "4900원", "4,900 원"):
            code, out = run("check.py", f"카페라떼 {price}\n\n#내안의커피")
            self.assertEqual(code, 1, price)
            self.assertIn("4,900원", out)

    def test_site_price_without_comma_passes(self):
        self.assertEqual(run("check.py", "카페라떼 4500원\n\n#내안의커피")[0], 0)

    def test_empty_fails(self):
        self.assertEqual(run("check.py", "")[0], 1)


if __name__ == "__main__":
    unittest.main()
