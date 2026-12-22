/* TradePilot educational strategy engine. Uses public Binance Futures klines only.
   It generates research proposals, never places orders. */
const TP = (() => {
  const mean = a => a.reduce((s,x)=>s+x,0)/a.length;
  const ema = (a,p) => { if(a.length<p)return null; const k=2/(p+1); let v=mean(a.slice(0,p)); for(let i=p;i<a.length;i++)v=a[i]*k+v*(1-k); return v; };
  const rsi = (a,p=14) => { if(a.length<=p)return null; let g=0,l=0; for(let i=a.length-p;i<a.length;i++){const d=a[i]-a[i-1];if(d>0)g+=d;else l-=d;} if(l===0)return 100; return 100-100/(1+(g/p)/(l/p)); };
  const atrPct = bars => { const tr=[]; for(let i=Math.max(1,bars.length-14);i<bars.length;i++){const b=bars[i],q=bars[i-1];tr.push(Math.max(b.h-b.l,Math.abs(b.h-q.c),Math.abs(b.l-q.c)));} return mean(tr)/bars.at(-1).c*100; };
  const linreg = a => { const n=a.length,xm=(n-1)/2,ym=mean(a);let num=0,den=0;for(let i=0;i<n;i++){num+=(i-xm)*(a[i]-ym);den+=(i-xm)**2;}const slope=num/den,intercept=ym-slope*xm,res=a.map((v,i)=>v-(intercept+slope*i)),sd=Math.sqrt(mean(res.map(v=>v*v)));return {slope,mid:intercept+slope*(n-1),sd}; };
  const analyze = (bars, higher, btcBars) => {
    const c=bars.map(x=>x.c), last=bars.at(-1), vol=bars.slice(-20).map(x=>x.v), volRatio=last.v/mean(vol.slice(0,-1));
    const e8=ema(c,8),e13=ema(c,13),e21=ema(c,21),e34=ema(c,34),e55=ema(c,55),r=rsi(c),atr=atrPct(bars), htf=ema(higher.map(x=>x.c),21), htfLast=higher.at(-1).c;
    const ribbonBull=e8>e13&&e13>e21&&e21>e34&&e34>e55, ribbonBear=e8<e13&&e13<e21&&e21<e34&&e34<e55;
    const prevRsi=rsi(c.slice(0,-1)); const emaCrossUp=ema(c.slice(0,-1),8)<=ema(c.slice(0,-1),21)&&e8>e21, emaCrossDn=ema(c.slice(0,-1),8)>=ema(c.slice(0,-1),21)&&e8<e21;
    const mom=(c.at(-1)-c.at(-5))/c.at(-5)*100;
    const hh=bars.slice(-2,-1)[0], pp=(hh.h+hh.l+hh.c)/3, r1=2*pp-hh.l,s1=2*pp-hh.h;
    const recent=c.slice(-30), reg=linreg(recent), z=(last.c-reg.mid)/(reg.sd||1);
    const gains=c.slice(1).map((v,i)=>Math.max(0,v-c[i])), rmiBase=c.map((v,i)=>i>=5?v-c[i-5]:0); const rmi=rsi(rmiBase.slice(-30),14);
    const atrLow=atr<0.22, atrHigh=atr>0.85; const trendStrength=Math.abs(ema(c,21)-ema(c,55))/last.c*100;
    let regime='Range-bound'; if(atrLow)regime='Low-volatility'; else if(atrHigh)regime='High-volatility'; else if((ribbonBull||ribbonBear)&&trendStrength>0.18)regime='Trending';
    const scores={LONG:0,SHORT:0}; const evidence=[]; const add=(side,pts,msg)=>{scores[side]+=pts;evidence.push((side==='LONG'?'Bullish: ':'Bearish: ')+msg);};
    if(ribbonBull)add('LONG',2,'moving-average ribbon is aligned'); if(ribbonBear)add('SHORT',2,'moving-average ribbon is aligned');
    if(emaCrossUp&&r>50)add('LONG',2,'8/21 EMA bullish cross with RSI confirmation'); if(emaCrossDn&&r<50)add('SHORT',2,'8/21 EMA bearish cross with RSI confirmation');
    if(mom>0.25&&volRatio>1.15)add('LONG',1,'positive short-term momentum with above-average volume'); if(mom<-.25&&volRatio>1.15)add('SHORT',1,'negative short-term momentum with above-average volume');
    if(rmi>55&&htfLast>htf)add('LONG',1,'RMI and higher-timeframe trend synchronized'); if(rmi<45&&htfLast<htf)add('SHORT',1,'RMI and higher-timeframe trend synchronized');
    if(last.c>r1&&volRatio>1.2)add('LONG',1,'price reclaimed prior-session pivot resistance'); if(last.c<s1&&volRatio>1.2)add('SHORT',1,'price broke prior-session pivot support');
    if(z<-.8&&reg.slope>0)add('LONG',1,'regression channel pullback in rising channel'); if(z>.8&&reg.slope<0)add('SHORT',1,'regression channel rally in falling channel');
    if(r>72)evidence.push('Exit caution: RSI is overbought'); if(r<28)evidence.push('Exit caution: RSI is oversold');
    const btcRet=btcBars?(btcBars.at(-1).c/btcBars[Math.max(0,btcBars.length-5)].c-1)*100:null; const symRet=(last.c/c[Math.max(0,c.length-5)]-1)*100;
    const relative=btcRet===null?null:symRet-btcRet;
    const leader=relative===null?'Relative strength unavailable':relative>0.25?'Relative strength: outperforming BTC':'Relative weakness: underperforming BTC';
    const side=scores.LONG>=4&&scores.LONG>scores.SHORT+1?'LONG':scores.SHORT>=4&&scores.SHORT>scores.LONG+1?'SHORT':'NO TRADE';
    let confidence=Math.min(92,Math.round(42+Math.abs(scores.LONG-scores.SHORT)*9+(volRatio>1.2?5:0)+(ribbonBull||ribbonBear?7:0)));
    let reason='Insufficient strategy confluence or conflicting signals.';
    if(regime==='Low-volatility'){reason='Low volatility: preserve capital and wait for a clearer setup.';}
    else if(regime==='High-volatility'){reason='High volatility: reduce size, use volatility-aware stops and strict time exits; only consider a setup if risk limits remain satisfied.';}
    else if(side!=='NO TRADE')reason='Multiple strategy signals align; confirm liquidity, funding, open interest, news and whale-flow context before considering an order.';
    if(confidence<65||regime==='Low-volatility')return {regime,side:'NO TRADE',confidence,reason,evidence,leader,metrics:{rsi:r.toFixed(1),rmi:rmi.toFixed(1),atr:atr.toFixed(3)+'%',volume:volRatio.toFixed(2)+'x',momentum:mom.toFixed(2)+'%',regressionZ:z.toFixed(2)},strategies:['Moving Average Ribbon','Relative Strength/Weakness Exit','Momentum Scalping','Pivot Point Scalping','RMI Synchronization','Linear Regression Channel','EMA Crossover + RSI Filter']};
    return {regime,side,confidence,reason,evidence,leader,metrics:{rsi:r.toFixed(1),rmi:rmi.toFixed(1),atr:atr.toFixed(3)+'%',volume:volRatio.toFixed(2)+'x',momentum:mom.toFixed(2)+'%',regressionZ:z.toFixed(2)},strategies:['Moving Average Ribbon','Relative Strength/Weakness Exit','Momentum Scalping','Pivot Point Scalping','RMI Synchronization','Linear Regression Channel','EMA Crossover + RSI Filter']};
  };
  const candles=raw=>raw.map(x=>({o:+x[1],h:+x[2],l:+x[3],c:+x[4],v:+x[5]}));
  async function run(symbol,tf){const base='https://fapi.binance.com/fapi/v1/klines?symbol='+encodeURIComponent(symbol)+'&interval=';const [a,b,btc,m]=await Promise.all([fetch(base+tf+'&limit=150'),fetch(base+'1h&limit=100'),fetch('https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval='+tf+'&limit=20'),fetch('/api/market/'+encodeURIComponent(symbol))]);if(!a.ok||!b.ok)throw Error('Binance candle data unavailable. Try again later.');const result=analyze(candles(await a.json()),candles(await b.json()),btc.ok?candles(await btc.json()):null);let market=null;if(m.ok){market=await m.json();const oi=market.open_interest_change_5m_pct,imb=market.depth_imbalance_pct,fr=market.funding_rate;if(oi!==null&&oi>0.35&&result.metrics.momentum.endsWith('%')&&parseFloat(result.metrics.momentum)>0.2)result.evidence.push('Derivatives confirmation: open interest rose over the latest 5-minute sample while price momentum was positive.');if(oi!==null&&oi>0.35&&parseFloat(result.metrics.momentum)<-0.2)result.evidence.push('Derivatives caution: open interest rose while price momentum was negative; leverage build-up may be occurring.');if(imb!==null&&Math.abs(imb)>12)result.evidence.push('Order-book context: top-10 depth imbalance is '+imb.toFixed(1)+'% '+(imb>0?'bid-heavy':'ask-heavy')+'.');if(fr!==null&&Math.abs(fr)>0.0008)result.evidence.push('Funding is elevated ('+(fr*100).toFixed(4)+'%); crowded positioning risk should be considered.');result.market=market;}else{result.market=null;result.evidence.push('Derivatives context unavailable; signal uses candle-based evidence only.');}return result;}
  return {run};
})();
