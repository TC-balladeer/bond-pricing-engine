"""Date-aware fixed-rate bullet bond valuation, duration and curve risk."""
from __future__ import annotations
from datetime import date
from calendar import monthrange
from math import exp, isfinite
import numpy as np

BP = .0001


def add_months(anchor, months):
    year, month = divmod(anchor.year * 12 + anchor.month - 1 + months, 12)
    month += 1
    last = monthrange(year, month)[1]
    day = last if anchor.day == monthrange(anchor.year, anchor.month)[1] else min(anchor.day, last)
    return date(year, month, day)


def day_count(a, b, basis):
    if basis == "ACT/ACT":
        return (b-a).days
    if basis == "30E/360":
        return 360*(b.year-a.year)+30*(b.month-a.month)+min(30,b.day)-min(30,a.day)
    raise ValueError("Unsupported day-count basis")


def terms(bond):
    face, coupon, frequency = float(bond["face"]), float(bond["coupon"]), bond["frequency"]
    settlement, maturity = date.fromisoformat(bond["settlement"]), date.fromisoformat(bond["maturity"])
    basis = bond.get("dayCount", "ACT/ACT")
    if frequency not in (1, 2, 4, 12) or not isfinite(face) or not isfinite(coupon) or face <= 0 or coupon < 0 or settlement >= maturity:
        raise ValueError("Invalid bond terms")
    frequency = int(frequency)
    schedule = [maturity]
    for i in range(1, 1201):
        previous = add_months(maturity, -i*(12//frequency))
        if previous <= settlement:
            break
        schedule.insert(0, previous)
    else:
        raise ValueError("Maturity exceeds schedule limit")
    period = day_count(previous, schedule[0], basis)
    if period <= 0:
        raise ValueError("Invalid coupon period")
    elapsed = day_count(previous, settlement, basis)/period
    payment = face*coupon/frequency
    cashflows = []
    for i, d in enumerate(schedule):
        periods = 1-elapsed+i
        principal = face if i == len(schedule)-1 else 0
        cashflows.append(dict(date=d.isoformat(), periods=periods, years=periods/frequency,
                              actualYears=(d-settlement).days/365, coupon=payment,
                              principal=principal, amount=payment+principal))
    return dict(face=face, frequency=frequency, accrued=payment*elapsed,
                previousCoupon=previous.isoformat(), nextCoupon=schedule[0].isoformat(), cashflows=cashflows)


def price_at(t, y):
    m = t["frequency"]
    if not isfinite(y) or y <= -m:
        raise ValueError("Yield must exceed negative frequency")
    try:
        return sum(f["amount"]*(1+y/m)**(-f["periods"]) for f in t["cashflows"])
    except OverflowError:
        return float("inf")


def analytics(bond, y):
    t = terms(bond)
    m = t["frequency"]
    dirty = price_at(t, y)
    if not isfinite(dirty) or dirty <= 0:
        raise ValueError("Price outside numerical range")
    gross = 1+y/m
    cashflows = []
    for f in t["cashflows"]:
        df = gross**(-f["periods"])
        cashflows.append(dict(f, discountFactor=df, pv=f["amount"]*df))
    macaulay = sum(f["pv"]*f["years"] for f in cashflows)/dirty
    modified = macaulay/gross
    convexity = sum(f["pv"]*f["periods"]*(f["periods"]+1) for f in cashflows)/(dirty*m*m*gross*gross)
    dv01 = (price_at(t,y-BP)-price_at(t,y+BP))/2 if y-BP > -m else None
    return {"yield": y, "dirty": dirty, "clean": dirty-t["accrued"], "accrued": t["accrued"],
            "macaulay": macaulay, "modified": modified, "convexity": convexity, "dv01": dv01,
            "dv01Analytic": dirty*modified*BP, "previousCoupon": t["previousCoupon"],
            "nextCoupon": t["nextCoupon"], "cashflows": cashflows}


def solve_decreasing(fn, target, lo, hi):
    if not isfinite(target) or target <= 0:
        raise ValueError("Target dirty price must be positive")
    for _ in range(100):
        if fn(hi) <= target:
            break
        hi = 2*hi+1
    if fn(lo) < target or fn(hi) > target:
        raise ValueError("Price not bracketed")
    for _ in range(180):
        mid = (lo+hi)/2
        value = fn(mid)
        if abs(value-target) <= 1e-12*max(1,target):
            return mid
        if value > target:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def ytm(bond, clean):
    t = terms(bond)
    return solve_decreasing(lambda y: price_at(t,y), float(clean)+t["accrued"], -t["frequency"]+1e-8, 1)


def shock(bond, y, bps):
    a, dy = analytics(bond,y), bps*BP
    p = analytics(bond,y+dy)
    exact = p["dirty"]-a["dirty"]
    duration = -a["dirty"]*a["modified"]*dy
    second = duration+.5*a["dirty"]*a["convexity"]*dy**2
    return dict(bps=bps, shockedYield=y+dy, clean=p["clean"], dirty=p["dirty"], actualPnL=exact,
                durationPnL=duration, durationConvexityPnL=second, approxError=second-exact)


def validate_curve(curve):
    nodes = sorted((float(p["years"]),float(p["rate"])) for p in curve)
    if len(nodes)<2 or any(t<=0 or not isfinite(t) or not isfinite(r) for t,r in nodes) or len({t for t,r in nodes})!=len(nodes):
        raise ValueError("Curve must contain unique positive tenors and finite rates")
    return nodes


def curve_price(bond, curve, spread=0):
    t, nodes = terms(bond), validate_curve(curve)
    years, rates = zip(*nodes)
    if not isfinite(spread):
        raise ValueError("Spread must be finite")
    try:
        dirty = sum(f["amount"]*exp(-(float(np.interp(f["actualYears"],years,rates))+spread)*f["actualYears"])
                    for f in t["cashflows"])
    except OverflowError:
        dirty = float("inf")
    return dict(dirty=dirty,clean=dirty-t["accrued"],accrued=t["accrued"])


def z_spread(bond, curve, clean):
    t = terms(bond)
    return solve_decreasing(lambda s:curve_price(bond,curve,s)["dirty"],clean+t["accrued"],-1,1)


def key_rate_dv01(bond, curve, spread=0):
    nodes = validate_curve(curve)
    ans = []
    for i,(tenor,_) in enumerate(nodes):
        up = [dict(years=t,rate=r+(BP if j==i else 0)) for j,(t,r) in enumerate(nodes)]
        dn = [dict(years=t,rate=r-(BP if j==i else 0)) for j,(t,r) in enumerate(nodes)]
        ans.append(dict(tenor=tenor,dv01=(curve_price(bond,dn,spread)["dirty"]-curve_price(bond,up,spread)["dirty"])/2))
    return ans

