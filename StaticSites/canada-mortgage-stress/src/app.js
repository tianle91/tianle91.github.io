'use strict';
const DATA = JSON.parse(document.getElementById('dataset').textContent);
const T = MortgageTimeline;
const $ = id => document.getElementById(id);
const arrears = DATA.groups.find(group => group.id === 'cba');
const state = { bank:true, bankType:'cba', forecast:true, canada:false,
  inspect:arrears.series[0].points.at(-1).period };
const colorFor = series => series.name === 'Canada' ? 'var(--price)' : 'var(--bank)';
let selected = [];
let width = 900;
let layout = {};

function text(tag, value, className) {
  const el = document.createElement(tag);
  el.textContent = value;
  if (className) el.className = className;
  return el;
}
function svgNode(tag, attrs = {}, value) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, val] of Object.entries(attrs)) el.setAttribute(key, String(val));
  if (value !== undefined) el.textContent = value;
  return el;
}
function format(value, unit) {
  return unit === 'CAD' ? '$' + Math.round(value).toLocaleString('en-CA') : value.toFixed(2) + '%';
}
function useSharedHistory() {
  [state.coverageStart,state.coverageEnd] = T.sharedBounds(DATA,state);
  const years = T.overlapYears(DATA,state);
  if (!years.length) throw new Error('The series have no years in common.');
  state.from = years[0];
  state.to = years.at(-1);
}
const visibleSourceURLs = new Set(DATA.groups.filter(g=>['cba','outlook','lenders','power_sale','power_sale_homes','power_sale_transfers'].includes(g.id)).flatMap(g=>[g.source_url,g.download_url]));
for (const source of DATA.sources.filter(s=>visibleSourceURLs.has(s.url))) {
  const li = document.createElement('li');
  const link = text('a', source.name);
  link.href = source.url;
  link.target = '_blank';
  link.rel = 'noopener';
  li.append(link);
  $('source-list').append(li);
}
$('snapshot').textContent = 'Dataset updated ' + DATA.retrieved_at.slice(0,10) +
  '.';

function xAt(date) {
  const [start, end] = T.domain(state);
  return layout.left + (date - start) / (end - start) * layout.plotWidth;
}
function ticks() {
  const [start,end] = T.domain(state);
  const withStart = ticks => {
    if (!ticks.length || ticks[0].date > start) ticks.unshift({date:start,label:String(state.from)});
    return ticks;
  };
  const span = state.to - state.from + 1;
  if (span === 1) return withStart([0,3,6,9,12].map(month => ({date:Date.UTC(state.from,month,1),
    label:month === 12 ? String(state.to+1) : ['Jan','Apr','Jul','Oct'][month/3]}))
    .filter(tick => tick.date >= start && tick.date <= end));
  const target = Math.max(2, Math.floor(layout.plotWidth/70));
  const step = [1,2,5,10,20].find(step => step >= span/target) || 20;
  const result = [];
  for (let year = Math.ceil(state.from/step)*step; year <= state.to+1; year += step) {
    result.push({date:Date.UTC(year,0,1),label:String(year)});
  }
  return withStart(result.filter(tick => tick.date >= start && tick.date <= end));
}

function inspectMonth(period) {
  const [start,end] = T.domain(state);
  const min = new Date(start).toISOString().slice(0,7);
  const max = new Date(end).toISOString().slice(0,7);
  state.inspect = period < min ? min : period > max ? max : period;
  const cursor = document.querySelector('.shared-cursor');
  if (cursor) {
    const x = xAt(T.stamp(state.inspect));
    cursor.setAttribute('x1', x);
    cursor.setAttribute('x2', x);
  }
  $('inspect-period').textContent = state.inspect;
  $('readout').replaceChildren();
  for (const series of selected) {
    const match = T.nearestObservation(series,state.inspect,'Monthly',state);
    if (!match) continue;
    const row = text('div', '', 'readout-row');
    row.dataset.color = colorFor(series);
    row.dataset.plotX = xAt(T.stamp(match.period));
    row.dataset.plotY = layout.yAt(match.value);
    row.append(text('span',series.forecast ? series.name : series.name + ' bank arrears'));
    const detail = text('span','','readout-value');
    detail.append(text('strong',format(match.value,'%')));
    if (!series.forecast) {
      detail.append(text('span',match.overdue.toLocaleString('en-CA') + ' accounts overdue',
        'readout-period'));
    }
    row.append(detail);
    $('readout').append(row);
  }
}

function render() {
  useSharedHistory();
  const [start,end] = T.domain(state);
  selected = T.panels(DATA,state)[0].series.map(series =>
    ({...series, points:T.pointsFor(series,state)}));
  $('chart').replaceChildren();
  width = Math.max(300,$('chart').clientWidth);
  layout = {left:width < 480 ? 58 : 76, right:24,
    top:32, bottom:45, height:width < 480 ? 330 : 390};
  layout.plotWidth = width-layout.left-layout.right;
  const {left,right,top,bottom,height} = layout;
  const plotBottom = height-bottom;
  const maximum = Math.max(...selected.flatMap(series => series.points.map(point => point.value)));
  const step = 0.1;
  const low = 0;
  const high = Math.ceil(maximum / step) * step + step;
  const yAt = index => plotBottom - (index - low) / (high - low) * (plotBottom - top);
  layout.yAt = yAt;
  const axisTitle = 'Mortgage accounts 90+ days overdue · %';
  const svg = svgNode('svg', {viewBox:`0 0 ${width} ${height}`,role:'img',tabindex:'0',
    'aria-label':`Bank mortgage arrears as a percentage of accounts. Use left and right arrow keys to inspect months.`,
    'data-domain-start':start,'data-domain-end':end});
  $('chart').append(svg);
  svg.append(svgNode('text',{x:left,y:15,class:'axis-title'},axisTitle));
  for (let index = low; index <= high; index += step) {
    const y = yAt(index);
    svg.append(svgNode('line',{x1:left,x2:width-right,y1:y,y2:y,class:index === 100 ? 'index-base' : 'gridline'}));
    svg.append(svgNode('text',{x:left-9,y:y+4,'text-anchor':'end',class:'axis'},index.toFixed(1) + '%'));
  }
  for (const tick of ticks()) {
    const x=xAt(tick.date);
    svg.append(svgNode('line',{x1:x,x2:x,y1:top,y2:plotBottom,class:'vertical-grid'}));
    const anchor=x < left+10 ? 'start' : x > width-right-10 ? 'end' : 'middle';
    svg.append(svgNode('text',{x,y:height-24,'text-anchor':anchor,class:'axis'},tick.label));
  }
  svg.append(svgNode('text',{x:left+layout.plotWidth/2,y:height-5,'text-anchor':'middle',class:'axis-title'},'Calendar time'));
  for (const series of selected) {
    const points = series.anchor ? [series.anchor, ...series.points] : series.points;
    const color = colorFor(series);
    const d = points.map((point,i) => (i ? 'L' : 'M') +
      xAt(T.stamp(point.period)).toFixed(2) + ',' + yAt(point.value).toFixed(2)).join(' ');
    svg.append(svgNode('path',{d,stroke:color,class:'series-line','data-metric':'bank',
      ...(series.forecast ? {'stroke-dasharray':'6 5','data-forecast':'true'} : {})}));
    for (const point of series.points) {
      const dot = svgNode('circle',{cx:xAt(T.stamp(point.period)),cy:yAt(point.value),r:series.forecast ? 1.25 : 2.5,
        fill:color,'data-metric':'bank','data-period':point.period,'data-status':point.status});
      dot.append(svgNode('title',{},series.name + ' · ' + point.period + ' · ' + format(point.value,'%')));
      svg.append(dot);
    }
  }
  svg.append(svgNode('line',{y1:top,y2:plotBottom,stroke:'var(--ink)','stroke-dasharray':'2 3',class:'shared-cursor'}));
  const overlay=svgNode('rect',{x:left,y:top,width:layout.plotWidth,height:plotBottom-top,fill:'transparent'});
  svg.append(overlay);
  plotHover(overlay, event=>{
    const bounds=svg.getBoundingClientRect();
    const x=(event.clientX-bounds.left)/bounds.width*width;
    const date = new Date(start + Math.max(0, Math.min(1, (x-left)/layout.plotWidth)) * (end-start));
    const year = date.getUTCFullYear();
    const month = date.getUTCMonth();
    const monthEnd = Date.UTC(year, month+1, 0);
    const before = date < monthEnd ? Date.UTC(year, month, 0) : monthEnd;
    const after = date < monthEnd ? monthEnd : Date.UTC(year, month+2, 0);
    const nearest = date - before <= after - date ? before : after;
    inspectMonth(new Date(nearest).toISOString().slice(0,7));
  });
  svg.addEventListener('keydown',event=>{
    if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
    event.preventDefault();
    const [year,month]=state.inspect.split('-').map(Number);
    const date=new Date(Date.UTC(year,month-1+(event.key==='ArrowLeft'?-1:1),1));
    const period=event.key==='Home'?state.from+'-01':event.key==='End'?state.to+'-12':date.toISOString().slice(0,7);
    inspectMonth(period);
    plotHover.showAtCursor('.shared-cursor');
  });
  $('series-label').textContent=new Date(start).toISOString().slice(0,7)+'–'+new Date(end).toISOString().slice(0,7)+
    (state.forecast ? ' · Dashed line shows the CMHC Fall 2026 forecast' : ' · Monthly observations');
  inspectMonth(state.inspect);
}
let resizeTimer;
window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(render,100);});
render();

document.getElementById('show-forecast').addEventListener('change',event=>{state.forecast=event.target.checked;render();});
$('show-canada').addEventListener('change',event=>{state.canada=event.target.checked;render();});
const lenders = DATA.groups.find(group => group.id === 'lenders');
$('lender-period').textContent = lenders.series[0].points.at(-1).period.replace('-Q',' Q');
for (const series of lenders.series) {
  const row = text('tr');
  const label = text('th',series.name === 'MIEs' ? 'Mortgage investment entities' : series.name);
  label.scope = 'row';
  row.append(label,text('td',format(series.points.at(-1).value,'%')));
  $('lender-values').append(row);
}
if(['#benchmark-title','#cost-title'].includes(location.hash))location.replace('../../canada-mortgage-rates/output/canada-mortgage-rates.html'+location.search+location.hash);
