"""A lead's time zone, which decides when campaigns may call it.

In a country with several zones the state, province or city decides; the country
alone is only the fallback. A Chicago lead on New York time is called an hour early.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -p test_timezones.py -v
"""
import unittest

import test_billing_campaign_safety  # noqa: F401  first: points the app at a scratch database

from app.services.timezones import resolve_timezone


def tz(country=None, location=None, phone=None, given=None):
    return resolve_timezone(given, country, location, phone)


class USTimezoneTests(unittest.TestCase):
    def test_the_city_decides_within_the_united_states(self):
        self.assertEqual(tz("United States", "Chicago"), "America/Chicago")
        self.assertEqual(tz("USA", "Seattle"), "America/Los_Angeles")
        self.assertEqual(tz("US", "Denver"), "America/Denver")
        self.assertEqual(tz("United States", "Phoenix"), "America/Phoenix", "Arizona keeps no summer time")
        self.assertEqual(tz("United States", "Boston"), "America/New_York")

    def test_a_state_code_or_name_decides_when_the_city_is_not_listed(self):
        self.assertEqual(tz("United States", "Fort Wayne, IN"), "America/Indiana/Indianapolis")
        self.assertEqual(tz("United States", "Birmingham, AL 35203"), "America/Chicago")
        self.assertEqual(tz("United States", "Bozeman, Montana"), "America/Denver")
        self.assertEqual(tz("United States", "Morgantown, West Virginia"), "America/New_York", "not Virginia's twin by accident")

    def test_a_city_of_the_same_name_in_another_state_follows_its_state(self):
        self.assertEqual(tz("United States", "Portland"), "America/Los_Angeles")
        self.assertEqual(tz("United States", "Portland, ME"), "America/New_York")
        self.assertEqual(tz("United States", "Portland, Maine"), "America/New_York")

    def test_washington_dc_is_not_washington_state(self):
        self.assertEqual(tz("United States", "Washington DC"), "America/New_York")
        self.assertEqual(tz("United States", "Washington, DC"), "America/New_York")
        self.assertEqual(tz("United States", "Spokane, Washington"), "America/Los_Angeles")

    def test_a_city_in_another_zone_from_most_of_its_state(self):
        self.assertEqual(tz("United States", "El Paso, TX"), "America/Denver")
        self.assertEqual(tz("United States", "Dallas, TX"), "America/Chicago")

    def test_a_us_number_without_a_country_still_reads_the_city(self):
        self.assertEqual(tz(location="Austin, TX", phone="+1 512 555 0183"), "America/Chicago")
        self.assertEqual(tz(location="Toronto, ON", phone="+1 416 555 0101"), "America/Toronto")
        self.assertEqual(tz(location="San Francisco Bay Area, USA"), "America/Los_Angeles")

    def test_with_nothing_to_place_it_the_country_default_stays(self):
        self.assertEqual(tz("United States"), "America/New_York")
        self.assertEqual(tz("United States", "Remote"), "America/New_York")
        self.assertEqual(tz(phone="+1 202 555 0100"), "America/New_York")


class OtherCountryTests(unittest.TestCase):
    def test_canada_and_australia_are_placed_by_province_and_state(self):
        self.assertEqual(tz("Canada", "Vancouver"), "America/Vancouver")
        self.assertEqual(tz("Canada", "Calgary, AB"), "America/Edmonton")
        self.assertEqual(tz("Australia", "Perth"), "Australia/Perth")
        self.assertEqual(tz("Australia", "Melbourne, VIC"), "Australia/Melbourne")
        self.assertEqual(tz(location="Brisbane", phone="+61 7 5550 1234"), "Australia/Brisbane")

    def test_a_us_city_name_abroad_is_not_read_as_the_us_one(self):
        self.assertEqual(tz("United Kingdom", "Birmingham"), "Europe/London")
        self.assertEqual(tz("Brazil", "Latin America office"), "America/Sao_Paulo")

    def test_single_zone_countries_and_explicit_zones_are_unchanged(self):
        self.assertEqual(tz("India", "Mumbai", "+91 98765 43210"), "Asia/Kolkata")
        self.assertEqual(tz("United Kingdom", "London", "+44 20 7946 0321"), "Europe/London")
        self.assertEqual(tz("United States", "Chicago", given="America/Denver"), "America/Denver",
                         "a zone the user gave is kept")


if __name__ == "__main__":
    unittest.main()
