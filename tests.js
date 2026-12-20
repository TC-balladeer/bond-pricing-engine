'use strict';
const assert=require('node:assert/strict'),B=require('./bond'),cases=require('./sample_bonds.json'),curve=require('./sample_curve.json');
let n=0;function test(label,fn){fn();n++;console.log('PASS '+label)}
function near(x,y,tol=1e-8){assert.ok(Math.abs(x-y)<=tol, x+' != '+y)}
const p=cases[0];
test('Par coupon equals nominal yield',()=>near(B.analytics(p,.04).clean,100));
test('Independent annual closed form',()=>{let b={...p,frequency:1};let y=.05,c=4,k=5;near(B.analytics(b,y).dirty,c*(1-(1+y)**-k)/y+100*(1+y)**-k)});
test('Zero coupon price and duration',()=>{let a=B.analytics(cases[3],.038);near(a.dirty,100/1.038**3);near(a.macaulay,3)});
test('Premium bond above par, discount below par',()=>{assert.ok(B.analytics(cases[1],cases[1].yield).clean>100);assert.ok(B.analytics(cases[2],cases[2].yield).clean<100)});
test('All YTM round trips, including negative yields',()=>cases.forEach(x=>near(B.ytm(x,B.analytics(x,x.yield).clean),x.yield,1e-10)));
test('Clean + accrued = dirty; PV contributions reconcile',()=>cases.forEach(x=>{let a=B.analytics(x,x.yield);near(a.clean+a.accrued,a.dirty);near(a.cashflows.reduce((v,c)=>v+c.pv,0),a.dirty)}));
test('Coupon-date settlement excludes paid cash flow',()=>{let a=B.analytics(p,.04);near(a.accrued,0);assert.equal(a.cashflows.length,10);assert.ok(a.cashflows[0].date>p.settlement)});
test('30E/360 mid-period accrual',()=>{let a=B.analytics({...p,settlement:'2027-03-20',maturity:'2031-12-20',dayCount:'30E/360'},.04);near(a.accrued,1)});
test('ACT/ACT coupon fraction uses actual days',()=>{let a=B.analytics({...p,settlement:'2027-03-20'},.04);near(a.accrued,2*90/182)});
test('Month-end coupon schedule',()=>{let b={...p,settlement:'2026-02-27',maturity:'2027-08-31'};assert.equal(B.terms(b).next.toISOString().slice(0,10),'2026-02-28')});
test('Monotonicity and DV01 by centered reprice',()=>cases.forEach(x=>{let a=B.analytics(x,x.yield);assert.ok(a.dv01>0);near(a.dv01,a.dv01Analytic,2e-6);assert.ok(B.analytics(x,x.yield+.01).dirty<a.dirty)}));
test('Analytic convexity matches second derivative',()=>{let a=B.analytics(p,.04),h=.00001;let num=(B.analytics(p,.04+h).dirty+B.analytics(p,.04-h).dirty-2*a.dirty)/(h*h*a.dirty);near(a.convexity,num,.0001)});
test('Convexity improves small-shock P&L approximation',()=>{let x=B.shock(p,.04,50);assert.ok(Math.abs(x.approxError)<Math.abs(x.durationPnL-x.actualPnL))});
test('Flat continuous curve independent zero formula',()=>{let b=cases[3],cc=[{years:.1,rate:.03},{years:30,rate:.03}];let t=(Date.parse(b.maturity)-Date.parse(b.settlement))/86400000/365;near(B.curvePrice(b,cc).dirty,100*Math.exp(-.03*t))});
test('Curve z-spread recovers supplied spread',()=>cases.forEach(b=>near(B.zSpread(b,curve,B.curvePrice(b,curve,.017).clean),.017,1e-10)));
test('Key-rate DV01 sum approximates parallel curve DV01',()=>{let b=cases[2],up=curve.map(p=>({...p,rate:p.rate+.0001})),dn=curve.map(p=>({...p,rate:p.rate-.0001}));let parallel=(B.curvePrice(b,dn,.01).dirty-B.curvePrice(b,up,.01).dirty)/2;near(B.keyRateDV01(b,curve,.01).reduce((a,r)=>a+r.dv01,0),parallel,1e-6)});
test('Invalid terms and price rejected',()=>{assert.throws(()=>B.analytics({...p,settlement:p.maturity},.04));assert.throws(()=>B.analytics({...p,frequency:3},.04));assert.throws(()=>B.analytics(p,-2));assert.throws(()=>B.ytm(p,0));assert.throws(()=>B.analytics({...p,settlement:'2026-02-30'},.04));assert.throws(()=>B.curvePrice(p,[{years:1,rate:0}]))});
console.log(n+' tests passed.');
