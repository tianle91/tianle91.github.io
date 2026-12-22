(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const data = JSON.parse($('dataset').textContent);
  const integer = new Intl.NumberFormat('en-CA');
  const month = new Intl.DateTimeFormat('en-CA', {month:'short', year:'numeric', timeZone:'UTC'});
  const monthLabel = period => month.format(new Date(period + '-01T00:00:00Z'));
  const quarterLabel = period => 'Q' + Math.ceil(Number(period.slice(5)) / 3) + ' ' + period.slice(0,4);
  const money = millions => '$' + (millions / 1e6).toFixed(2) + 'T';
  const colors = {total:'var(--ink)', primary:'var(--bank)', secondary:'var(--price)', other:'#5168a4'};

  function svgNode(tag, attrs, label) {
    const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key,value] of Object.entries(attrs)) element.setAttribute(key,value);
    element.textContent = label ?? '';
    return element;
  }

  function readout(id, entries) {
    $(id).replaceChildren(...entries.map(([label,value]) => {
      const cell = document.createElement('div');
      const title = document.createElement('dt');
      const number = document.createElement('dd');
      title.textContent = label;
      const strong = document.createElement('strong');
      strong.textContent = value;
      number.append(strong);
      cell.append(title, number);
      return cell;
    }));
  }

  function timeline({id, series, label, tickLabel, inspect, description}) {
    const plot = $(id + '-plot');
    const picker = $(id + '-date');
    let records = [];
    let chart = null;

    function select(index) {
      const i = Math.max(0, Math.min(records.length - 1, index));
      const cursor = chart.x(i);
      picker.value = i;
      chart.guide.setAttribute('x1',cursor);
      chart.guide.setAttribute('x2',cursor);
      inspect(records[i]);
    }

    function render() {
      if (!records.length) return;
      const width = Math.max(240, plot.clientWidth);
      const left = 55, right = width - 13, top = 10, bottom = 164;
      const last = records.length - 1;
      const maximum = Math.max(...records.flatMap(row => series.map(([key]) => row[key])));
      const magnitude = 10 ** Math.floor(Math.log10(maximum / 4));
      const step = Math.ceil(maximum / (4 * magnitude)) * magnitude;
      const ceiling = Math.ceil(maximum / step) * step;
      const x = i => left + (right-left) * i / last;
      const y = value => bottom - (bottom-top) * value / ceiling;
      const svg = svgNode('svg',{viewBox:'0 0 ' + width + ' 194',role:'img',
        'aria-label':description + ' Use the period menu to inspect values.'});
      for (let i = 0; i <= Math.round(ceiling / step); i++) {
        const value = step*i;
        svg.append(svgNode('line',{x1:left,x2:right,y1:y(value),y2:y(value),class:'gridline'}),
          svgNode('text',{x:left-8,y:y(value)+4,class:'axis','text-anchor':'end'},tickLabel(value)));
      }
      for (const [key,color] of series) {
        const d = records.map((row,i) => (i ? 'L' : 'M') + x(i).toFixed(2) + ',' + y(row[key]).toFixed(2)).join(' ');
        svg.append(svgNode('path',{d,stroke:colors[color],class:'series-line'}));
      }
      for (const index of [0, Math.floor(last/2), last]) {
        svg.append(svgNode('text',{x:x(index),y:bottom+18,class:'axis',
          'text-anchor':index === 0 ? 'start' : index === last ? 'end' : 'middle'},
          records[index].period.slice(0,4)));
      }
      const guide = svgNode('line',{y1:top,y2:bottom,stroke:'var(--muted)','stroke-dasharray':'2 4'});
      svg.append(guide);
      chart = {x,guide};
      svg.addEventListener('click',event => {
        const rect = svg.getBoundingClientRect();
        const position = (event.clientX-rect.left)*width/rect.width;
        select(Math.round((position-left)*last/(right-left)));
      });
      plot.replaceChildren(svg);
      select(Number(picker.value));
    }

    new ResizeObserver(render).observe(plot);
    picker.addEventListener('change',() => select(Number(picker.value)));
    return next => {
      const period = records[Number(picker.value)]?.period;
      records = next;
      picker.replaceChildren();
      for (let i = records.length - 1; i >= 0; i--) picker.add(new Option(label(records[i].period),i));
      const index = records.findIndex(row => row.period === period);
      picker.value = index < 0 ? records.length - 1 : index;
      render();
    };
  }

  const balance = timeline({
    id:'balance',label:quarterLabel,tickLabel:value => '$' + (value/1e6).toFixed(1) + 'T',
    series:[['total','total'],['mortgages','primary'],['consumer','secondary'],['other','other']],
    description:'Quarterly Canadian credit-market debt balances in trillions of Canadian dollars.',
    inspect:row => {
      $('inspect-period').textContent = quarterLabel(row.period);
      readout('readout',[
        ['Total credit-market debt',money(row.total)],['Mortgage debt',money(row.mortgages)],
        ['Consumer credit',money(row.consumer)],['Other non-mortgage loans',money(row.other)],
        ['Debt to disposable income',row.income_ratio.toFixed(2) + '%'],
      ]);
    },
  });
  balance(data.debt);

  const filings = timeline({
    id:'filings',label:monthLabel,tickLabel:value => integer.format(value),
    series:[['total','total'],['proposals','primary'],['bankruptcies','secondary']],
    description:'Consumer insolvency counts by filing type.',
    inspect:row => readout('filings-values',[
      ['Total filings',integer.format(row.total)],['Proposals',integer.format(row.proposals)],
      ['Bankruptcies',integer.format(row.bankruptcies)],
    ]),
  });
  function showFilings() {
    const rows = data.insolvency[$('filings-geography').value];
    if ($('filings-window').value === 'monthly') {
      filings(rows);
      return;
    }
    const keys = ['total','proposals','bankruptcies'];
    filings(rows.slice(11).map((row,index) => {
      const window = rows.slice(index,index+12);
      return {period:row.period,...Object.fromEntries(keys.map(key =>
        [key,window.reduce((sum,month) => sum+month[key],0)]))};
    }));
  }
  $('filings-geography').addEventListener('change',showFilings);
  $('filings-window').addEventListener('change',showFilings);
  showFilings();

  const labour = timeline({
    id:'labour',label:monthLabel,tickLabel:value => value + '%',
    series:[['Ontario','primary'],['Canada','secondary']],
    description:'Seasonally adjusted monthly unemployment rates.',
    inspect:row => readout('labour-values',[
      ['Ontario',row.Ontario.toFixed(1) + '%'],['Canada',row.Canada.toFixed(1) + '%'],
    ]),
  });
  labour(data.labour);
})();
