'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),B=require('./bond');
const cases=JSON.parse(fs.readFileSync('market_data/treasury_auctions.json','utf8').replace(/^\uFEFF/,''));
for(const x of cases){
 const a=B.analytics(x,x.yield);
 assert.ok(Math.abs(a.clean-x.reportedCleanPrice)<.001,'Auction clean-price error: '+x.id);
 assert.ok(Math.abs(a.accrued-x.reportedAccruedPer1000/10)<.000001,'Auction accrued error: '+x.id);
 assert.ok(Math.abs(B.ytm(x,x.reportedCleanPrice)-x.yield)*10000<.01,'Auction yield error: '+x.id);
 console.log('PASS '+x.id+' official auction price, accrual and implied yield tolerances');
}
console.log(cases.length+' real-auction benchmark checks passed.');
