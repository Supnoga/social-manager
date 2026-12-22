// ================= MESAČNÝ PLÁN (1.64) =================
// Každý kanál: každý deň 1 dlhé video + jeho 3 krátke. Zostavuje sa bez AI z nápadov v appke.
const MP_COVER = { done: ['ok', 'hotové, prešlo kontrolou'], model: ['ok', 'presný model'], verify: ['warn', 'overí sa pri skladaní'], gap: ['bad', 'chýba téma'] };
const mpDay = d => { const x = new Date(d + 'T12:00:00'); return ['ne', 'po', 'ut', 'st', 'št', 'pi', 'so'][x.getDay()] + ' ' + d.slice(8, 10) + '.' + d.slice(5, 7) + '.'; };
const mpStock = n => `<span class="chip ${n >= 7 ? 'ok' : n >= 3 ? 'warn' : 'bad'}" title="Koľko dní dopredu má kanál hotové videá">zásoba ${n} ${n === 1 ? 'deň' : n >= 2 && n <= 4 ? 'dni' : 'dní'}</span>`;
const mpModel = m => m ? (({ piston: 'piestový motor', wankel: 'rotačný motor', rotary: 'rotačný motor', gears: 'ozubené kolesá', turbo: 'turbo', camshaft: 'vačkový hriadeľ', car_brake: 'brzda', gearbox: 'prevodovka', differential: 'diferenciál', heatpump: 'tepelné čerpadlo', wind_turbine: 'veterná turbína', solar: 'solárny panel' })[m] || m) : '';

async function mpBuild(pid) {
  await api('/api/month-plan/build', { method: 'POST', body: pid ? { project_ids: [pid] } : {} }, 'Skladám mesačný plán z nápadov (bez AI)…');
  toast('Plán je hotový'); render();
}

function mpSummaryRow(p) {
  const s = p.summary || {}, n = s.long_slots || p.days.length || 30;
  const bar = k => `<div style="width:${(s[k] || 0) / n * 100}%;background:${k === 'model' ? 'var(--ok, #2fbf71)' : k === 'verify' ? '#d9a400' : '#ff4d4d'}"></div>`;
  const miss = Object.entries(s.missing || {}).map(([m, c]) => `${esc(mpModel(m))} ${c}`).join(', ');
  return `<tr onclick="go('p/${p.id}/plan')" style="cursor:pointer"><td><b style="color:#fff">${esc(p.name)}</b> ${mpStock(p.stock || 0)}<div class="small dim">${p.machine ? 'kanál o strojoch' : 'iné témy'}${p.spare ? ' · v zálohe ' + p.spare + ' tém' : ''}</div></td>
    <td style="width:38%"><div style="display:flex;height:10px;border-radius:5px;overflow:hidden;background:#222">${bar('model')}${bar('verify')}${bar('gap')}</div>
      <div class="small dim" style="margin-top:4px">${s.longs || 0} dlhých (${s.model || 0} s modelom, ${s.verify || 0} overí sa) · ${s.shorts || 0} krátkych${s.gap ? ` · <span style="color:#ff8080">${s.gap} chýba</span>` : ''}</div></td>
    <td class="small dim">${miss ? 'chýbajú modely: ' + miss : ''}</td><td style="text-align:right">${I('right', 's')}</td></tr>`;
}

// ================= SKUTOČNÝ KALENDÁR (21.12.2026) =================
// Starý mesačný plán sa skladal z nápadov a skončil 17.12. (všade ukazoval zásobu 0 a zmazané kanály ako čísla).
// Teraz len skutočnosť z publikovania: čo vyšlo za posledných 30 dní, čo je naplánované a na koľko dní dopredu.
const mrDate = d => mpDay(d.slice(0, 10));
const mrNum = (s, l) => `<b style="color:#fff">${s + l}</b>${s + l ? `<div class="small dim">${s} krátkych · ${l} dlhých</div>` : ''}`;
const mrNext = t => t ? `${t.slice(8, 10)}.${t.slice(5, 7)}. ${t.slice(11, 16)}` : '<span class="small" style="color:#ff8080">nič</span>';

function mrRow(x) {
  return `<tr onclick="go('p/${x.id}/plan')" style="cursor:pointer"><td><span class="dot" style="display:inline-block;width:9px;height:9px;border-radius:3px;background:${esc(x.color || 'var(--acc)')}"></span> <b style="color:#fff">${esc(x.name)}</b></td>
    <td>${mpStock(x.stock)}</td><td class="r">${mrNum(x.pub_s, x.pub_l)}</td><td class="r">${mrNum(x.plan_s, x.plan_l)}</td>
    <td class="small">${mrNext(x.next)}</td><td class="r">${x.waiting || '<span class="dim">0</span>'}</td>
    <td class="r">${x.held ? `<span style="color:#d9a400">${x.held}</span>` : '<span class="dim">0</span>'}</td><td style="text-align:right">${I('right', 's')}</td></tr>`;
}

async function pMonthPlan(m) {
  const d = await api('/api/month-real');
  const groups = {};
  for (const x of d.projects) (groups[x.grp || 'Ostatné'] = groups[x.grp || 'Ostatné'] || []).push(x);
  const all = d.projects, sum = k => all.reduce((a, x) => a + (x[k] || 0), 0);
  const ok7 = all.filter(x => x.stock >= 7).length;
  const head = `<thead><tr><th>Kanál</th><th>Zásoba</th><th class="r">Zverejnené za 30 dní</th><th class="r">Naplánované</th><th>Najbližšie</th><th class="r" title="Hotové videá, ktoré ešte nie sú naplánované">Hotové, čakajú</th><th class="r" title="Videá za 30 dní, ktoré neprešli kontrolou obrazu a nezverejnia sa">Zadržané</th><th></th></tr></thead>`;
  m.innerHTML = `<div class="top"><div><h1>${I('calendar')}Mesačný prehľad</h1>
    <p class="muted">Skutočný stav každého kanála: čo naozaj vyšlo za posledných 30 dní, čo je naplánované dopredu a na koľko dní má kanál obsah (bez prerušenia od dnes). Video zverejnené na viacerých sieťach sa ráta raz. Zmazané kanály sa neukazujú.</p></div></div>
    <div class="card"><div class="row" style="gap:10px;margin-bottom:10px">
      <span class="chip ${ok7 === all.length ? 'ok' : 'warn'}">${ok7} z ${all.length} kanálov má obsah aspoň na 7 dní</span>
      <span class="chip">zverejnené za 30 dní: ${sum('pub_s') + sum('pub_l')} videí (${sum('pub_s')} krátkych · ${sum('pub_l')} dlhých)</span>
      <span class="chip">naplánované: ${sum('plan_s') + sum('plan_l')}</span>
      <span class="chip">hotové, čakajú na naplánovanie: ${sum('waiting')}</span>
      ${sum('held') ? `<span class="chip warn">zadržané kontrolou za 30 dní: ${sum('held')}</span>` : ''}</div>
      ${Object.entries(groups).map(([g, xs]) => `<h2 style="margin:16px 0 6px">${esc(g)} <span class="small dim">${xs.length} kanálov</span></h2>
        <table class="dtab">${head}<tbody>${xs.sort((a, b) => a.stock - b.stock || a.name.localeCompare(b.name)).map(mrRow).join('')}</tbody></table>`).join('')}
    </div>`;
}

async function pProjectPlan(m, p) {
  const d = await api('/api/month-real?project_id=' + p.id);
  const x = d.projects[0];
  if (!x) { m.innerHTML = empty('calendar', 'Kanál sa nenašiel.'); return; }
  const KS = { public: ['ok', 'zverejnené'], planned: ['', 'naplánované'], review: ['warn', 'čaká na schválenie'], hold: ['warn', 'zadržané'], failed: ['bad', 'chyba'] };
  const item = v => `<div style="margin:2px 0"><span class="small dim">${v.t.slice(11, 16)}</span> ${FMT(v.f)} ${v.url ? `<a href="${esc(v.url)}" target="_blank" style="color:#fff">${esc(v.title)}</a>` : `<span style="color:#fff">${esc(v.title)}</span>`} ${v.pls.map(pl => plat(pl, false)).join('')} <span class="chip ${KS[v.k][0]}">${KS[v.k][1]}</span></div>`;
  const day = (dte, future) => { const vs = x.days[dte] || []; return `<tr${vs.some(v => v.f === 'long') ? ' style="background:rgba(255,107,0,.06)"' : ''}><td style="width:90px;white-space:nowrap" class="small muted">${mpDay(dte)}</td>
    <td>${vs.length ? vs.map(item).join('') : `<span class="small" style="color:${future ? '#ff8080' : 'var(--muted)'}">${future ? 'nič naplánované' : 'nič nevyšlo'}</span>`}</td></tr>`; };
  const dates = (from, n, step) => Array.from({ length: n }, (_, i) => { const t = new Date(from + 'T12:00:00'); t.setDate(t.getDate() + step * i); return t.toISOString().slice(0, 10); });
  const fut = dates(d.today, d.days, 1), past = dates(d.today, d.back, -1).slice(1);
  const lastFut = Math.max(0, ...fut.map((t, i) => x.days[t] ? i + 1 : 0));
  m.innerHTML = `<div class="top"><div>${pTitle('Mesačný prehľad')}
    <p class="muted">Skutočné príspevky tohto kanála: najbližších ${d.days} dní a čo vyšlo za posledných ${d.back} dní.</p></div>
    <span class="sp"></span><a class="btn ghost" href="#/plan">${I('layers')}Všetky kanály</a></div>
    <div class="card"><div class="row" style="gap:10px;margin-bottom:10px">${mpStock(x.stock)}
      <span class="chip">zverejnené za 30 dní: ${x.pub_s + x.pub_l} (${x.pub_s} krátkych · ${x.pub_l} dlhých)</span>
      <span class="chip">naplánované: ${x.plan_s + x.plan_l}</span><span class="chip">hotové, čakajú: ${x.waiting}</span>
      ${x.held ? `<span class="chip warn">zadržané kontrolou za 30 dní: ${x.held}</span>` : ''}</div>
      <h2 style="margin:6px 0">Dopredu</h2><table>${fut.slice(0, Math.max(lastFut + 1, Math.min(7, fut.length))).map(t => day(t, true)).join('')}</table>
      <h2 style="margin:16px 0 6px">Posledných ${d.back} dní</h2><table>${past.map(t => day(t, false)).join('')}</table></div>`;
}
