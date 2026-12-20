"""Native Python interactive bond calculator (Tkinter + Matplotlib)."""
import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from run import load
import bond as B

def main():
    root=tk.Tk(); root.title("Bond Pricing and Interest Rate Risk")
    root.geometry("1000x650")
    cases={b["id"]:b for b in load("sample_bonds.json")+load("market_data/treasury_auctions.json")}
    controls=ttk.Frame(root,padding=16); controls.pack(side="left",fill="y")
    chart=ttk.Frame(root,padding=12); chart.pack(side="right",fill="both",expand=True)
    choice=tk.StringVar(value=next(iter(cases)))
    ttk.Label(controls,text="Instrument preset").pack(anchor="w")
    selector=ttk.Combobox(controls,textvariable=choice,values=list(cases),state="readonly",width=24); selector.pack(fill="x",pady=(0,12))
    fields={}
    for key,label in [("face","Face amount"),("coupon","Annual coupon (%)"),("yield","Annual yield (%)"),("frequency","Coupon payments per year"),("settlement","Settlement (YYYY-MM-DD)"),("maturity","Maturity (YYYY-MM-DD)"),("dayCount","Day count"),("target","Target clean price (optional)")]:
        ttk.Label(controls,text=label).pack(anchor="w")
        fields[key]=tk.StringVar()
        if key=="dayCount":
            ttk.Combobox(controls,textvariable=fields[key],values=["ACT/ACT","30E/360"],state="readonly").pack(fill="x")
        else: ttk.Entry(controls,textvariable=fields[key],width=26).pack(fill="x")
    result=tk.StringVar()
    figure=Figure(figsize=(6,4),dpi=100); ax=figure.add_subplot(111)
    canvas=FigureCanvasTkAgg(figure,master=chart); canvas.get_tk_widget().pack(fill="both",expand=True)
    ttk.Label(chart,textvariable=result,justify="left",font=("Consolas",11)).pack(fill="x",pady=8)
    def reprice():
        try:
            b=dict(face=float(fields["face"].get()),coupon=float(fields["coupon"].get())/100,
                   frequency=int(fields["frequency"].get()),settlement=fields["settlement"].get(),
                   maturity=fields["maturity"].get(),dayCount=fields["dayCount"].get())
            y=float(fields["yield"].get())/100; a=B.analytics(b,y)
            target=fields["target"].get().strip()
            implied=B.ytm(b,float(target))*100 if target else None
            result.set(f"Clean: {a['clean']:.6f}    Dirty: {a['dirty']:.6f}    Accrued: {a['accrued']:.6f}\n"
                       f"Modified duration: {a['modified']:.4f}    Convexity: {a['convexity']:.4f}\n"
                       f"DV01: {a['dv01']:.6f}"+(f"    Implied YTM: {implied:.5f}%" if implied is not None else ""))
            shocks=[B.shock(b,y,bp) for bp in range(-200,201,25) if y+bp/10000>-b["frequency"]]
            ax.clear()
            for k,label in [("actualPnL","Exact repricing"),("durationPnL","Duration"),("durationConvexityPnL","Duration + convexity")]:
                ax.plot([s["bps"] for s in shocks],[s[k] for s in shocks],label=label)
            ax.set(xlabel="Yield shock (bp)",ylabel="Currency P&L",title="Interest-rate sensitivity"); ax.axhline(0,color="gray",lw=.7); ax.grid(alpha=.2); ax.legend()
            figure.tight_layout(); canvas.draw()
        except (ValueError,TypeError,OverflowError) as error: messagebox.showerror("Invalid entry",str(error))
    def select(_=None):
        b=cases[choice.get()]
        for key in fields:
            value=b.get(key,"")
            if key in ("coupon","yield"): value*=100
            if key=="target": value=b.get("reportedCleanPrice","")
            fields[key].set(str(value))
        reprice()
    ttk.Button(controls,text="Reprice bond",command=reprice).pack(fill="x",pady=12)
    selector.bind("<<ComboboxSelected>>",select); select()
    root.mainloop()

if __name__=="__main__": main()

