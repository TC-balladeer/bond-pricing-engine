'use strict';
const fs=require('node:fs'),path=require('node:path'),B=require('./bond');
const input=process.argv[2]||path.join(__dirname,'market_data','treasury_auctions.json');
const raw=JSON.parse(fs.readFileSync(input,'utf8').replace(/^\uFEFF/,''));
if(!Array.isArray(raw)||!raw.length)throw Error('Provide a nonempty array using the published treasury_auctions.json schema.');
const out=path.join(__dirname,'results');fs.mkdirSync(out,{recursive:true});
let rows=[],shocks=[];
for(const bond of raw){
  if(!Number.isFinite(bond.reportedCleanPrice)||!Number.isFinite(bond.reportedAccruedPer1000)||bond.face!==100)throw Error('Require reported clean price, accrued per 1,000, and a face of 100.');
  const a=B.analytics(bond,bond.yield),publishedAccrued=bond.reportedAccruedPer1000/10,dirty=bond.reportedCleanPrice+publishedAccrued;
  const recovered=B.ytm(bond,bond.reportedCleanPrice);
  rows.push({cusip:bond.id,auction_date:bond.auctionDate,settlement:bond.settlement,maturity:bond.maturity,coupon_pct:bond.coupon*100,published_yield_pct:bond.yield*100,published_clean:bond.reportedCleanPrice,model_clean:a.clean,clean_error:a.clean-bond.reportedCleanPrice,published_accrued:publishedAccrued,model_accrued:a.accrued,accrued_error:a.accrued-publishedAccrued,published_dirty:dirty,model_dirty:a.dirty,implied_yield_pct:recovered*100,yield_error_bp:(recovered-bond.yield)*10000,modified_duration:a.modified,dv01_per_100:a.dv01,convexity:a.convexity});
  for(const bp of [-200,-100,-50,0,50,100,200])shocks.push({cusip:bond.id,shock_bp:bp,...B.shock(bond,bond.yield,bp)});
}
function csv(file,rows){const keys=Object.keys(rows[0]),esc=v=>'"'+String(typeof v==='number'?v.toFixed(10):v??'').replaceAll('"','""')+'"';fs.writeFileSync(path.join(out,file),[keys.map(esc).join(','),...rows.map(r=>keys.map(k=>esc(r[k])).join(','))].join('\n')+'\n')}
csv('market_validation.csv',rows);csv('market_yield_stresses.csv',shocks);
const maximumAbsoluteCleanError=Math.max(...rows.map(r=>Math.abs(r.clean_error))),maximumAbsoluteAccruedError=Math.max(...rows.map(r=>Math.abs(r.accrued_error)));
console.table(rows.map(x=>({cusip:x.cusip,published:x.published_clean,model:x.model_clean.toFixed(6),error:x.clean_error.toFixed(8),yield_error_bp:x.yield_error_bp.toFixed(6),modified_duration:x.modified_duration.toFixed(4)})));
console.log({maximumAbsoluteCleanError,maximumAbsoluteAccruedError});
fs.writeFileSync(path.join(out,'market_validation.json'),JSON.stringify({provenance:'TreasuryDirect reported auction terms and prices; stress rows are modeled sensitivities, not later observed prices.',rows,shocks,maximumAbsoluteCleanError,maximumAbsoluteAccruedError},null,2));
