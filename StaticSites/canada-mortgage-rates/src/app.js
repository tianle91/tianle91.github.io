'use strict';
const DATA=JSON.parse(document.getElementById('dataset').textContent);
const CONTEXT=JSON.parse(document.getElementById('rate-context').textContent);
const $=id=>document.getElementById(id);
function svgNode(tag,attrs={},value){const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,v);if(value!==undefined)e.textContent=value;return e;}
function addSource(source){const li=document.createElement('li'),a=document.createElement('a');a.textContent=source.name;a.href=source.url;a.target='_blank';a.rel='noopener';li.append(a);$('source-list').append(li);}
DATA.sources.forEach(addSource);
CONTEXT.sources.forEach(addSource);
$('snapshot').textContent='Historical dataset acquired '+DATA.retrieved_at.slice(0,10)+'. Rate snapshot checked '+CONTEXT.checked_at+'.';
$('context-date').textContent='Checked '+CONTEXT.checked_at+' · dates differ by measure';
const rateGroup=DATA.groups.find(g=>g.id==='mortgage_rates'),latest=rateGroup.series[0].points.at(-1);
for(const item of [
 {label:'Bank of Canada policy rate',rate:CONTEXT.policy.rate,note:'Announced '+CONTEXT.policy.date},
 {label:'Prime rate · RBC',rate:CONTEXT.prime.rate,note:'Effective '+CONTEXT.prime.date},
 {label:'Observed mortgage average',rate:latest.value,note:latest.period+' · uninsured fixed, 5+ years'},
]){const card=document.createElement('div');card.className='rate-card';const label=document.createElement('span'),value=document.createElement('strong'),note=document.createElement('small');label.textContent=item.label;value.textContent=item.rate.toFixed(2)+'%';note.textContent=item.note;card.append(label,value,note);$('rate-cards').append(card);}
$('offer-context').textContent='Advertised example · RBC 5-year fixed '+CONTEXT.offer.fixed.toFixed(2)+'%, variable '+CONTEXT.offer.variable.toFixed(2)+'% · checked '+CONTEXT.checked_at+'. These are conditional offers, not lending averages.';
