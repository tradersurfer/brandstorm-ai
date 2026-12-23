"""Waitlist inbox and Stripe Payment Link config. No network."""

import unittest

from api import plans


class Waitlist(unittest.TestCase):
    def test_address_or_alias_allowed(self):
        self.assertEqual(plans.waitlist_target({"WAITLIST_TO": " a@b.co "}), "a@b.co")
        self.assertEqual(plans.waitlist_target({"WAITLIST_TO": "a1b2c3d4e5f6a7b8c9d0"}), "a1b2c3d4e5f6a7b8c9d0")

    def test_junk_refused(self):
        for bad in ["", "nope", "a@b", "https://evil.example/x", "a b@c.com"]:
            self.assertEqual(plans.waitlist_target({"WAITLIST_TO": bad}), "")


class Plans(unittest.TestCase):
    def test_only_stripe_links_pass(self):
        env = {"STRIPE_LINK_STARTER_MONTH": "https://buy.stripe.com/test_abc",
               "STRIPE_LINK_PRO_MONTH": "https://evil.example/pay",
               "STRIPE_LINK_REPORT": ""}
        self.assertEqual(plans.plan_links(env), {"starter_month": "https://buy.stripe.com/test_abc"})

    def test_no_links_means_waitlist_only(self):
        self.assertEqual(plans.plan_links({}), {})


if __name__ == "__main__":
    unittest.main()


def test_waitlist_sends_signer_a_confirmation():
    html = open("web/index.html").read()
    assert "_autoresponse:" in html
    assert "paid plans open.\"" not in html
