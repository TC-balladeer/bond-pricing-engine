'use strict';
// Fixed-rate bullet bond analytics; currency inputs may be any consistent currency.
(function(root,factory){if(typeof module==='object')module.exports=factory();else root.Bond=factory()})(globalThis,()=>{
const DAY=86400000, BP=.0001;
function date(s){if(typeof s!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(s))throw Error('Use ISO dates YYYY-MM-DD.');let d=new Date(s+'T00:00:00Z');if(!Number.isFinite(+d)||d.toISOString().slice(0,10)!==s)throw Error('Invalid calendar date: '+s);return d}
const iso=d=>d.toISOString().slice(0,10), days=(a,b)=>(b-a)/DAY;
function addMonths(anchor,n){let y=anchor.getUTCFullYear(),m=anchor.getUTCMonth()+n,dom=anchor.getUTCDate();let month=new Date(Date.UTC(y,m,1)),last=new Date(Date.UTC(month.getUTCFullYear(),month.getUTCMonth()+1,0)).getUTCDate();let aLast=new Date(Date.UTC(y,anchor.getUTCMonth()+1,0)).getUTCDate();return new Date(Date.UTC(month.getUTCFullYear(),month.getUTCMonth(),dom===aLast?last:Math.min(dom,last)))}
function dayCount(a,b,basis){if(basis==='ACT/ACT')return days(a,b);if(basis==='30E/360')return 360*(b.getUTCFullYear()-a.getUTCFullYear())+30*(b.getUTCMonth()-a.getUTCMonth())+Math.min(30,b.getUTCDate())-Math.min(30,a.getUTCDate());throw Error('Unsupported day-count basis.')}
function terms(b){
 let m=Number(b.frequency),face=Number(b.face),c=Number(b.coupon),settle=date(b.settlement),mat=date(b.maturity),basis=b.dayCount||'ACT/ACT';
 if(![1,2,4,12].includes(m)||!Number.isFinite(face)||face<=0||!Number.isFinite(c)||c<0||settle>=mat)throw Error('Require positive face, nonnegative coupon, supported frequency, and settlement before maturity.');
 if(!['ACT/ACT','30E/360'].includes(basis))throw Error('Unsupported day-count basis.');
 let sch=[mat],previous;
 for(let i=1;i<=1200;i++){let d=addMonths(mat,-i*12/m);if(d<=settle){previous=d;break}sch.unshift(d)}
 if(!previous)throw Error('Maturity beyond schedule limit.');
 let next=sch[0],period=dayCount(previous,next,basis);if(period<=0)throw Error('Invalid coupon period.');
 let elapsed=dayCount(previous,settle,basis)/period,remaining=Math.max(0,1-elapsed);
 let coupon=face*c/m,accrued=coupon*elapsed;
 return {face,c,m,settle,mat,basis,previous,next,elapsed,accrued,cashflows:sch.map((d,i)=>({date:iso(d),periods:remaining+i,years:(remaining+i)/m,actualYears:days(settle,d)/365,coupon,principal:i===sch.length-1?face:0,amount:coupon+(i===sch.length-1?face:0)}))};
}
function priceAt(t,y){if(!Number.isFinite(y)||y<=-t.m)throw Error('Yield must exceed -coupon frequency.');let gross=1+y/t.m;let sum=0;
 for(let cf of t.cashflows)sum+=cf.amount*Math.pow(gross,-cf.periods);
 return sum;
}
function analytics(b,y){let t=terms(b);y=Number(y);let dirty=priceAt(t,y),g=1+y/t.m;if(!Number.isFinite(dirty)||dirty<=0)throw Error('Price outside numeric range.');
 let cashflows=t.cashflows.map(cf=>({...cf,discountFactor:g**(-cf.periods),pv:cf.amount*g**(-cf.periods)}));
 let macaulay=cashflows.reduce((s,f)=>s+f.pv*f.years,0)/dirty;
 let modified=macaulay/g;
 let convexity=cashflows.reduce((s,f)=>s+f.pv*f.periods*(f.periods+1),0)/(dirty*t.m*t.m*g*g);
 let dv01Analytic=dirty*modified*BP;
 let dv01=y-BP>-t.m?(priceAt(t,y-BP)-priceAt(t,y+BP))/2:null;
 return {yield:y,dirty,clean:dirty-t.accrued,accrued:t.accrued,macaulay,modified,convexity,dv01,dv01Analytic,previousCoupon:iso(t.previous),nextCoupon:iso(t.next),cashflows};
}
function solveDecreasing(fn,target,lo,hi){if(!(Number.isFinite(target)&&target>0))throw Error('Target dirty price must be positive.');
 let low=fn(lo),high=fn(hi),n=0;
 while(high>target&&n++<100){hi=2*hi+1;high=fn(hi)}
 if(low<target||high>target||Number.isNaN(low)||Number.isNaN(high))throw Error('Price not bracketed.');
 for(let i=0;i<180;i++){let mid=(lo+hi)/2,p=fn(mid);if(Math.abs(p-target)<=1e-11*Math.max(1,target))return mid;if(p>target)lo=mid;else hi=mid;}
 return(lo+hi)/2;
}
function ytm(b,clean){let t=terms(b);return solveDecreasing(y=>priceAt(t,y),Number(clean)+t.accrued,-t.m+1e-8,1)}
function shock(b,y,bps){let a=analytics(b,y),dy=bps*BP,p=analytics(b,y+dy),actual=p.dirty-a.dirty,duration=-a.dirty*a.modified*dy,second=duration+.5*a.dirty*a.convexity*dy*dy;return {bps,shockedYield:y+dy,clean:p.clean,dirty:p.dirty,actualPnL:actual,durationPnL:duration,durationConvexityPnL:second,approxError:second-actual}}
function curveValidate(curve){let r=curve.map(p=>({years:Number(p.years),rate:Number(p.rate)})).sort((a,b)=>a.years-b.years);if(r.length<2||r.some((p,i)=>!Number.isFinite(p.years)||p.years<=0||!Number.isFinite(p.rate)||(i&&p.years<=r[i-1].years)))throw Error('Curve requires unique positive tenors and finite rates.');return r}
function zero(r,t){if(t<=r[0].years)return r[0].rate;if(t>=r.at(-1).years)return r.at(-1).rate;let i=r.findIndex(p=>p.years>=t),a=r[i-1],b=r[i];return a.rate+(b.rate-a.rate)*(t-a.years)/(b.years-a.years)}
function curvePrice(b,curve,spread=0){let s=terms(b),r=curveValidate(curve);if(!Number.isFinite(spread))throw Error('Spread must be finite.');let dirty=s.cashflows.reduce((a,f)=>a+f.amount*Math.exp(-(zero(r,f.actualYears)+spread)*f.actualYears),0);return {dirty,clean:dirty-s.accrued,accrued:s.accrued}}
function zSpread(b,curve,clean){let t=terms(b);return solveDecreasing(z=>curvePrice(b,curve,z).dirty,Number(clean)+t.accrued,-1,1)}
function keyRateDV01(b,curve,spread=0){let r=curveValidate(curve);return r.map((p,i)=>{let up=r.map((q,j)=>({...q,rate:q.rate+(i===j?BP:0)})),down=r.map((q,j)=>({...q,rate:q.rate-(i===j?BP:0)}));return {tenor:p.years,dv01:(curvePrice(b,down,spread).dirty-curvePrice(b,up,spread).dirty)/2}})}
return {terms,analytics,ytm,shock,curvePrice,zSpread,keyRateDV01,addMonths,date,dayCount};
});
