const DATA = JSON.parse(document.getElementById('app-data').textContent);
const CONDITION_VOCAB = DATA.condition_vocab;

const MODEL_META = {
  cbf: { label: 'Content-Based', color: 'cbf' },
  cf: { label: 'Collaborative', color: 'cf' },
  hybrid: { label: 'Hybrid', color: 'hyb' }
};

/* ============================= PERSISTENT STORE ============================= */
const STORE_KEY = 'engage_prototype_v1';
function loadStore(){
  try {
    const raw = localStorage.getItem(STORE_KEY);
    if (raw) return JSON.parse(raw);
  } catch(e) { /* localStorage unavailable (e.g. some file:// contexts) */ }
  return { newPatients: [], engagement: {} };
}
let store = loadStore();
function saveStore(){
  try { localStorage.setItem(STORE_KEY, JSON.stringify(store)); } catch(e) {}
}

/* ============================= GLOBAL STATE ============================= */
let state = {
  role: null,               // null | 'care' | 'patient'
  careSection: 'patients',  // 'patients' | 'insights'
  selectedPatientId: null,
  careTab: 'recommended',   // 'recommended' | 'compare'
  perfK: 10,
  intakeMode: null,         // null | 'care' | 'patient'
  ptSignedInId: null,
  search: ''
};

const root = () => document.getElementById('root');

/* ============================= DATA HELPERS ============================= */
function allPatients(){ return DATA.patients.concat(store.newPatients); }
function getPatient(id){ return allPatients().find(p => p.id === id); }
function isNewPatient(id){ return store.newPatients.some(p => p.id === id); }
function getEngagement(pid){
  if (!store.engagement[pid]) store.engagement[pid] = { done: [], skipped: [] };
  return store.engagement[pid];
}
function stripParen(s){ return (s || '').replace(/ \(.*\)$/, ''); }
function maritalLabel(m){
  return { M:'Married', S:'Single', D:'Divorced', W:'Widowed' }[m] || 'Unknown';
}

function computeColdStartRecs(patient){
  const selected = new Set(patient.conditionIdx || []);
  const patientNorm = Math.sqrt(selected.size);
  const results = [];
  for (const itemId in DATA.items){
    const item = DATA.items[itemId];
    if (item.reason_idx === null || item.reason_idx === undefined) continue;
    if (!selected.has(item.reason_idx)) continue;
    const itemNorm = Math.SQRT2;
    const cosine = patientNorm > 0 ? 1 / (patientNorm * itemNorm) : 0;
    results.push({ item_id: itemId, desc: item.desc, type: item.type, score: cosine,
                   matched_conditions: [CONDITION_VOCAB[item.reason_idx]] });
  }
  results.sort((a,b) => b.score - a.score);
  results.forEach((r,i) => r.rank = i + 1);
  return results.slice(0, 8);
}

function getRecs(patientId, modelKey){
  if (isNewPatient(patientId)){
    const p = getPatient(patientId);
    if (!p._coldStartCache) p._coldStartCache = computeColdStartRecs(p);
    return p._coldStartCache;
  }
  return (DATA.recommendations[patientId] && DATA.recommendations[patientId][modelKey]) || [];
}

function getActiveRecs(patientId, modelKey){
  const eng = getEngagement(patientId);
  const acted = new Set([...eng.done, ...eng.skipped]);
  return getRecs(patientId, modelKey).filter(r => !acted.has(r.item_id));
}

function matchedConditionsFor(patientId, itemId){
  if (isNewPatient(patientId)){
    const p = getPatient(patientId);
    const found = getRecs(patientId, 'hybrid').find(r => r.item_id === itemId);
    return (found && found.matched_conditions) || [];
  }
  const cbfList = (DATA.recommendations[patientId] && DATA.recommendations[patientId].cbf) || [];
  const found = cbfList.find(r => r.item_id === itemId);
  return (found && found.matched_conditions) || [];
}

/* ============================= ROLE GATE ============================= */
function renderGate(){
  root().innerHTML = `
    <div class="gate">
      <p class="gate-mark">Eng<em>age</em></p>
      <p class="gate-sub">AI-Assisted Recommendation System for Personalized Patient Engagement.
      Choose how you're accessing the platform today.</p>
      <div class="gate-options">
        <button class="gate-card" id="gate-care">
          <span class="gc-icon">&#9877;</span>
          <h3>Care Team</h3>
          <p>Review AI-recommended interventions across your patient panel, audit how the
          recommendation engines compare, and enroll new patients.</p>
        </button>
        <button class="gate-card" id="gate-patient">
          <span class="gc-icon">&#9825;</span>
          <h3>Patient</h3>
          <p>See your personalized care recommendations, track your progress, and get started
          if you're new here.</p>
        </button>
      </div>
      <p class="gate-foot">Built on the Synthea Synthetic Patient Dataset for academic evaluation.</p>
      <div class="test-banner dark gate">
        <span class="tb-tag">Test Platform</span>This is a demonstration prototype, <strong>not a live clinical system</strong>.
        It does not store, transmit, or act on real patient data, and recommendations support &mdash;
        and never replace &mdash; professional medical judgment.
      </div>
    </div>
  `;
  document.getElementById('gate-care').addEventListener('click', () => {
    state.role = 'care'; state.careSection = 'patients'; state.selectedPatientId = null;
    renderApp();
  });
  document.getElementById('gate-patient').addEventListener('click', () => {
    state.role = 'patient'; state.ptSignedInId = null;
    renderApp();
  });
}

/* ============================= CONDITION PICKER (shared) ============================= */
function attachConditionPicker(container, selectedSet, onChange){
  function draw(filter=''){
    const f = filter.trim().toLowerCase();
    const matches = CONDITION_VOCAB
      .map((name, idx) => ({ name, idx }))
      .filter(c => !f || stripParen(c.name).toLowerCase().includes(f))
      .slice(0, 120);
    container.querySelector('.cond-list').innerHTML = matches.map(c => `
      <label class="cond-item">
        <input type="checkbox" data-idx="${c.idx}" ${selectedSet.has(c.idx) ? 'checked' : ''}>
        ${stripParen(c.name)}
      </label>
    `).join('') || '<div style="padding:10px;color:var(--ink-400);font-size:12.5px;">No matches</div>';
    container.querySelectorAll('.cond-item input').forEach(cb => {
      cb.addEventListener('change', () => {
        const idx = parseInt(cb.dataset.idx, 10);
        if (cb.checked) selectedSet.add(idx); else selectedSet.delete(idx);
        onChange();
      });
    });
  }
  container.querySelector('.cond-search').addEventListener('input', (e) => draw(e.target.value));
  draw();
  return draw;
}

/* ============================= INTAKE FORM (shared) ============================= */
function renderIntakeForm(container, mode, onDone, onCancel){
  const selected = new Set();
  const friendly = mode === 'patient';
  container.innerHTML = `
    <div class="intake-wrap">
      <h2 style="font-family:var(--font-display); font-size:22px; margin:0 0 4px;">
        ${friendly ? 'Let\u2019s get you set up' : 'Enroll a new patient'}
      </h2>
      <p style="color:var(--ink-600); font-size:13px; margin-bottom:20px;">
        ${friendly
          ? 'Tell us a bit about yourself so we can start recommending care that fits you. This takes about a minute.'
          : 'Capture basic demographics and diagnosed conditions. The system will generate immediate content-based recommendations; collaborative insights activate once care history accumulates.'}
      </p>
      <div class="form-grid">
        <div class="form-field"><label>${friendly ? 'Your name' : 'Patient name'}</label><input type="text" id="in-name" placeholder="e.g. Jordan Miles"></div>
        <div class="form-field"><label>Age</label><input type="number" id="in-age" min="0" max="120" placeholder="e.g. 42"></div>
        <div class="form-field"><label>Gender</label>
          <select id="in-gender"><option value="F">Female</option><option value="M">Male</option></select>
        </div>
        <div class="form-field"><label>Marital status</label>
          <select id="in-marital"><option value="Unknown">Prefer not to say</option><option value="S">Single</option><option value="M">Married</option><option value="D">Divorced</option><option value="W">Widowed</option></select>
        </div>
      </div>
      <div class="form-field" style="margin-bottom:8px;">
        <label>${friendly ? 'Do you have any of these health conditions?' : 'Diagnosed conditions'}</label>
      </div>
      <input type="text" class="cond-search" placeholder="Search conditions&hellip;">
      <div class="cond-list"></div>
      <div class="cond-selected-chips" id="cond-chips"></div>
      <div style="margin-top:22px; display:flex; gap:10px;">
        <button class="btn-primary" id="in-submit">${friendly ? 'See my recommendations' : 'Enroll patient'}</button>
        <button class="btn-secondary" id="in-cancel">Cancel</button>
      </div>
    </div>
  `;
  function refreshChips(){
    document.getElementById('cond-chips').innerHTML = [...selected].map(idx =>
      `<span class="chip">${stripParen(CONDITION_VOCAB[idx])}</span>`).join('');
  }
  attachConditionPicker(container, selected, refreshChips);

  container.querySelector('#in-cancel').addEventListener('click', onCancel);
  container.querySelector('#in-submit').addEventListener('click', () => {
    const name = document.getElementById('in-name').value.trim() || 'Unnamed Patient';
    const age = parseFloat(document.getElementById('in-age').value) || 40;
    const gender = document.getElementById('in-gender').value;
    const marital = document.getElementById('in-marital').value;
    const conditionIdx = [...selected];
    const patient = {
      id: 'new-' + Date.now() + '-' + Math.floor(Math.random()*1000),
      name, age, gender, race: 'unspecified', ethnicity: 'unspecified', marital,
      conditions: conditionIdx.map(i => CONDITION_VOCAB[i]),
      conditionIdx,
      n_conditions: conditionIdx.length,
      current_care: [], n_current_care: 0,
      isNew: true
    };
    store.newPatients.push(patient);
    saveStore();
    onDone(patient);
  });
}

/* ============================= CARE TEAM APP ============================= */
function renderApp(){
  if (!state.role){ renderGate(); return; }
  if (state.role === 'care'){ renderCareShell(); return; }
  renderPatientShell();
}

function renderCareShell(){
  root().innerHTML = `
    <div class="app">
      <aside class="rail">
        <div class="rail-brand">
          <p class="mark">Eng<em>age</em></p>
          <p class="sub">AI-Assisted Recommendation Console<br>Care Team View</p>
        </div>
        <div class="rail-stats" id="rail-stats"></div>
        <button class="rail-add-btn" id="add-patient-btn">+ Enroll new patient</button>
        <div class="rail-search"><input type="text" id="patient-search" placeholder="Search patients or conditions&hellip;"></div>
        <div class="roster" id="roster"></div>
      </aside>
      <main class="main">
        <div class="statusbar" id="statusbar"></div>
        <div class="topnav">
          <button data-sec="patients" class="active">Patients</button>
          <button data-sec="insights">System Insights</button>
          <button class="role-switch" id="switch-role">Switch role &rarr;</button>
        </div>
        <div style="padding:14px 28px 0;">
          <div class="test-banner">
            <span class="tb-tag">Test Platform</span><strong>Not a live clinical system.</strong>
            Demonstration prototype only &mdash; built on synthetic data, for academic evaluation.
          </div>
        </div>
        <div class="content" id="content"></div>
      </main>
    </div>
  `;
  renderRailStats();
  renderStatusbar();
  renderRoster();
  document.getElementById('add-patient-btn').addEventListener('click', () => {
    state.intakeMode = 'care'; renderCareContent();
  });
  document.getElementById('patient-search').addEventListener('input', (e) => {
    state.search = e.target.value; renderRoster();
  });
  document.getElementById('switch-role').addEventListener('click', () => {
    state.role = null; renderApp();
  });
  document.querySelectorAll('.topnav button[data-sec]').forEach(btn => {
    btn.addEventListener('click', () => {
      state.careSection = btn.dataset.sec;
      state.intakeMode = null;
      document.querySelectorAll('.topnav button[data-sec]').forEach(b => b.classList.toggle('active', b === btn));
      renderCareContent();
    });
  });
  renderCareContent();
}

function renderRailStats(){
  document.getElementById('rail-stats').innerHTML = `
    <div><span class="num">${allPatients().length}</span><span class="lbl">Patients</span></div>
    <div><span class="num">${DATA.catalog_size}</span><span class="lbl">Interventions</span></div>
    <div><span class="num">${DATA.n_train_interactions.toLocaleString()}</span><span class="lbl">Care records</span></div>
    <div><span class="num">${DATA.best_alpha}</span><span class="lbl">Hybrid &alpha;</span></div>
  `;
}
function renderStatusbar(){
  document.getElementById('statusbar').innerHTML = `
    <span><b>${allPatients().length}</b> patients</span><span class="dot">&middot;</span>
    <span><b>${DATA.catalog_size}</b>-item intervention catalog</span><span class="dot">&middot;</span>
    <span>Synthea synthetic patient dataset</span>
  `;
}

function renderRoster(){
  const el = document.getElementById('roster');
  const f = (state.search || '').trim().toLowerCase();
  const list = allPatients().filter(p => {
    if (!f) return true;
    if (p.name.toLowerCase().includes(f)) return true;
    return (p.conditions || []).some(c => c.toLowerCase().includes(f));
  }).sort((a,b) => a.name.localeCompare(b.name));

  if (list.length === 0){ el.innerHTML = `<div class="roster-empty">No patients match &ldquo;${state.search}&rdquo;.</div>`; return; }

  el.innerHTML = list.map(p => `
    <button class="roster-item ${p.id === state.selectedPatientId ? 'active' : ''}" data-pid="${p.id}">
      <span class="ri-name">${p.name}${p.isNew ? ' &#9733;' : ''}</span>
      <span class="ri-meta">${Math.round(p.age)} yrs, ${p.gender} &middot; ${p.n_conditions} conditions</span>
    </button>
  `).join('');

  el.querySelectorAll('.roster-item').forEach(btn => {
    btn.addEventListener('click', () => {
      state.selectedPatientId = btn.dataset.pid;
      state.careTab = 'recommended';
      state.careSection = 'patients';
      state.intakeMode = null;
      document.querySelectorAll('.topnav button[data-sec]').forEach(b => b.classList.toggle('active', b.dataset.sec === 'patients'));
      renderRoster();
      renderCareContent();
    });
  });
}

function renderCareContent(){
  const el = document.getElementById('content');

  if (state.intakeMode === 'care'){
    renderIntakeForm(el, 'care', (patient) => {
      state.intakeMode = null;
      state.selectedPatientId = patient.id;
      state.careTab = 'recommended';
      renderRailStats(); renderRoster(); renderCareContent();
    }, () => { state.intakeMode = null; renderCareContent(); });
    return;
  }

  if (state.careSection === 'insights'){
    renderPerformanceView(el);
    return;
  }

  if (!state.selectedPatientId){
    el.innerHTML = `
      <div class="empty-state">
        <p class="mark">Select a patient</p>
        <p>Choose a patient from the roster to review their AI-recommended care, or enroll a
        new patient using the button in the sidebar.</p>
      </div>`;
    return;
  }

  const p = getPatient(state.selectedPatientId);
  const condChips = (p.conditions || []).slice(0, 6).map(c => `<span class="chip">${stripParen(c)}</span>`).join('');
  const moreChip = (p.conditions || []).length > 6 ? `<span class="chip more">+${p.conditions.length - 6} more</span>` : '';
  const coldStart = isNewPatient(p.id);

  el.innerHTML = `
    <div class="patient-header">
      <div class="ph-top">
        <h1 class="ph-name">${p.name}</h1>
        <span class="ph-tags">${Math.round(p.age)} yrs &middot; ${p.gender === 'F' ? 'Female' : 'Male'} &middot; ${maritalLabel(p.marital)}</span>
      </div>
      <div class="ph-chips">${condChips}${moreChip}</div>
    </div>

    <div class="tabs" id="care-tabs">
      <button class="tab" data-tab="recommended"><span class="tag" style="background:var(--hyb)"></span>Recommended Care</button>
      <button class="tab" data-tab="compare"><span class="tag" style="background:var(--ink-400)"></span>Compare Engines</button>
    </div>
    <div id="care-tab-body"></div>

    <div class="section-label">Current care &middot; ${p.n_current_care} on record</div>
    <div class="care-grid">
      ${(p.current_care || []).slice(0, 12).map(c => `
        <div class="care-item"><span class="ci-type">${c.type}</span>${stripParen(c.desc)}</div>`).join('')
        || '<div class="care-item">No prior interventions on record.</div>'}
    </div>

    <footer class="note">
      <div class="test-banner inline">
        <span class="tb-tag">Test Platform</span>This is a demonstration prototype, <strong>not a live clinical
        system</strong> &mdash; built on the Synthea Synthetic Patient Dataset. Recommendations support, and
        never replace, professional medical judgment.
      </div>
    </footer>
  `;

  document.querySelectorAll('#care-tabs .tab').forEach(btn => {
    btn.addEventListener('click', () => { state.careTab = btn.dataset.tab; updateCareTabs(coldStart); });
  });
  updateCareTabs(coldStart);
}

function updateCareTabs(coldStart){
  document.querySelectorAll('#care-tabs .tab').forEach(btn => btn.classList.toggle('active', btn.dataset.tab === state.careTab));
  const body = document.getElementById('care-tab-body');
  if (state.careTab === 'compare'){
    renderCompareEngines(body, coldStart);
  } else {
    renderRecommendedCare(body, coldStart);
  }
}

function renderRecommendedCare(container, coldStart){
  const p = getPatient(state.selectedPatientId);
  const recs = getRecs(p.id, 'hybrid');
  const notice = coldStart
    ? `<div class="cold-start-notice">This patient has no recorded care history yet, so recommendations are
       currently based on clinical profile matching only (content-based). Collaborative insights will
       activate automatically once encounters and interventions are recorded.</div>`
    : `<div class="model-blurb hybrid">AI-Recommended Care blends collaborative and content-based signal
       (Hybrid engine, &alpha; = ${DATA.best_alpha}) &mdash; the configuration that performed best in evaluation.</div>`;

  if (recs.length === 0){
    container.innerHTML = notice + `<div class="no-recs">No recommendations available yet for this profile.</div>`;
    return;
  }
  const maxScore = Math.max(...recs.map(r => r.score), 1e-9);
  container.innerHTML = notice + `
    <div class="rec-list">
      ${recs.map(r => {
        const matched = matchedConditionsFor(p.id, r.item_id);
        const rationale = matched.length
          ? `Matched via ${matched.map(c => stripParen(c)).join(', ')}`
          : 'Ranked highly by both engines';
        const widthPct = Math.max(4, Math.round((r.score / maxScore) * 100));
        return `
          <div class="rec-card">
            <div class="rec-rank">${String(r.rank).padStart(2,'0')}</div>
            <div class="rec-main">
              <div class="rec-desc">${stripParen(r.desc)}</div>
              <div class="rec-meta"><span class="src-badge ${r.type}">${r.type}</span><span class="rationale">${rationale}</span></div>
            </div>
            <div class="rec-score">
              <span class="score-val">${r.score.toFixed(3)}</span>
              <div class="score-bar-track"><div class="score-bar-fill hybrid" style="width:${widthPct}%"></div></div>
            </div>
          </div>`;
      }).join('')}
    </div>
  `;
}

function renderCompareEngines(container, coldStart){
  const p = getPatient(state.selectedPatientId);
  if (coldStart){
    container.innerHTML = `<div class="cold-start-notice">Collaborative and Hybrid comparisons aren't
      meaningful yet for a patient with no care history &mdash; both would simply mirror the
      content-based list shown under Recommended Care. Check back after this patient's first few encounters.</div>`;
    return;
  }
  const cols = ['cbf','cf','hybrid'].map(key => {
    const recs = getRecs(p.id, key).slice(0, 5);
    const meta = MODEL_META[key];
    return `
      <div class="compare-col">
        <h4><span class="tag" style="background:var(--${meta.color})"></span>${meta.label}</h4>
        ${recs.map(r => `<div class="mini-card">${stripParen(r.desc)}<div class="mc-score">${r.score.toFixed(3)}</div></div>`).join('') || '<div class="mini-card">No data</div>'}
      </div>`;
  }).join('');
  container.innerHTML = `
    <div class="model-blurb">Side-by-side comparison for audit purposes. The Hybrid column is what this
    patient sees under Recommended Care; Content-Based and Collaborative are shown here for transparency.</div>
    <div class="compare-cols">${cols}</div>
  `;
}

/* ============================= SYSTEM INSIGHTS (admin) ============================= */
function svgBarChart(rows, metrics, colors){
  const W = 460, H = 220, padL = 34, padB = 22, padT = 10, padR = 6;
  const groupW = (W - padL - padR) / metrics.length;
  const barW = groupW / (rows.length + 1.2);
  const maxVal = 1.0;
  let bars = '', labels = '';
  metrics.forEach((m, gi) => {
    const gx = padL + gi * groupW;
    rows.forEach((row, ri) => {
      const val = row[m];
      const bh = (H - padB - padT) * (val / maxVal);
      const bx = gx + ri * barW + barW * 0.15;
      const by = H - padB - bh;
      bars += `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${(barW*0.7).toFixed(1)}" height="${bh.toFixed(1)}" fill="${colors[ri]}" rx="1.5"/>`;
    });
    labels += `<text x="${(gx + groupW/2).toFixed(1)}" y="${H-6}" font-size="9.5" fill="#8996A0" text-anchor="middle">${m.replace('@K','')}</text>`;
  });
  let grid = '';
  [0, 0.25, 0.5, 0.75, 1.0].forEach(g => {
    const y = H - padB - (H - padB - padT) * g;
    grid += `<line x1="${padL}" x2="${W-padR}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" stroke="#E9ECE7" stroke-width="1"/>`;
    grid += `<text x="${padL-6}" y="${(y+3).toFixed(1)}" font-size="9" fill="#8996A0" text-anchor="end">${g.toFixed(2)}</text>`;
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">${grid}${bars}${labels}</svg>`;
}
function svgLineChart(points){
  const W = 460, H = 220, padL = 34, padB = 22, padT = 14, padR = 10;
  const ys = points.map(p => p.ndcg);
  const minY = Math.min(...ys) - 0.03, maxY = Math.max(...ys) + 0.03;
  const xTo = a => padL + a * (W - padL - padR);
  const yTo = v => H - padB - ((v - minY) / (maxY - minY)) * (H - padB - padT);
  const path = points.map((p,i) => `${i===0?'M':'L'} ${xTo(p.alpha).toFixed(1)} ${yTo(p.ndcg).toFixed(1)}`).join(' ');
  const best = points.reduce((a,b) => a.ndcg > b.ndcg ? a : b);
  let grid = '';
  [0,0.2,0.4,0.6,0.8,1.0].forEach(a => {
    grid += `<line x1="${xTo(a).toFixed(1)}" x2="${xTo(a).toFixed(1)}" y1="${padT}" y2="${H-padB}" stroke="#E9ECE7"/>`;
    grid += `<text x="${xTo(a).toFixed(1)}" y="${H-6}" font-size="9" fill="#8996A0" text-anchor="middle">${a.toFixed(1)}</text>`;
  });
  const dots = points.map(p => `<circle cx="${xTo(p.alpha).toFixed(1)}" cy="${yTo(p.ndcg).toFixed(1)}" r="2.6" fill="#B5872C"/>`).join('');
  const bestLine = `<line x1="${xTo(best.alpha).toFixed(1)}" x2="${xTo(best.alpha).toFixed(1)}" y1="${padT}" y2="${H-padB}" stroke="#A85238" stroke-dasharray="3,3"/>`;
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">${grid}${bestLine}<path d="${path}" fill="none" stroke="#B5872C" stroke-width="2"/>${dots}</svg>`;
}
function renderPerformanceView(el){
  const K = state.perfK;
  const rows3 = DATA.metrics_table.filter(m => m.K === K);
  const hybridRow = DATA.metrics_table.find(m => m.K === K && m.Model.startsWith('Hybrid'));
  const rows = [rows3.find(m => m.Model === 'Content-Based Filtering'), rows3.find(m => m.Model === 'Collaborative Filtering'), hybridRow];
  const colors = ['#A85238', '#2E655F', '#B5872C'];
  const metricsKeys = ['Precision@K','Recall@K','NDCG@K','HitRatio@K'];

  el.innerHTML = `
    <div class="patient-header">
      <h1 class="ph-name">System Insights</h1>
      <p class="ph-tags">Evaluation results and catalog composition &mdash; for clinical governance and monitoring, not patient-facing.</p>
    </div>
    <div class="k-toggle" id="k-toggle">${[5,10,20].map(k => `<button data-k="${k}" class="${k===K?'active':''}">K = ${k}</button>`).join('')}</div>
    <div class="perf-grid">
      <div class="perf-card">
        <h3>Precision, Recall, NDCG &amp; Hit Ratio</h3>
        <div class="perf-sub">Comparison across all three engines at K = ${K}</div>
        ${svgBarChart(rows, metricsKeys, colors)}
        <div class="legend"><span><i style="background:#A85238"></i>Content-Based</span><span><i style="background:#2E655F"></i>Collaborative</span><span><i style="background:#B5872C"></i>Hybrid (deployed)</span></div>
      </div>
      <div class="perf-card">
        <h3>Hybrid Weighting (&alpha;) Tuning</h3>
        <div class="perf-sub">Mean NDCG@10 across 5-fold cross-validation</div>
        ${svgLineChart(DATA.alpha_curve)}
        <div class="legend"><span><i style="background:#A85238"></i>Best &alpha; = ${DATA.best_alpha} (currently deployed)</span></div>
      </div>
    </div>
    <div class="perf-card">
      <h3>Intervention Catalog Composition</h3>
      <div class="perf-sub">${DATA.catalog_size} unique interventions combined from three data sources</div>
      <div style="display:flex; gap:10px; margin-top:6px;">
        ${Object.entries(DATA.catalog_breakdown).map(([k,v]) => `
          <div style="flex:1; background:var(--bg-main); border:1px solid var(--line-soft); border-radius:3px; padding:10px 12px;">
            <div style="font-family:var(--font-mono); font-size:20px;">${v}</div>
            <div style="font-size:11px; color:var(--ink-400); text-transform:uppercase; letter-spacing:.05em;">${k}</div>
          </div>`).join('')}
      </div>
    </div>
    <footer class="note">Metrics computed via leave-out evaluation on the original 113-patient
    Synthea cohort: 20% of each patient's recorded interventions were withheld as ground truth and
    models were assessed on their ability to rank those held-out items highly among unseen candidates.
    Newly enrolled patients are not yet part of this evaluation set.</footer>
  `;
  document.querySelectorAll('#k-toggle button').forEach(btn => {
    btn.addEventListener('click', () => { state.perfK = parseInt(btn.dataset.k, 10); renderPerformanceView(el); });
  });
}

/* ============================= PATIENT-FACING APP ============================= */
function renderPatientShell(){
  if (!state.ptSignedInId){ renderPatientGate(); return; }
  renderPatientHome();
}

function renderPatientGate(){
  root().innerHTML = `
    <div class="gate">
      <p class="gate-mark">Eng<em>age</em></p>
      <p class="gate-sub">Find your name to see your personalized recommendations.</p>
      <div class="signin-search-wrap">
        <input type="text" class="cond-search" id="pt-search" placeholder="Search your name&hellip;" style="background:var(--bg-rail-raised); border-color:var(--bg-rail-line); color:var(--ink-on-dark);">
        <div class="signin-list" id="signin-list"></div>
        <div style="margin-top:22px;">
          <button class="btn-primary" id="pt-new">New here? Get started</button>
        </div>
        <div style="margin-top:14px;">
          <button class="role-switch" id="pt-switch">&larr; Switch role</button>
        </div>
      </div>
      <div class="test-banner dark gate">
        <span class="tb-tag">Test Platform</span>This is a demo sign-in with <strong>no real
        authentication</strong>, part of a non-live prototype for academic evaluation only.
      </div>
    </div>
  `;
  function drawList(filter=''){
    const f = filter.trim().toLowerCase();
    const list = allPatients().filter(p => !f || p.name.toLowerCase().includes(f)).sort((a,b) => a.name.localeCompare(b.name)).slice(0, 30);
    document.getElementById('signin-list').innerHTML = list.map(p => `
      <button class="signin-item" data-pid="${p.id}">${p.name}<div class="si-meta">${Math.round(p.age)} yrs, ${p.gender}</div></button>
    `).join('') || '<div style="padding:14px; color:var(--ink-on-dark-dim); font-size:12.5px;">No matches</div>';
    document.querySelectorAll('.signin-item').forEach(btn => {
      btn.addEventListener('click', () => { state.ptSignedInId = btn.dataset.pid; renderApp(); });
    });
  }
  document.getElementById('pt-search').addEventListener('input', (e) => drawList(e.target.value));
  drawList();
  document.getElementById('pt-new').addEventListener('click', () => {
    root().innerHTML = `<div class="pt-shell"><div class="pt-topbar"><span class="mark">Eng<em>age</em></span></div><div class="pt-body" id="intake-holder"></div></div>`;
    renderIntakeForm(document.getElementById('intake-holder'), 'patient', (patient) => {
      state.ptSignedInId = patient.id;
      renderApp();
    }, () => renderPatientGate());
  });
  document.getElementById('pt-switch').addEventListener('click', () => { state.role = null; renderApp(); });
}

function progressRing(pct){
  const r = 26, c = 2 * Math.PI * r;
  const offset = c * (1 - pct);
  return `<svg width="66" height="66" viewBox="0 0 66 66">
    <circle cx="33" cy="33" r="${r}" fill="none" stroke="#E9ECE7" stroke-width="7"/>
    <circle cx="33" cy="33" r="${r}" fill="none" stroke="#B5872C" stroke-width="7"
      stroke-dasharray="${c.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}"
      stroke-linecap="round" transform="rotate(-90 33 33)"/>
  </svg>`;
}

function renderPatientHome(){
  const p = getPatient(state.ptSignedInId);
  const coldStart = isNewPatient(p.id);
  const eng = getEngagement(p.id);
  const allRecs = getRecs(p.id, 'hybrid');
  const active = getActiveRecs(p.id, 'hybrid');
  const totalKnown = allRecs.length || 1;
  const pct = Math.min(1, eng.done.length / totalKnown);
  const firstName = p.name.split(' ')[0];

  root().innerHTML = `
    <div class="pt-shell">
      <div class="pt-topbar">
        <span class="mark">Eng<em>age</em></span>
        <button class="role-switch" id="pt-signout">Switch person &rarr;</button>
      </div>
      <div class="pt-body">
        <div class="test-banner inline">
          <span class="tb-tag">Test Platform</span><strong>Not a live clinical system.</strong>
          This is a demonstration prototype for academic evaluation, built on synthetic data.
          Always follow guidance from your actual care team.
        </div>
        <h1 class="pt-greeting">Hi, ${firstName}</h1>
        <p class="pt-sub">Here's what we recommend for your care right now.</p>

        ${coldStart ? `<div class="cold-start-notice">You're new here, so these first suggestions are based
          on the health conditions you told us about. They'll get more personalized as your care history grows.</div>` : ''}

        <div class="pt-progress-card">
          ${progressRing(pct)}
          <div class="pt-progress-text">
            <div class="big">${eng.done.length} of ${totalKnown}</div>
            <div class="lbl">recommended actions completed</div>
          </div>
        </div>

        <div class="pt-section-label">Recommended for you</div>
        <div id="pt-recs"></div>

        ${eng.done.length > 0 ? `
          <div class="pt-section-label">Completed</div>
          <div id="pt-completed">
            ${eng.done.map(id => {
              const item = DATA.items[id] || allRecs.find(r => r.item_id === id) || { desc: id, type: '' };
              return `<div class="pt-completed-item"><span class="ck">&#10003;</span>${stripParen(item.desc)}</div>`;
            }).join('')}
          </div>` : ''}
      </div>
    </div>
  `;
  renderPatientRecs(active, coldStart);
  document.getElementById('pt-signout').addEventListener('click', () => { state.ptSignedInId = null; renderApp(); });
}

function renderPatientRecs(recs, coldStart){
  const container = document.getElementById('pt-recs');
  if (recs.length === 0){
    container.innerHTML = `<div class="pt-empty">You're all caught up &mdash; no further recommendations right now.</div>`;
    return;
  }
  container.innerHTML = recs.map(r => {
    const matched = matchedConditionsFor(state.ptSignedInId, r.item_id);
    const why = matched.length
      ? `Matches your ${matched.map(c => stripParen(c)).join(', ')}`
      : `Common next step for patients like you`;
    return `
      <div class="pt-card" data-item="${r.item_id}">
        <div class="pt-card-top">
          <div>
            <h4>${stripParen(r.desc)}</h4>
            <span class="pt-badge src-badge ${r.type}">${r.type}</span>
          </div>
        </div>
        <span class="pt-why">Why this? ${why}</span>
        <div class="pt-actions">
          <button class="do-done" data-item="${r.item_id}">Mark as done</button>
          <button class="do-skip" data-item="${r.item_id}">Not for me</button>
        </div>
      </div>`;
  }).join('');

  container.querySelectorAll('.do-done').forEach(btn => {
    btn.addEventListener('click', () => {
      const eng = getEngagement(state.ptSignedInId);
      eng.done.push(btn.dataset.item);
      saveStore();
      renderPatientHome();
    });
  });
  container.querySelectorAll('.do-skip').forEach(btn => {
    btn.addEventListener('click', () => {
      const eng = getEngagement(state.ptSignedInId);
      eng.skipped.push(btn.dataset.item);
      saveStore();
      renderPatientHome();
    });
  });
}

/* ============================= INIT ============================= */
renderApp();
