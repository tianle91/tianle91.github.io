(() => {
  const $ = id => document.getElementById(id);
  const {mix, maturities, timing, outlays} = JSON.parse($('debt-data').textContent);
  const month = date => new Date(date + 'T00:00:00Z').toLocaleDateString('en-US',
    {month:'short', year:'numeric', timeZone:'UTC'});
  const dateLabel = date => new Date(date + 'T00:00:00Z').toLocaleDateString('en-US',
    {month:'short', day:'numeric', year:'numeric', timeZone:'UTC'});
  const usd = millions => millions >= 1e6 ? '$' + (millions / 1e6).toFixed(2) + 'T'
    : '$' + (millions / 1e3).toFixed(1) + 'B';
  const share = (row, key) => 100 * row[key] / row.marketable;
  const percent = n => n.toFixed(1) + '%';
  const categories = {bills:'Bills', notes:'Fixed-rate notes', bonds:'Fixed-rate bonds',
    tips:'Inflation-protected securities', floating:'Floating-rate notes'};

  function node(tag, value) {
    const el = document.createElement(tag);
    if (value !== undefined) el.textContent = value;
    return el;
  }

  function svgNode(tag, attrs, label) {
    const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
    Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, value));
    if (label !== undefined) el.textContent = label;
    return el;
  }

  function readout(id, entries) {
    $(id).replaceChildren(...entries.map(([label, value]) => {
      const cell = node('div');
      const detail = node('dd');
      detail.append(node('strong', value));
      cell.append(node('dt', label), detail);
      return cell;
    }));
  }

  function timeline({plot, select, rows, label, year, series, format, inspect, description}) {
    const container = $(plot);
    const picker = $(select);
    // Latest observations first in the picker, oldest on the chart.
    for (let i = rows.length - 1; i >= 0; i--) picker.add(new Option(label(rows[i]), i));
    const values = series.map(({value}) => rows.map(value));
    const peak = Math.max(...values.flat());
    const magnitude = 10 ** Math.floor(Math.log10(peak / 4));
    const step = Math.ceil(peak / (4 * magnitude)) * magnitude;
    const maximum = Math.ceil(peak / step) * step;

    function render() {
      const width = Math.max(200, container.clientWidth);
      const left = 53, right = width - 13, top = 13, bottom = 165;
      const x = i => left + (right - left) * i / (rows.length - 1);
      const y = value => bottom - (bottom - top) * value / maximum;
      const svg = svgNode('svg', {viewBox:`0 0 ${width} 192`, role:'img', 'aria-label':description});
      for (let value = 0; value <= maximum; value += step) {
        svg.append(svgNode('line', {x1:left, x2:right, y1:y(value), y2:y(value), class:'gridline'}),
          svgNode('text', {x:left-7, y:y(value)+4, class:'axis', 'text-anchor':'end'}, format(value)));
      }
      series.forEach(({color}, index) => {
        const d = values[index].map((value, i) => (i ? 'L' : 'M') + x(i) + ',' + y(value)).join(' ');
        svg.append(svgNode('path', {d, stroke:color, class:'series-line'}));
      });
      const last = rows.length - 1;
      for (const index of [0, Math.floor(last / 2), last]) {
        svg.append(svgNode('text', {x:x(index), y:bottom+18, class:'axis',
          'text-anchor':index === 0 ? 'start' : index === last ? 'end' : 'middle'}, year(rows[index])));
      }
      const guide = svgNode('line', {y1:top, y2:bottom, stroke:'var(--muted)', 'stroke-dasharray':'2 4'});
      svg.append(guide);
      function selectRow(index) {
        const i = Math.max(0, Math.min(last, index));
        picker.value = i;
        guide.setAttribute('x1', x(i));
        guide.setAttribute('x2', x(i));
        inspect(rows[i]);
      }
      selectRow(Number(picker.value));
      picker.onchange = () => selectRow(Number(picker.value));
      svg.addEventListener('click', event => {
        const bounds = svg.getBoundingClientRect();
        const point = (event.clientX - bounds.left) * width / bounds.width;
        selectRow(Math.round((point - left) * last / (right - left)));
      });
      container.replaceChildren(svg);
    }

    let previousWidth = 0;
    new ResizeObserver(([entry]) => {
      const width = entry.contentRect.width;
      if (width === previousWidth) return;
      previousWidth = width;
      render();
    }).observe(container);
    render();
  }

  timeline({
    plot:'mix-plot', select:'mix-date', rows:mix, label:row => month(row.date), year:row => row.date.slice(0,4),
    series:[{value:row => share(row, 'bills'), color:'#116965'},
      {value:row => share(row, 'floating'), color:'#466aa0'}],
    format:value => value + '%',
    description:'Monthly bills and floating-rate note shares. Use the month menu to inspect values.',
    inspect(row) {
      $('inspect-period').textContent = month(row.date);
      readout('readout', [['Bills', usd(row.bills) + ' · ' + percent(share(row, 'bills'))],
        ['Floating-rate notes', usd(row.floating) + ' · ' + percent(share(row, 'floating'))],
        ['Combined share', percent(share(row, 'bills') + share(row, 'floating'))],
        ['Marketable debt held by public', usd(row.marketable)]]);
    },
  });
  timeline({
    plot:'outlay-plot', select:'outlay-date', rows:outlays, label:row => 'FY' + row.year, year:row => row.year,
    series:[{value:row => row.interest, color:'#116965'}, {value:row => row.defense, color:'#aa5633'}],
    format:usd,
    description:'Net interest and defense outlays by fiscal year. Use the year menu to inspect values.',
    inspect:row => readout('outlay-readout', [['Net interest', usd(row.interest)],
      ['National defense', usd(row.defense)]]),
  });

  $('maturity-as-of').textContent = 'Amounts outstanding as of ' + dateLabel(timing.as_of);
  readout('timing-readout', [
    ['Weighted average maturity', timing.weighted_maturity_months.toFixed(1) + ' months'],
    ['Estimated average time to rate reset', timing.weighted_reset_months.toFixed(1) + ' months'],
  ]);
  function showMaturities() {
    const row = maturities.find(entry => entry.months === Number($('horizon').value));
    const total = Object.keys(categories).reduce((sum, key) => sum + row[key], 0);
    const headline = node('strong', usd(total));
    $('maturity-total').replaceChildren(headline, ' due through ' + dateLabel(row.through));
    $('maturity-bars').replaceChildren(...Object.entries(categories).map(([key, label]) => {
      const item = node('div');
      const title = node('dt', label + ' ');
      title.append(node('span', usd(row[key])));
      const rail = node('dd');
      rail.setAttribute('aria-hidden', 'true');
      const bar = node('span');
      bar.style.width = (total ? 100 * row[key] / total : 0) + '%';
      rail.append(bar);
      item.append(title, rail);
      return item;
    }));
  }
  $('horizon').addEventListener('change', showMaturities);
  showMaturities();
})();
