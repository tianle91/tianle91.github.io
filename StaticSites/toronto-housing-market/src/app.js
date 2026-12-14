(() => {
  const $ = id => document.getElementById(id);
  const {reports} = JSON.parse($('market-data').textContent);
  const monthName = value => new Date(value + '-01T00:00:00Z').toLocaleDateString('en-CA',
    {month:'short', year:'numeric', timeZone:'UTC'});
  const names = {all:'GTA · All housing', 'gta-condos':'GTA · Condo apartments',
    'city-condos':'City of Toronto · Condo apartments', 'c07-condos':'Toronto C07 · Condo apartments'};
  const colors = {sales:'#116965', new:'#466aa0', active:'#aa5633'};
  const count = new Intl.NumberFormat('en-CA');
  const money = new Intl.NumberFormat('en-CA', {style:'currency', currency:'CAD', maximumFractionDigits:0});
  const svgNode = (tag, attrs, label) => {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    if (label !== undefined) node.textContent = label;
    return node;
  };

  let showCondos = false;
  let selected = reports.length - 1;
  let cursor, xAt;
  const segment = () => showCondos ? $('area').value : 'all';
  reports.forEach(({month}, i) => $('month').add(new Option(monthName(month), i)));

  function inspect(index) {
    selected = Math.max(0, Math.min(reports.length - 1, index));
    $('month').value = selected;
    const row = reports[selected].segments[segment()];
    const prior = reports[selected - 12]?.segments[segment()];
    $('inspect-period').textContent = monthName(reports[selected].month);
    $('source').href = reports[selected].source;
    const metrics = [
      ['Sales', count.format(row.sales), 'sales'], ['New listings', count.format(row.new), 'new'],
      ['Active inventory', count.format(row.active), 'active'],
      ['Sales / new listings', row.new ? (100 * row.sales / row.new).toFixed(1) + '%' : '—'],
      ['Listing days', row.ldom], ['Sale / list price', row.sale_to_list + '%'],
      ['Median sale price', money.format(row.median_price)],
    ];
    $('readout').replaceChildren(...metrics.map(([name, value, key]) => {
      const box = document.createElement('div');
      const label = document.createElement('dt');
      label.textContent = name;
      const detail = document.createElement('dd');
      const amount = document.createElement('strong');
      amount.textContent = value;
      detail.append(amount);
      if (key && prior?.[key]) {
        const yoy = document.createElement('small');
        const delta = 100 * (row[key] / prior[key] - 1);
        yoy.textContent = (delta > 0 ? '+' : '') + delta.toFixed(1) + '% YoY';
        detail.append(yoy);
      }
      box.append(label, detail);
      return box;
    }));
    for (const attr of ['x1','x2']) cursor.setAttribute(attr, xAt(selected));
  }

  function fit(rows, key) {
    const values = rows.slice(-6).map(row => row[key]);
    const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
    const center = (values.length - 1) / 2;
    const slope = values.reduce((sum, v, i) => sum + (i - center) * (v - mean), 0) /
      values.reduce((sum, _, i) => sum + (i - center) ** 2, 0);
    return {slope, start:mean - center * slope, end:mean + center * slope};
  }

  function render() {
    const id = segment();
    const rows = reports.map(report => report.segments[id]);
    const trends = Object.fromEntries(Object.keys(colors).map(key => [key, fit(rows, key)]));
    const describe = n => (n > 0 ? '+' : '') + n.toFixed(1);
    $('chart-title').textContent = names[id];
    $('trend-summary').textContent = 'Six-month slopes per calendar month · Sales ' +
      describe(trends.sales.slope) + ' · New listings ' + describe(trends.new.slope) +
      ' · Active inventory ' + describe(trends.active.slope);

    const width = Math.max(230, $('chart').clientWidth);
    const left = width < 450 ? 50 : 68;
    const right = width - 16;
    const top = 24;
    const gap = 32;
    const height = 132;
    const bottom = top + 2 * height + gap;
    const last = rows.length - 1;
    xAt = i => left + i / last * (right - left);
    const svg = svgNode('svg', {viewBox:`0 0 ${width} ${bottom + 28}`, tabindex:0, role:'img',
      'aria-label':names[id] + '. Monthly sales, new listings and inventory. Use arrow keys to inspect months.'});
    [['Sales and new listings', ['sales','new']], ['Month-end active inventory', ['active']]]
      .forEach(([title, keys], panel) => {
        const y = top + panel * (height + gap);
        const peak = Math.max(1, ...rows.flatMap(row => keys.map(k => row[k])),
          ...keys.flatMap(k => [trends[k].start, trends[k].end]));
        const magnitude = 10 ** Math.floor(Math.log10(peak / 4));
        const step = Math.ceil(peak / (4 * magnitude)) * magnitude;
        const maximum = Math.ceil(peak / step) * step;
        const minimum = Math.min(0, ...keys.flatMap(k => [trends[k].start, trends[k].end]));
        const yAt = v => y + height * (maximum - v) / (maximum - minimum);
        svg.append(svgNode('text', {x:left, y:y-8, class:'axis-title'}, title));
        for (let value = 0; value <= maximum; value += step) {
          const tick = yAt(value);
          svg.append(svgNode('line', {x1:left, x2:right, y1:tick, y2:tick, class:'gridline'}),
            svgNode('text', {x:left-7, y:tick+4, class:'axis', 'text-anchor':'end'}, count.format(value)));
        }
        for (const key of keys) {
          const path = rows.map((row, i) => (i ? 'L' : 'M') + xAt(i) + ',' + yAt(row[key])).join(' ');
          const {start, end} = trends[key];
          svg.append(svgNode('path', {d:path, stroke:colors[key], class:'series-line'}),
            svgNode('line', {x1:xAt(last-5), x2:xAt(last), y1:yAt(start), y2:yAt(end),
              stroke:colors[key], 'stroke-width':2, 'stroke-dasharray':'5 4'}));
        }
      });
    for (const i of [0, 6, 12, 18, last]) {
      const label = monthName(reports[i].month).replace(' 20', ' ’');
      svg.append(svgNode('text', {x:xAt(i), y:bottom+18, class:'axis',
        'text-anchor':i === 0 ? 'start' : i === last ? 'end' : 'middle'}, label));
    }
    cursor = svgNode('line', {x1:0, x2:0, y1:top, y2:bottom, stroke:'var(--muted)', 'stroke-dasharray':'2 4'});
    svg.append(cursor);
    const pointer = event => {
      const bounds = svg.getBoundingClientRect();
      const x = (event.clientX - bounds.left) * width / bounds.width;
      inspect(Math.round((x - left) / (right - left) * last));
    };
    svg.addEventListener('pointermove', event => { if (event.pointerType === 'mouse') pointer(event); });
    svg.addEventListener('click', pointer);
    svg.addEventListener('keydown', event => {
      const targets = {ArrowLeft:selected-1, ArrowRight:selected+1, Home:0, End:last};
      if (!Object.hasOwn(targets, event.key)) return;
      event.preventDefault();
      inspect(targets[event.key]);
    });
    const restoreFocus = $('chart').contains(document.activeElement);
    $('chart').replaceChildren(svg);
    if (restoreFocus) svg.focus({preventScroll:true});
    inspect(selected);
  }

  function choose(condos) {
    showCondos = condos;
    $('all').setAttribute('aria-pressed', !condos);
    $('condos').setAttribute('aria-pressed', condos);
    $('area-control').hidden = !condos;
    render();
  }

  $('all').addEventListener('click', () => choose(false));
  $('condos').addEventListener('click', () => choose(true));
  $('area').addEventListener('change', render);
  $('month').addEventListener('change', event => inspect(Number(event.target.value)));
  let previousWidth = 0;
  new ResizeObserver(([entry]) => {
    const width = entry.contentRect.width;
    if (width === previousWidth) return;
    previousWidth = width;
    render();
  }).observe($('chart'));
  render();
})();
