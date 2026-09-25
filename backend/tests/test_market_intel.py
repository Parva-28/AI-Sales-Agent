"""Which search results may be shown as an observed funding signal.

A funding signal is shown with an OBSERVED badge and its source link, so a sales
team takes it as fact. Company-profile directories and headlines that merely contain
the word "funding" must never produce one.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No network request is made: the search results are given directly.
"""
import unittest

import test_billing_campaign_safety  # noqa: F401  first: points the app at a scratch database

from app.services.market_intel import funding_hits, reports_funding


def result(title: str, url: str = "https://news.example.com/story", content: str = "") -> dict:
    return {"title": title, "url": url, "content": content}


class FundingHeadlineTests(unittest.TestCase):
    def test_real_funding_headlines_count(self):
        for title in (
            "Acme raises $12M Series A to expand into Europe",
            "Acme raises ₹50 crore from Sequoia",
            "Acme secures $10M in funding led by Accel",
            "Acme closes seed round to build its AI platform",
            "Cork County Council receives €2m funding for greenway",
            "Acme bags 5 million in fresh investment",
        ):
            with self.subTest(title=title):
                self.assertTrue(reports_funding(title))

    def test_the_word_funding_alone_is_not_a_round(self):
        for title in (
            "Synergy ECP - 2026 Company Profile, Team, Funding & Competitors - Tracxn",
            "Council announces funding for parks",
            "Acme closes office, cites funding issues",
            "Acme raises concerns over funding",
            "Acme secures $10M contract with the city",
            "Acme's investment banking arm hires a new head",
        ):
            with self.subTest(title=title):
                self.assertFalse(reports_funding(title))


class FundingHitTests(unittest.TestCase):
    def test_a_company_profile_directory_is_never_a_funding_signal(self):
        """The real case that surfaced this: a Tracxn profile shown as funding news."""
        hits = funding_hits("Synergy ECP", [
            result("Synergy ECP - 2026 Company Profile, Team, Funding & Competitors - Tracxn",
                   "https://tracxn.com/d/companies/synergy-ecp/abc"),
            result("Synergy ECP raises $20M Series B", "https://www.crunchbase.com/organization/synergy-ecp"),
        ])
        self.assertEqual(hits, [], "a directory page says the company has a profile, not that it raised money")

    def test_a_news_report_about_this_company_is_kept(self):
        story = result("Synergy ECP raises $20M Series B", "https://techcrunch.com/2026/09/01/synergy-ecp")
        self.assertEqual(funding_hits("Synergy ECP", [story]), [story])

    def test_another_companys_round_is_not_this_companys_signal(self):
        other = result("Globex raises $20M Series B", "https://techcrunch.com/2026/09/01/globex")
        self.assertEqual(funding_hits("Synergy ECP", [other]), [])

    def test_at_most_two_sources_are_cited(self):
        stories = [result(f"Acme raises $1{i}M Series A", f"https://news{i}.example.com/acme") for i in range(4)]
        self.assertEqual(len(funding_hits("Acme", stories)), 2)


if __name__ == "__main__":
    unittest.main()
