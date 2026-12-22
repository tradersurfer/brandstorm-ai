"""Waitlist email relay and Stripe Payment Link config. No network."""

import unittest
from unittest import mock

from api import plans, waitlist


class Waitlist(unittest.TestCase):
    def test_good_email(self):
        self.assertEqual(waitlist.clean({"email": " a@b.co ", "plan": "Pro"}), ("a@b.co", "pro"))

    def test_unknown_plan_becomes_any(self):
        self.assertEqual(waitlist.clean({"email": "a@b.co", "plan": "gold"})[1], "any")

    def test_bad_email_refused(self):
        for bad in ["", "nope", "a@b", "a b@c.com", "x@" + "y" * 300 + ".com"]:
            with self.assertRaises(ValueError):
                waitlist.clean({"email": bad})

    def test_forward_reports_formsubmit_answer(self):
        class R:
            def __init__(self, body): self.body = body
            def read(self): return self.body
            def __enter__(self): return self
            def __exit__(self, *a): return False
        with mock.patch.object(waitlist.urllib.request, "urlopen",
                               lambda req, timeout: R(b'{"success":"true","message":"sent"}')):
            self.assertEqual(waitlist.forward("a@b.co", "pro", "me@x.com"), (True, "sent"))
        with mock.patch.object(waitlist.urllib.request, "urlopen",
                               lambda req, timeout: R(b'{"success":"false","message":"needs Activation"}')):
            self.assertFalse(waitlist.forward("a@b.co", "pro", "me@x.com")[0])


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
