"""Unit tests and independent published-auction tolerances."""
import unittest
from datetime import date
import math
import bond as B
from run import load

CASES=load("sample_bonds.json")
CURVE=load("sample_curve.json")
P=CASES[0]

class BondTests(unittest.TestCase):
    def test_par(self): self.assertAlmostEqual(B.analytics(P,.04)["clean"],100)
    def test_annual_formula(self):
        y=.05
        self.assertAlmostEqual(B.analytics(dict(P,frequency=1),y)["dirty"],4*(1-(1+y)**-5)/y+100*(1+y)**-5)
    def test_zero_coupon(self):
        a=B.analytics(CASES[3],.038)
        self.assertAlmostEqual(a["dirty"],100/1.038**3); self.assertAlmostEqual(a["macaulay"],3)
    def test_premium_discount(self):
        self.assertGreater(B.analytics(CASES[1],CASES[1]["yield"])["clean"],100)
        self.assertLess(B.analytics(CASES[2],CASES[2]["yield"])["clean"],100)
    def test_ytm(self):
        for b in CASES: self.assertAlmostEqual(B.ytm(b,B.analytics(b,b["yield"])["clean"]),b["yield"],places=9)
    def test_reconciliation(self):
        for b in CASES:
            a=B.analytics(b,b["yield"])
            self.assertAlmostEqual(a["clean"]+a["accrued"],a["dirty"])
            self.assertAlmostEqual(sum(f["pv"] for f in a["cashflows"]),a["dirty"])
    def test_coupon_date(self):
        a=B.analytics(P,.04); self.assertEqual(a["accrued"],0); self.assertEqual(len(a["cashflows"]),10)
    def test_30e360(self): self.assertAlmostEqual(B.analytics(dict(P,settlement="2027-03-20",maturity="2031-12-20",dayCount="30E/360"),.04)["accrued"],1)
    def test_actact(self): self.assertAlmostEqual(B.analytics(dict(P,settlement="2027-03-20"),.04)["accrued"],2*90/182)
    def test_month_end(self): self.assertEqual(B.terms(dict(P,settlement="2026-02-27",maturity="2027-08-31"))["nextCoupon"],"2026-02-28")
    def test_dv01(self):
        for b in CASES:
            a=B.analytics(b,b["yield"])
            self.assertGreater(a["dv01"],0); self.assertAlmostEqual(a["dv01"],a["dv01Analytic"],delta=2e-6)
            self.assertLess(B.analytics(b,b["yield"]+.01)["dirty"],a["dirty"])
    def test_convexity(self):
        a=B.analytics(P,.04); h=.00001
        num=(B.analytics(P,.04+h)["dirty"]+B.analytics(P,.04-h)["dirty"]-2*a["dirty"])/(h*h*a["dirty"])
        self.assertAlmostEqual(a["convexity"],num,delta=.0001)
    def test_shock(self):
        x=B.shock(P,.04,50)
        self.assertLess(abs(x["approxError"]),abs(x["durationPnL"]-x["actualPnL"]))
    def test_flat_curve(self):
        b=CASES[3]; t=(date.fromisoformat(b["maturity"])-date.fromisoformat(b["settlement"])).days/365
        self.assertAlmostEqual(B.curve_price(b,[dict(years=.1,rate=.03),dict(years=30,rate=.03)])["dirty"],100*math.exp(-.03*t))
    def test_spread(self):
        for b in CASES: self.assertAlmostEqual(B.z_spread(b,CURVE,B.curve_price(b,CURVE,.017)["clean"]),.017,places=9)
    def test_key_rate(self):
        b=CASES[2]; up=[dict(p,rate=p["rate"]+.0001) for p in CURVE]; down=[dict(p,rate=p["rate"]-.0001) for p in CURVE]
        parallel=(B.curve_price(b,down,.01)["dirty"]-B.curve_price(b,up,.01)["dirty"])/2
        self.assertAlmostEqual(sum(r["dv01"] for r in B.key_rate_dv01(b,CURVE,.01)),parallel,delta=1e-6)
    def test_invalid(self):
        for b in [dict(P,settlement=P["maturity"]),dict(P,frequency=3),dict(P,settlement="2026-02-30")]:
            with self.assertRaises(ValueError): B.analytics(b,.04)
        with self.assertRaises(ValueError): B.analytics(P,-2)
        with self.assertRaises(ValueError): B.ytm(P,0)
        with self.assertRaises(ValueError): B.curve_price(P,[dict(years=1,rate=0)])

def market_check(b):
    def check(self):
        a=B.analytics(b,b["yield"])
        self.assertLess(abs(a["clean"]-b["reportedCleanPrice"]),.001)
        self.assertLess(abs(a["accrued"]-b["reportedAccruedPer1000"]/10),.000001)
        self.assertLess(abs(B.ytm(b,b["reportedCleanPrice"])-b["yield"])*10000,.01)
    return check

for b in load("market_data/treasury_auctions.json"):
    setattr(BondTests,"test_auction_"+b["id"],market_check(b))

if __name__=="__main__": unittest.main(verbosity=2)

