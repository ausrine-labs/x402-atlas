#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit 012ed64). Edit it there, not here.
"""Tests for page_findings.py: a claim appears when its numbers hold and is absent when they do not."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import page_findings as f  # noqa: E402

DAYS = ["2026-01-0%d" % i for i in range(1, 9)]


def wal(kind, i):
    return "0x%s%039d" % (kind, i)


def board(*pairs):
    return [{"host": "s%03d.example" % i, "customers": c, "returning": r} for i, (c, r) in enumerate(pairs)]


def market(n=600, price=0.01, hosts=1):
    return {"h%d-%d.example" % (i, j): {"wallets": [wal("a", i)], "price_med": price, "sells": ""} for i in range(n) for j in range(hosts)}


class Crowds(unittest.TestCase):
    def test_return_runs_from_nothing_to_nearly_all(self):
        got = f.crowds(board(*[(5000, 1), (100, 99)] + [(90, 30)] * 8 + [(3, 1)] * 100))
        self.assertIn("5,000 paying wallets, and one paid again", got[1])
        self.assertIn("from under 1% to 99%", got[1])

    def test_silent_when_the_large_sellers_are_alike(self):
        self.assertIsNone(f.crowds(board(*[(100, 40)] * 10 + [(3, 1)] * 100)))
        self.assertIsNone(f.crowds(board(*[(5000, 1), (100, 99)])))
        self.assertIsNone(f.crowds([]))


class PaidFirst(unittest.TestCase):
    def rows(self, crowd):
        rows = board(*[(crowd, 1), (200, 3), (100, 99)] + [(90, 30)] * 8 + [(3, 1)] * 100)
        rows[0]["traced"] = {"from": "2026-12-11", "to": "2026-12-17", "payers": 5915, "paid_first": 5908, "usdc_each": 0.05}
        return rows

    def test_a_seller_that_paid_its_payers_is_left_out_and_named(self):
        text = f.crowds(self.rows(5968))[1]
        self.assertNotIn("5,968 paying wallets, and", text)
        self.assertIn("s001.example had 200 paying wallets, and three paid again", text)
        self.assertIn("We left out s000.example, which 5,968 wallets paid this week.", text)
        self.assertIn("11 December 2026 to 17 December 2026: the seller had first sent $0.05 to 5,908 of the 5,915 wallets", text)

    def test_a_second_one_just_below_the_ten_is_named_too(self):
        rows = board(*[(500 - i, 1 if i % 2 else 400) for i in range(13)] + [(3, 1)] * 100)
        for i in (0, 10):
            rows[i]["traced"] = self.rows(1)[0]["traced"]
        text = f.crowds(rows)[1]
        self.assertIn("We left out s000.example", text)
        self.assertIn("We left out s010.example", text)

    def test_not_named_when_it_is_not_among_the_largest(self):
        self.assertNotIn("We left out", f.crowds(self.rows(5))[1])


class Kept(unittest.TestCase):
    def days(self, again):
        tryer = [(wal("f", 0), wal("a", i), 1, .001) for i in range(500)]
        own = [(wal("b", i), wal("a", i), 1, .001) for i in range(200)]
        return [(d, tryer + (own if k == 0 else own[:again])) for k, d in enumerate(DAYS)]

    def test_three_counts_of_the_same_list(self):
        got = f.kept(self.days(50), market())
        for words in ("600 wallets", "500 of them (83%)", "it is 200 (33%)", "50 (8%) had a customer who paid on a second day"):
            self.assertIn(words, got[1])

    def test_silent_when_most_sellers_keep_customers(self):
        self.assertIsNone(f.kept(self.days(200), market()))
        self.assertIsNone(f.kept([], market()))
        self.assertIsNone(f.kept(self.days(50)[:3], market()))

    def test_a_payment_under_one_cent_still_makes_a_customer(self):
        self.assertEqual(len(f.customers(self.days(50))), 200)


class Buyers(unittest.TestCase):
    def test_ten_wallets_make_most_payments(self):
        day = [(wal("b", i), wal("a", 0), 900 if i < 10 else 1, .01) for i in range(1000)]
        got = f.few_buy([(d, day) for d in DAYS])
        self.assertIn("ten of the 1,000 paying wallets made 90% of the payments. The middle wallet made one payment.", got[1])

    def test_silent_when_buying_is_even(self):
        self.assertIsNone(f.few_buy([(d, [(wal("b", i), wal("a", 0), 1, .01) for i in range(1000)]) for d in DAYS]))
        self.assertIsNone(f.few_buy([]))

    def mixed(self, step):
        return [(d, [(wal("b", i), wal("a", s), 1, .01) for i in range(60) for s in ((i * 7) % 40, ((i * 7) % 40 + step) % 40, ((i * 11) + 3) % 40)])
                for d in DAYS]

    def test_a_specialty_silences_the_finding(self):
        kind = {wal("a", i): "k%d" % (i % 4) for i in range(40)}
        self.assertIsNone(f.mixture([(d, [(wal("b", i), wal("a", (i * 4 + 4 * j + i % 4 + 4 * j * (i % 3)) % 40), 1, .01)
                                          for i in range(400) for j in range(3)]) for d in DAYS], kind))
        self.assertIsNone(f.mixture([], kind))

    def test_wallets_with_the_same_sellers_count_once(self):
        es = [(wal("b", i), wal("a", s), 1, .01) for i in range(50) for s in (1, 2)]
        self.assertEqual(len(f.baskets(es, {wal("a", 1): "x", wal("a", 2): "x"})), 1)


class Operators(unittest.TestCase):
    def test_many_addresses_few_customers(self):
        sellers = market(400)
        for i in range(3):
            sellers.update({"m%d-%d.example" % (i, j): {"wallets": [wal("c", i)]} for j in range(50)})
        days = [(d, [(wal("b", i), wal("a", i), 1, .01) for i in range(400)] + [(wal("d", 1), wal("c", 0), 1, .01)]) for d in DAYS]
        got = f.spread(days, sellers)
        self.assertIn("Three wallets each collect for 20 or more addresses. Together they hold 150 addresses, 27% of the list.", got[1])
        self.assertIn("less than 1% of the total", got[1])
        busy = [(d, es + [(wal("e", i), wal("c", 0), 1, .01) for i in range(300)]) for d, es in days]
        self.assertIsNone(f.spread(busy, sellers))


class Prices(unittest.TestCase):
    CAT = staticmethod(lambda h, s: s["cat"])

    def sellers(self, share):
        out = {}
        for i in range(1000):
            usual = i % 100 < share
            out["p%d.example" % i] = {"wallets": [wal("a", i)], "cat": "c%d" % (i // 250),
                                      "price_med": [.001, .002, .005, .01, .02][i % 5] if usual else .03 + i / 1000}
        return out

    def test_five_prices(self):
        got = f.round_prices(self.sellers(70), self.CAT)
        self.assertIn("70% of the 1,000 sellers with a price charge $0.001, $0.002, $0.005, $0.01 or $0.02 a call.", got[1])
        self.assertIsNone(f.round_prices(self.sellers(40), self.CAT))
        self.assertIsNone(f.round_prices({}, self.CAT))

    def test_price_and_customers(self):
        s = self.sellers(0)
        paid = lambda keep: [(d, [(wal("b", i), wal("a", i), 1, .01) for i in range(1000) if keep(i)]) for d in DAYS]
        self.assertIn("Cheaper sellers are no more likely to have a customer.", f.price_matters(paid(lambda i: i % 2), s))
        self.assertIsNone(f.price_matters(paid(lambda i: i < 500), s))         # only the cheap half has customers


class Places(unittest.TestCase):
    D = {"hosts": 1000, "behind_cdn": 600, "have_db": True, "cdn": {"Edge": 500, "Other": 100}, "placed": 390}

    def test_hosting(self):
        self.assertIn("600 of 1,000 sellers (60%)", f.unplaced(self.D)[1])
        self.assertIsNone(f.unplaced(dict(self.D, behind_cdn=100)))
        self.assertIsNone(f.unplaced(dict(self.D, have_db=False)))

    def test_rails(self):
        r = lambda see: {"we_see": see, "claim": {"self_reported": True}}
        self.assertIn("We follow six payment systems. Four settle where no outsider", f.unseen([r("no")] * 4 + [r("daily")] * 2, 2)[1])
        self.assertIsNone(f.unseen([r("no")] * 2 + [r("daily")] * 4, 4))


class Html(unittest.TestCase):
    def test_nothing_holds_nothing_shown(self):
        self.assertEqual(f.html(None, None), "")
        self.assertIn("&lt;b&gt;", f.html(("<b>", "e", "r", "l")))

    def test_the_window_comes_from_one_folder(self):
        self.assertEqual(f.days_of([]), [])
        self.assertEqual(f.days_of(["/a/flows-1.json", "/b/flows-2.json"]), [])


if __name__ == "__main__":
    unittest.main()
