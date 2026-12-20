"""Reproduce synthetic and TreasuryDirect market benchmarks and figures."""
from pathlib import Path
import csv
import json
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bond as B

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"

def load(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8-sig"))

def save(name, rows):
    with (OUT/name).open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def run(case_id=None, yield_pct=None):
    OUT.mkdir(exist_ok=True)
    cases, curve = load("sample_bonds.json"), load("sample_curve.json")
    if case_id:
        cases = [b for b in cases if b["id"]==case_id]
        if not cases:
            raise ValueError("Unknown bond case")
    summaries, shocks, flows, keys = [], [], [], []
    for b in cases:
        y = b["yield"] if yield_pct is None else yield_pct/100
        a=B.analytics(b,y)
        spread=B.z_spread(b,curve,a["clean"])
        summaries.append(dict(id=b["id"],description=b["description"],frequency=b["frequency"],day_count=b["dayCount"],
                              settlement=b["settlement"],maturity=b["maturity"],coupon_pct=b["coupon"]*100,yield_pct=y*100,
                              dirty=a["dirty"],accrued=a["accrued"],clean=a["clean"],ytm_recovered_pct=B.ytm(b,a["clean"])*100,
                              macaulay_years=a["macaulay"],modified_years=a["modified"],convexity=a["convexity"],
                              dv01_per_face=a["dv01"],illustrative_curve_zspread_bps=spread*10000))
        shocks.extend(dict(id=b["id"],**B.shock(b,y,bp)) for bp in [-200,-100,-50,-25,0,25,50,100,200])
        flows.extend(dict(id=b["id"],**f) for f in a["cashflows"])
        keys.extend(dict(id=b["id"],**k) for k in B.key_rate_dv01(b,curve,spread))
    for file,rows in [("valuation_summary.csv",summaries),("yield_shocks.csv",shocks),("cashflows.csv",flows),("key_rate_dv01.csv",keys)]:
        save(file,rows)
    (OUT/"results.json").write_text(json.dumps(dict(provenance="Illustrative bond and zero curve inputs",summary=summaries,shocks=shocks,cashflows=flows,keyRates=keys),indent=2),encoding="utf-8")
    rows, stresses = [], []
    for b in load("market_data/treasury_auctions.json"):
        a = B.analytics(b,b["yield"])
        actual = b["reportedCleanPrice"]
        accrued = b["reportedAccruedPer1000"]/10
        recovered=B.ytm(b,actual)
        rows.append(dict(cusip=b["id"],auction_date=b["auctionDate"],settlement=b["settlement"],maturity=b["maturity"],
                         coupon_pct=b["coupon"]*100,published_yield_pct=b["yield"]*100,published_clean=actual,
                         model_clean=a["clean"],clean_error=a["clean"]-actual,published_accrued=accrued,
                         model_accrued=a["accrued"],accrued_error=a["accrued"]-accrued,published_dirty=actual+accrued,
                         model_dirty=a["dirty"],implied_yield_pct=recovered*100,yield_error_bp=(recovered-b["yield"])*10000,
                         modified_duration=a["modified"],dv01_per_100=a["dv01"],convexity=a["convexity"]))
        stresses.extend(dict(cusip=b["id"],shock_bp=bp,**B.shock(b,b["yield"],bp)) for bp in [-200,-100,-50,0,50,100,200])
    save("market_validation.csv",rows)
    save("market_yield_stresses.csv",stresses)
    error=max(abs(r["clean_error"]) for r in rows)
    (OUT/"market_validation.json").write_text(json.dumps(dict(provenance="TreasuryDirect auction terms; stresses are modeled",rows=rows,shocks=stresses,maximumAbsoluteCleanError=error,maximumAbsoluteAccruedError=max(abs(r["accrued_error"]) for r in rows)),indent=2),encoding="utf-8")
    plot(rows,stresses)
    for r in rows:
        print(f"{r['cusip']}: actual {r['published_clean']:.6f}, model {r['model_clean']:.6f}, error {r['clean_error']:+.9f}")
    print(f"Maximum absolute clean-price error: {error:.9f} USD per 100 face")

def plot(rows, stresses):
    plt.rcParams.update({"svg.fonttype":"none","axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18})
    fig,ax=plt.subplots(1,2,figsize=(11,4.8),constrained_layout=True)
    x=np.arange(len(rows))
    labels=["5-year","10-year","30-year"]
    actual=[r["published_clean"] for r in rows]; model=[r["model_clean"] for r in rows]
    ax[0].plot(x,actual,"o-",color="#2469a0",lw=1.3,label="Published auction price")
    ax[0].plot(x,model,"x",color="#ba651e",ms=9,mew=2,label="Python model")
    ax[0].set_xticks(x,labels); ax[0].set_ylabel("USD per 100 face"); ax[0].set_title("Observed prices vs. valuation"); ax[0].legend(frameon=False)
    errors=[r["clean_error"] for r in rows]
    ax[1].bar(x,errors,color="#2469a0"); ax[1].axhline(0,color="black",lw=.8)
    ax[1].set_xticks(x,labels); ax[1].set_ylabel("Model minus reported (USD)"); ax[1].set_title("Clean price errors")
    for i,e in enumerate(errors):
        ax[1].annotate(f"{e:+.6f}",(i,e),xytext=(0,-6 if e<0 else 6),textcoords="offset points",ha="center",va="top" if e<0 else "bottom",fontsize=9)
    ax[1].margins(y=.28)
    fig.suptitle("U.S. Treasury auction price validation | August 2025",fontweight="bold",fontsize=15)
    for ext in ["png","svg"]: fig.savefig(OUT/f"market_validation_chart.{ext}",dpi=190,bbox_inches="tight")
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,5),constrained_layout=True)
    for label,row in zip(labels,rows):
        subset=[s for s in stresses if s["cusip"]==row["cusip"]]
        ax.plot([s["shock_bp"] for s in subset],[s["actualPnL"] for s in subset],marker="o",label=label)
    ax.axhline(0,color="black",lw=.7); ax.set(xlabel="Yield shock (basis points)",ylabel="Modeled P&L (USD per 100 face)",title="Interest-rate sensitivity of actual auction terms")
    ax.legend(frameon=False)
    for ext in ["png","svg"]: fig.savefig(OUT/f"yield_stress_chart.{ext}",dpi=190,bbox_inches="tight")
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case"); p.add_argument("--yield-pct",type=float)
    a=p.parse_args()
    run(a.case,a.yield_pct)

