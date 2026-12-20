'use strict';
const fs=require('fs'),path=require('path'),B=require('./bond'),cases=require('./sample_bonds.json'),curve=require('./sample_curve.json');
const args=process.argv.slice(2),out=path.join(__dirname,'results');fs.mkdirSync(out,{recursive:true});
const csv=(name,rows)=>{let keys=Object.keys(rows[0]),esc=v=>'"'+String(v??'').replaceAll('"','""')+'"';fs.writeFileSync(path.join(out,name),[keys.map(esc).join(','),...rows.map(r=>keys.map(k=>esc(typeof r[k]==='number'?Number(r[k].toFixed(10)):r[k])).join(','))].join('\n')+'\n')};
const selected=args.length?cases.filter(b=>b.id===args[0]):cases;if(!selected.length)throw Error('Unknown case: '+args[0]);
let summary=[],shocks=[],cashflows=[],keyRates=[];
for(let b of selected){let y=args[1]===undefined?b.yield:Number(args[1])/100,a=B.analytics(b,y),spread=B.zSpread(b,curve,a.clean);
summary.push({id:b.id,description:b.description,frequency:b.frequency,day_count:b.dayCount,settlement:b.settlement,maturity:b.maturity,coupon_pct:b.coupon*100,yield_pct:y*100,dirty:a.dirty,accrued:a.accrued,clean:a.clean,ytm_recovered_pct:B.ytm(b,a.clean)*100,macaulay_years:a.macaulay,modified_years:a.modified,convexity:a.convexity,dv01_per_face:a.dv01,illustrative_curve_zspread_bps:spread*10000});
for(let bp of [-200,-100,-50,-25,0,25,50,100,200])shocks.push({id:b.id,...B.shock(b,y,bp)});
for(let c of a.cashflows)cashflows.push({id:b.id,...c});
for(let k of B.keyRateDV01(b,curve,spread))keyRates.push({id:b.id,...k});
}
csv('valuation_summary.csv',summary);csv('yield_shocks.csv',shocks);csv('cashflows.csv',cashflows);csv('key_rate_dv01.csv',keyRates);
fs.writeFileSync(path.join(out,'results.json'),JSON.stringify({provenance:'All bond terms and zero curve are synthetic scenarios, not traded instruments or live quotes.',summary,shocks,cashflows,keyRates},null,2));
console.table(summary.map(x=>({id:x.id,clean:x.clean.toFixed(4),dirty:x.dirty.toFixed(4),duration:x.modified_years.toFixed(4),DV01:x.dv01_per_face.toFixed(5),zspread_bp:x.illustrative_curve_zspread_bps.toFixed(2)})));
console.log('Results written to '+out);
