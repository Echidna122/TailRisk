const $ = id => document.getElementById(id);
const methods = ['Historical','Parametric','Monte Carlo'];
const colors = ['#204c3c','#85a993','#c59057'];
let result, mode='loss', zoomStress=false;
const pct = (n,d=2) => n == null ? 'N/A' : (n*100).toFixed(d)+'%';
const money = n => '₹'+(n/100000).toFixed(2)+'L';
const pvalue = n => n == null ? 'N/A' : n<.0001 ? '<0.0001' : n.toFixed(4);
function escapeHTML(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
async function run(){
 const weights=[0,1,2].map(i=>Number($('w'+i).value)/100);
 if(weights.some(w=>!Number.isFinite(w)||w<0)||Math.abs(weights.reduce((a,b)=>a+b,0)-1)>1e-8){$('status').className='error';$('status').textContent='Portfolio weights must be nonnegative and sum to 100%.';return;}
 const period=$('period').value;
 const params=new URLSearchParams({confidence:$('confidence').value,window:$('window').value,notional:$('notional').value,weights:weights.join(','),simulations:$('simulations').value,df:$('df').value,seed:$('seed').value,start:period==='all'?'2019-01-01':period+'-01-01',end:period==='all'?'2021-12-31':period+'-12-31'});
 $('run').disabled=true;$('export').disabled=true;$('status').className='';$('status').textContent='Computing rolling forecasts and coverage tests…';
 try{const response=await fetch('/api/analysis?'+params);const data=await response.json();if(!response.ok)throw Error(data.error);result=data;render();$('status').textContent=`${data.rows.length.toLocaleString()} out-of-sample forecasts · ${data.config.window}-day lookback · seeded simulation · actual index history`;$('export').disabled=false;}
 catch(e){$('status').className='error';$('status').textContent=e.message+' Previous results, if shown, remain unchanged.';}
 finally{$('run').disabled=false;}
}
function render(){
 const {summary:s,config:c,overview:o}=result;const hs=s.Historical;
 document.querySelector('.study-stamp strong').textContent=c.start.slice(0,4)+' — '+c.end.slice(0,4);
 const kpis=[['Historical VaR',money(hs.mean_var*c.notional),`${pct(c.confidence,1)} confidence · average one-day VaR`,'↘'],['Expected Shortfall',money(hs.mean_es*c.notional),'Historical · average tail loss estimate','⌁'],['Maximum drawdown',pct(o.max_drawdown),'Daily rebalanced portfolio · study period','↙'],['VaR exceptions',`${hs.exceptions} <span style="font-size:15px;color:#98a18c">/ ${hs.n}</span>`,`${hs.expected.toFixed(1)} expected · historical method`,'⊞']];
 $('kpis').innerHTML=kpis.map((k,i)=>`<article class="kpi ${i===0?'featured':''}"><div class="kpi-label">${k[0]}<span>${k[3]}</span></div><div class="kpi-value">${k[1]}</div><div class="kpi-sub">${k[2]}</div></article>`).join('');
 const descriptions=['Observed losses, without a distributional assumption.','A Gaussian benchmark using rolling portfolio moments.',`Student-t · ν = ${c.df} · ${c.simulations.toLocaleString()} scenarios · seed ${c.seed}.`];
 const maxES=Math.max(...methods.map(m=>s[m].mean_es));
 $('model-cards').innerHTML=methods.map((m,i)=>`<article class="panel model-card" style="--model:${colors[i]}"><div class="model-top"><span class="model-icon">${['▥','⌒','∿'][i]}</span><span class="model-number">MODEL 0${i+1}</span></div><h3>${m}${i===1?' · Normal':i===2?' · Student-t':''}</h3><p>${descriptions[i]}</p><div class="model-metrics"><div><small>VALUE AT RISK</small><strong>${money(s[m].mean_var*c.notional)}</strong></div><div><small>EXPECTED SHORTFALL</small><strong>${money(s[m].mean_es*c.notional)}</strong></div></div><div class="mini-bar"><span style="width:${Math.max(0,s[m].mean_es/maxES*100)}%"></span></div><div class="model-caption"><span>Mean ES / portfolio value</span><span>${pct(s[m].mean_es)}</span></div></article>`).join('');
 $('backtest-rows').innerHTML=methods.map((m,i)=>{const t=s[m];return `<tr><td><i class="asset" style="display:inline-block;background:${colors[i]}"></i> ${m}</td><td>${t.exceptions} <span class="muted">/ ${t.expected.toFixed(1)} expected</span></td><td>${pct(t.rate)}</td><td>${pvalue(t.kupiec_p)}</td><td>${pvalue(t.independence_p)}</td><td>${pvalue(t.conditional_p)}</td><td><span class="badge ${t.conditional_p==null?'na':t.conditional_p<.05?'fail':''}">${t.conditional_p==null?'Unavailable':t.conditional_p<.05?'Reject':'Not rejected'}</span></td></tr>`}).join('');
 $('stress-return').innerHTML=o.stress_return==null?'N/A<small>March 2020 is outside the selected evaluation period</small>':`${pct(o.stress_return)}<small>March 2020 compounded portfolio return</small>`;
 $('stress-cards').innerHTML=methods.map(m=>{const t=result.stress[m],calm=result.calm[m];return `<div class="stress-row"><b>${m}</b><div><small>STRESS EXCEPTIONS</small><strong>${t?t.exceptions+' / '+t.n:'N/A'}</strong><em>${t?pct(t.rate,1)+' exception rate':'Outside period'}</em></div><div><small>MEAN VAR UPLIFT</small><strong>${t&&calm?(t.mean_var/calm.mean_var).toFixed(2)+'×':'N/A'}</strong><em>${t&&calm?'vs. 2019 baseline':'Requires 2019 & March 2020'}</em></div></div>`}).join('');
 const p=result.provenance;
 $('provenance').innerHTML=`<b>${escapeHTML(p.provider)}</b><br>${escapeHTML(p.start)} – ${escapeHTML(p.end)} · ${p.rows} aligned closing observations · downloaded ${escapeHTML(p.retrieved_utc.slice(0,10))}<br>${escapeHTML(p.alignment)}. ${escapeHTML(p.price_type)}.<br>CSV SHA-256: <code>${escapeHTML(p.csv_sha256)}</code><br>The bundled sample is frozen for reproducibility; it is not a live market feed. Download and validation scripts are included in the project.`;
 const rejected=methods.filter(m=>s[m].conditional_p!=null&&s[m].conditional_p<.05);
 $('insight').innerHTML=`<span class="insight-icon">↗</span><div><b>${rejected.length?rejected.join(' & ')+' '+(rejected.length===1?'fails':'fail')+' conditional coverage.':'No model is rejected by conditional coverage.'}</b><p>${rejected.length?'The observed exception pattern is inconsistent with the selected VaR level at 5% significance.':'Non-rejection is not proof of accuracy; assess stress behavior and tail severity alongside coverage.'} Sparse transitions limit test reliability.</p></div><a href="#backtests">Inspect evidence →</a>`;
 $('sensitivity-asof').textContent='As of '+result.distribution.as_of;
 $('sensitivity-rows').innerHTML=result.sensitivity.map(r=>`<tr class="${Math.abs(r.confidence-c.confidence)<1e-8?'selected-confidence':''}"><td>${pct(r.confidence,1)}${Math.abs(r.confidence-c.confidence)<1e-8?' <span class="selected-label">SELECTED</span>':''}</td>${methods.map(m=>`<td>${pct(r[m].var)} <span class="muted">/ ${pct(r[m].es)}</span></td>`).join('')}</tr>`).join('');
 $('diagnostic-rows').innerHTML=methods.map(m=>`<tr><td>${m}</td><td>${(s[m].quantile_score*10000).toFixed(2)} bps</td><td>${pct(s[m].es_residual)}</td><td>${pvalue(s[m].exact_binomial_p)}</td></tr>`).join('');
 if(!result.stress.Historical)zoomStress=false;
 $('zoom-stress').disabled=!result.stress.Historical;
 drawChart();
}
function drawChart(){
 if(!result)return;
 const rows=zoomStress?result.rows.filter(r=>r.date>='2020-02-01'&&r.date<='2020-04-30'):result.rows,W=Math.max(250,$('main-chart').clientWidth),H=$('main-chart').clientHeight,p={l:42,r:15,t:20,b:30},w=W-p.l-p.r,h=H-p.t-p.b;
 $('zoom-stress').textContent=zoomStress?'Show full period ↗':'Focus on March 2020 ↗';
 $('chart-description').textContent=mode==='wealth'?'Cumulative growth of the daily rebalanced index portfolio':'Realized portfolio losses against rolling one-day VaR';
 $('chart-footnote').textContent=mode==='wealth'?'Starting wealth ₹100 at evaluation-period inception':'Positive values indicate losses · hover to inspect';
 $('chart-dates').textContent=rows[0].date+' → '+rows.at(-1).date;
 document.querySelectorAll('.legend>span').forEach(el=>el.hidden=mode==='wealth');
 const all=mode==='wealth'?rows.map(r=>r.wealth):rows.flatMap(r=>[r.loss,...methods.map(m=>r[m].var)]);
 let lo=Math.min(...all),hi=Math.max(...all);const pad=Math.max((hi-lo)*.12,.001);lo-=pad;hi+=pad;
 const x=i=>p.l+i/(rows.length-1||1)*w,y=v=>p.t+(hi-v)/(hi-lo)*h;
 let svg=`<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">`;
 const stress=rows.map((r,i)=>r.date>='2020-03-01'&&r.date<='2020-03-31'?i:-1).filter(i=>i>=0);
 if(stress.length)svg+=`<rect x="${x(stress[0])-2}" y="${p.t}" width="${x(stress.at(-1))-x(stress[0])+4}" height="${h}" fill="#f5ede1"/><text x="${x(stress[0])+4}" y="${p.t+10}" fill="#b49c7c" font-size="8">MAR 2020</text>`;
 for(let j=0;j<=4;j++){const v=lo+(hi-lo)*j/4;svg+=`<line x1="${p.l}" x2="${W-p.r}" y1="${y(v)}" y2="${y(v)}" stroke="#edf0e7"/><text x="${p.l-10}" y="${y(v)+3}" text-anchor="end" font-size="9" fill="#95a087">${mode==='wealth'?v.toFixed(0):pct(v,0)}</text>`;}
 if(mode==='loss')svg+=`<line x1="${p.l}" x2="${W-p.r}" y1="${y(0)}" y2="${y(0)}" stroke="#dce3d5"/>`;
 const path=get=>rows.map((r,i)=>(i?'L':'M')+x(i).toFixed(2)+','+y(get(r)).toFixed(2)).join(' ');
 if(mode==='wealth')svg+=`<path d="${path(r=>r.wealth)}" fill="none" stroke="#315b40" stroke-width="2"/>`;
 else{svg+=`<path d="${path(r=>r.loss)}" fill="none" stroke="#b4c1b3" stroke-width=".85"/>`;methods.forEach((m,i)=>svg+=`<path d="${path(r=>r[m].var)}" fill="none" stroke="${colors[i]}" stroke-width="1.7"/>`);}
 const ticks=W<650?3:6;
 for(let j=0;j<=ticks;j++){const i=Math.round(j*(rows.length-1)/ticks);svg+=`<text x="${x(i)}" y="${H-8}" text-anchor="${j===0?'start':j===ticks?'end':'middle'}" font-size="10" fill="#7e8d70">${rows[i].date.slice(0,7)}</text>`;}
 // Transparent hit targets provide precise date/value tooltips without chart dependencies.
 rows.forEach((r,i)=>svg+=`<rect data-point="${i}" x="${x(i)-w/rows.length/2}" y="${p.t}" width="${Math.max(1,w/rows.length)}" height="${h}" fill="transparent"><title>${r.date}\n${mode==='wealth'?'Wealth: ₹'+r.wealth.toFixed(2):'Loss: '+pct(r.loss)+'\n'+methods.map(m=>m+' VaR: '+pct(r[m].var)).join('\n')}</title></rect>`);
 $('main-chart').innerHTML=svg+'</svg>';
 $('main-chart').setAttribute('aria-label',mode==='wealth'?'Growth of a daily rebalanced portfolio starting at 100 rupees':'Daily realized portfolio losses and three rolling VaR forecasts; March 2020 shaded');
 $('main-chart').onpointermove=e=>{const index=e.target.dataset.point;if(index==null)return;const r=rows[Number(index)],tip=$('chart-tooltip');tip.hidden=false;tip.innerHTML=`<b>${r.date}</b>${mode==='wealth'?`<p>Portfolio wealth <strong>₹${r.wealth.toFixed(2)}</strong></p>`:`<p>Realized loss <strong>${pct(r.loss)}</strong></p>`+methods.map((m,i)=>`<p><i style="background:${colors[i]}"></i>${m}<strong>${pct(r[m].var)}${r[m].breach?' •':''}</strong></p>`).join('')}`;const rect=document.querySelector('.chart-panel').getBoundingClientRect();tip.style.left=Math.max(8,Math.min(e.clientX-rect.left+14,rect.width-238))+'px';tip.style.top=Math.max(5,e.clientY-rect.top-130)+'px';};
 $('main-chart').onpointerleave=()=>{$('chart-tooltip').hidden=true};
}
$('controls').addEventListener('submit',e=>{e.preventDefault();run()});
$('chart-mode').addEventListener('click',e=>{if(!e.target.dataset.mode)return;mode=e.target.dataset.mode;document.querySelectorAll('#chart-mode button').forEach(b=>b.classList.toggle('selected',b===e.target));drawChart()});
$('export').addEventListener('click',()=>{if(!result)return;const blob=new Blob([JSON.stringify(result,null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=`tailrisk-${result.config.confidence}-${result.config.window}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)});
document.querySelectorAll('nav a').forEach(a=>a.addEventListener('click',()=>{document.querySelectorAll('nav a').forEach(b=>b.classList.remove('active'));a.classList.add('active')}));
$('benchmark').addEventListener('click',()=>{const single=$('w0').value==='100'&&$('w1').value==='0'&&$('w2').value==='0';[0,1,2].forEach(i=>$('w'+i).value=(single?[60,25,15]:[100,0,0])[i]);$('benchmark').textContent=single?'Use Nifty 50 only ↗':'Restore diversified mix ↗';run()});
$('zoom-stress').addEventListener('click',()=>{zoomStress=!zoomStress;drawChart()});
document.querySelectorAll('input,select').forEach(el=>el.addEventListener('change',()=>{if(result){$('status').textContent='Settings changed — run analysis to update results.';$('status').className='pending';}}));
const observer=new IntersectionObserver(entries=>{for(const entry of entries){if(entry.isIntersecting){document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+entry.target.id));}}},{rootMargin:'-10% 0px -65% 0px'});document.querySelectorAll('main>section').forEach(section=>observer.observe(section));
let resizeTimer;window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(drawChart,150)});
$('export').disabled=true;run();
