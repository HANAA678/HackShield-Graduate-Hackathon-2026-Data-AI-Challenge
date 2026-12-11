// Vocabulaire métier et « Prochaine action » pour le gestionnaire.
// Ne change que l'affichage : les valeurs envoyées au serveur et les codes de l'API restent les mêmes.
(() => {
  const WORDS = [
    [/\bEvidenceStore\b/g, 'registre des preuves'],
    [/de l[’']arbitre aveugle/g, 'de la décision fondée sur les preuves vérifiées'],
    [/[Aa]rbitre aveugle/g, m => m[0] === 'A' ? 'Décision fondée sur les preuves vérifiées' : 'décision fondée sur les preuves vérifiées'],
    [/de l[’']arbitre/g, 'du moteur de décision'], [/à l[’']arbitre/g, 'au moteur de décision'],
    [/L[’']arbitre/g, 'Le moteur de décision'], [/l[’']arbitre/g, 'le moteur de décision'],
    [/Contrôles du moteur de décision/g, 'Vérifications de la décision'],
    [/\bArbitre\b/g, 'Moteur de décision'], [/\barbitre\b/g, 'moteur de décision'],
    [/\bhuman_review\b/g, 'examen par un gestionnaire'], [/\bfraud_review\b/g, 'vérification approfondie'],
    [/\bnot_covered\b/g, 'non couvert'], [/\bundetermined\b/g, 'décision à confirmer'], [/\bcovered\b/g, 'pris en charge'],
    [/\binvalid_input\b/g, 'informations incomplètes ou invalides'], [/\blow_quality\b/g, 'qualité insuffisante'],
    [/\bextraction_failed\b/g, 'lecture du document impossible'], [/\bcitation_invalid\b/g, 'justification non valide'],
    [/\bneeds_human_review\b/g, 'examen par un gestionnaire'], [/agents spécialisés/g, 'analyses automatiques'],
    [/Revue fraude/g, 'Vérification approfondie'], [/revue fraude/g, 'vérification approfondie'],
    [/Indéterminé/g, 'Décision à confirmer'],
    [/Risque de fraude : ([\d,]+), seuil ([\d,]+)/g, 'Indice de risque : $1 (seuil de vérification $2)'],
    [/^Risque de fraude$/, 'Analyse des risques'], [/^Risque de fraude : $/, 'Indice de risque : '], [/^, seuil (\d)/, ', seuil de vérification $1'], [/Seuil de revue : /, 'Seuil de vérification : '],
    [/(\d+)\/(\d+) identifiants existants dans le registre\./, '$1 justifications sur $2 retrouvées dans le registre des preuves.'],
    [/Résultat calculé par le backend\./, 'Résultat calculé par le moteur de décision.'],
    [/^Confiance : $/, 'Niveau de confiance de l’analyse : '],
    [/Ce que chaque spécialiste a trouvé/, 'Résultats des analyses automatiques'],
    [/Détail de tous les agents/, 'Détail technique des analyses'],
    [/Comment les clauses ont été retrouvées/, 'Recherche des clauses contractuelles (détail technique)'],
    [/^Décision JSON$/, 'Export technique : décision'], [/^registre des preuves JSON$/, 'Export technique : preuves'],
    [/Outils : dossiers similaires, test perturbé/, 'Consulter des dossiers similaires et tester une variante'],
  ];
  // Espace métier seulement : l'évaluation et les outils techniques gardent leurs vrais noms.
  const ROOTS = ['v-agence', 'v-dossier', 'v-revue', 'v-suivi', 'v-client'];
  const SKIP = 'script,style,code,pre,textarea,input,select,#lab,#errorlab,#checker,.trlab,[data-raw]';
  function fix(root) {
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      if (!/[Aa]rbitre|EvidenceStore|_review|covered|undetermined|_input|_quality|_failed|_invalid|spécialisés|[Rr]evue fraude|Indéterminé|Risque de fraude|, seuil |Seuil de revue|identifiants existants|backend|Confiance|spécialiste|agents|clauses ont|JSON|Outils :/.test(n.nodeValue)) continue;
      if (n.parentElement && n.parentElement.closest(SKIP)) continue;
      let v = n.nodeValue;
      for (const [a, b] of WORDS) v = v.replace(a, b);
      if (v !== n.nodeValue) n.nodeValue = v;
    }
  }
  let queued = false;
  const run = () => { queued = false; ROOTS.forEach(id => { const r = document.getElementById(id); if (r) fix(r); }); nextAction(); if (window.VCX) window.VCX(); };
  const later = () => { if (!queued) { queued = true; requestAnimationFrame(run); } };
  new MutationObserver(later).observe(document.body, { childList: true, subtree: true, characterData: true });

  // ----- Prochaine action et chiffres clés, à partir des données du dossier affiché -----
  const eurs = n => (Math.round(n * 100) / 100).toLocaleString('fr-FR') + ' €';
  const clean = s => String(s).replace(/\s*\((?:ev-|C-)[^)]*\)/g, '').replace(/^[a-z_]+ : /, '');
  function nextAction() {
    const head = document.getElementById('sub');
    if (!head || typeof K === 'undefined' || typeof cur === 'undefined' || !K[cur]) return;
    const k = K[cur], x = k.x, key = k.id + '|' + k.route + '|' + (typeof REV !== 'undefined' && REV[cur] ? REV[cur].lab : '');
    let box = document.getElementById('nextact');
    if (box && box.dataset.key === key) return;
    if (!x) { if (box) box.remove(); return; }           // dossier de démonstration sans données serveur
    const dec = typeof DEC !== 'undefined' ? DEC[cur] : null;
    const issues = (typeof coherence !== 'undefined' && coherence[cur] && coherence[cur].issues || []).map(clean).filter(Boolean);
    const rev = typeof REV !== 'undefined' ? REV[cur] : null;
    let act;
    if (rev && rev.final) act = ['Dossier clôturé', 'Consulter la décision finale : ' + rev.lab + '.'];
    else if (k.route === 'fr') act = ['Vérification approfondie', 'Examiner les alertes ci-dessous, puis décider s’il faut transmettre le dossier à la cellule fraude. Un indice de risque n’est pas une preuve de fraude.'];
    else if (k.missing) act = ['Dossier incomplet', 'Demander au client le devis de réparation.'];
    else if (k.route === 'hum' && issues.length) act = ['Incohérences à examiner', 'Vérifier les points signalés ci-dessous, puis valider, refuser ou demander une pièce.'];
    else if (k.route === 'hum') act = ['Examen par un gestionnaire', 'Vérifier manuellement les pièces concernées avant de décider.'];
    else if (dec === 'not_covered') act = ['Non couvert', 'Consulter le motif de non-couverture et la lettre proposée.'];
    else act = ['Traitement automatique', 'Consulter la proposition de règlement et la lettre.'];
    const est = x.est ? x.estAmt : null;
    const prop = dec === 'covered' && k.amt ? k.amt[0] - k.amt[1] : null;
    const card = (t, v, n) => '<div class="nacard"><small>' + t + '</small><b>' + v + '</b>' + (n ? '<span>' + n + '</span>' : '') + '</div>';
    const gap = est !== null && dec !== 'not_covered' && Math.abs(x.amount - est) >= 1 ? x.amount - est : null;
    const html = '<div class="nahead"><span class="eyebrow">PROCHAINE ACTION</span><h3>' + act[0] + '</h3><p>' + act[1] + '</p></div>' +
      '<div class="nagrid">' + card('Montant déclaré', eurs(x.amount)) + card('Montant du devis', est === null ? 'Non reçu' : eurs(est)) +
      card('Franchise', x.pol && x.pol.ded != null ? eurs(x.pol.ded) : '—') +
      card('Indemnisation proposée', prop === null ? '—' : eurs(prop), prop === null ? 'aucune proposition automatique' : 'proposition, non payée') +
      (rev && /Pris en charge/.test(rev.lab) ? card('Indemnisation validée', rev.lab.split('·')[1] || '—', 'par un gestionnaire') : '') + '</div>' +
      (gap !== null && Math.abs(gap) > 0.5 ? '<p class="nagap"><b>Écart constaté :</b> ' + eurs(Math.abs(gap)) + (gap > 0 ? ' de plus que le devis' : ' de moins que le devis') + '. Vérifier les justificatifs du montant déclaré.</p>' : '') +
      (issues.length ? '<ul class="naissues">' + issues.slice(0, 4).map(s => '<li>' + s.replace(/[<>&]/g, '') + '</li>').join('') + '</ul>' : '') +
      '<div class="naacts"><button type="button" class="secondary" data-goto="5">Voir la décision proposée et la lettre</button><button type="button" class="secondary" data-goto="prv">Consulter les preuves</button></div>';
    if (!box) { box = document.createElement('section'); box.id = 'nextact'; box.className = 'nextact'; box.setAttribute('aria-live', 'polite'); head.insertAdjacentElement('afterend', box); }
    box.dataset.key = key; box.innerHTML = html;
  }
  later();
})();

// ----- Page Dossier : onglets métier, filtre des dossiers, citations lisibles -----
// ----- Page Évaluation : vue d'ensemble lisible par un responsable -----
(() => {
  const $1 = s => document.querySelector(s);
  const TABS = [['syn', 'Vue d’ensemble'], ['det', 'Pièces, contrat et décision'], ['prv', 'Preuves et traçabilité'], ['out', 'Dossiers similaires'], ['tst', 'Tester la décision']];
  const PARTS = { syn: ['#board', '#v-dossier > .dethead', '#pipe', '#v-dossier > .panel'], det: ['#v-dossier > .dethead', '#pipe', '#v-dossier > .panel'], prv: ['#trsec'], out: ['#tools'], tst: ['#lab'] };
  let dtab = 'syn', cfil = 'all';
  const FIL = [['all', 'Tous les dossiers'], ['todo', 'À traiter'], ['inc', 'Incomplets'], ['fr', 'Alertes de risque'], ['auto', 'Traités automatiquement']];
  const isInc = k => !!k.missing || /manquant|incomplet/i.test(k.lab || '');
  const match = (k, i) => cfil === 'all' ? true : cfil === 'todo' ? (k.route === 'hum' || k.route === 'fr') && !(typeof REV !== 'undefined' && REV[i] && REV[i].final)
    : cfil === 'inc' ? isInc(k) : cfil === 'fr' ? k.route === 'fr' : k.route === 'auto';

  function dossier() {
    const sub = $1('#sub'); if (!sub || typeof K === 'undefined') return;
    // barre d'onglets, toujours sous « Prochaine action »
    let bar = $1('#dtabs');
    if (!bar) { bar = document.createElement('div'); bar.id = 'dtabs'; bar.className = 'tabs dtabs'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Sections du dossier'); }
    const anchor = $1('#nextact') || sub;
    if (anchor.nextElementSibling !== bar) anchor.insertAdjacentElement('afterend', bar);
    const want = TABS.map(([k, t]) => '<button type="button" data-dtab="' + k + '" aria-pressed="' + (k === dtab) + '">' + t + '</button>').join('');
    if (bar.innerHTML !== want) bar.innerHTML = want;
    const vis = new Set(PARTS[dtab]); [...new Set(Object.values(PARTS).flat())].forEach(sel => { const e = $1(sel), hide = !vis.has(sel); if (e && e.classList.contains('dhide') !== hide) e.classList.toggle('dhide', hide); });
    const tools = $1('#tools'); if (tools && dtab === 'out' && !tools.open) tools.open = true;
    // filtre des dossiers
    const cases = $1('#cases');
    if (cases) {
      let f = $1('#cfilter');
      if (!f) { f = document.createElement('div'); f.id = 'cfilter'; f.className = 'tabs cfilter'; f.setAttribute('role', 'group'); f.setAttribute('aria-label', 'Filtrer les dossiers'); cases.insertAdjacentElement('beforebegin', f); }
      const n = key => K.filter((k, i) => { const o = cfil; cfil = key; const r = match(k, i); cfil = o; return r; }).length;
      const fw = FIL.map(([k, t]) => '<button type="button" data-cfil="' + k + '" aria-pressed="' + (k === cfil) + '">' + t + ' (' + n(k) + ')</button>').join('');
      if (f.innerHTML !== fw) f.innerHTML = fw;
      cases.querySelectorAll('button[data-c]').forEach(b => { const i = +b.dataset.c, hide = !(K[i] && (match(K[i], i) || i === cur)); if (b.classList.contains('dhide') !== hide) b.classList.toggle('dhide', hide); });
    }
    // citations : un libellé lisible à la place de l'identifiant technique
    const k = K[cur], ev = (k && k.ev) || [], dec = document.createElement('div');
    document.querySelectorAll('#cit [data-cit]').forEach(b => {
      if (b.dataset.lbl === b.dataset.cit) return;
      const id = b.dataset.cit, e = ev.find(x => x[0] === id);
      let t = /^ev-clause-/.test(id) ? 'Clause ' + id.slice(10).toUpperCase() : /^C-\d/.test(id) ? 'Clause ' + id : e ? (dec.innerHTML = e[2], dec.textContent) : id;
      t = t.replace(/\s*\((?:ev-|C-)[^)]*\)/g, ''); if (t.length > 46) t = t.slice(0, 44).trimEnd() + '…';
      b.dataset.lbl = id; b.title = 'Référence de la preuve : ' + id; b.textContent = t;
    });
  }
  function go(t) { dtab = t; dossier(); if (t === 'syn' && typeof place === 'function') setTimeout(place, 60); }
  document.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.dtab) { go(b.dataset.dtab); return; }
    if (b.dataset.cfil) { cfil = b.dataset.cfil; dossier(); return; }
    if (b.dataset.goto) { if (b.dataset.goto === 'prv') go('prv'); else { go('det'); if (typeof setStep === 'function') setStep(+b.dataset.goto); } const t = $1(b.dataset.goto === 'prv' ? '#trsec' : '#v-dossier > .panel'); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
    if (b.closest('#pipe') || b.closest('#cit') || b.dataset.cit) { if (b.closest('#cpan') || b.closest('#cit') || b.dataset.cit) go('det'); return; }
    if (b.hasAttribute('data-show') || b.hasAttribute('data-demo') || b.id === 'demoprev' || b.id === 'demonext') go('syn');
  }, true);

  // ----- Évaluation : vue d'ensemble -----
  let M = null;
  const pc = x => x == null ? '—' : x.toLocaleString('fr-FR', { maximumFractionDigits: 1 }) + ' %';
  function note() {
    const f = document.getElementById('resultFile'), st = document.getElementById('measurementStatus');
    if (M && f && !f.files.length && st && st.textContent === 'Résultats importés') { st.textContent = 'Mesures du backend'; document.getElementById('measurementNote').textContent = 'Résultats mesurés par le backend sur des dossiers synthétiques. Les dossiers de démonstration ne sont pas modifiés.'; }
  }
  function overview() {
    note(); setTimeout(note, 1500);
    const host = document.getElementById('ep-vue'); if (!host) return;
    const card = (t, v, n) => '<div class="card"><p>' + t + '</p><div class="big" style="margin:12px 0 5px">' + v + '</div>' + (n ? '<small>' + n + '</small>' : '') + '</div>';
    const D = typeof K !== 'undefined' ? K : [], cnt = f => D.filter(f).length;
    const port = '<div class="card"><h3>Dossiers de démonstration de cette session</h3><p>Les ' + D.length + ' dossiers affichés dans l’application, y compris ceux déposés pendant la démonstration.</p><div class="kpi metrics ovk">'
      + card('Traitement automatique', cnt(k => k.route === 'auto')) + card('Examen par un gestionnaire', cnt(k => k.route === 'hum')) + card('Vérification approfondie', cnt(k => k.route === 'fr')) + card('Dossiers incomplets', cnt(isInc)) + '</div></div>';
    let test = '<div class="notice">Chargement des mesures du jeu de test…</div>';
    if (M && M.synthetic) {
      const s = M.synthetic, m = M.metrics || {}, full = M.ablation && M.ablation.resultats && M.ablation.resultats['Système complet'];
      const fm = M.fraud_metrics && M.fraud_metrics.confusion_matrix, alerts = fm ? fm[0][1] + fm[1][1] : null;
      test = '<div class="card"><h3>Jeu de test synthétique : ' + s.cases + ' dossiers</h3><p>Dossiers fictifs écrits après le gel des règles, jamais utilisés pour le réglage. Ce ne sont pas de vrais sinistres.</p><div class="kpi metrics ovk">'
        + card('Décisions justes', pc(s.decision_correct / s.cases * 100), s.decision_correct + ' sur ' + s.cases + (s.decision_ci95 ? ' · IC 95 % : ' + s.decision_ci95.map(x => x.toLocaleString('fr-FR')).join(' à ') + ' %' : ''))
        + card('Taux de traitement automatique', full ? pc(full.automatiques / s.cases * 100) : '—', full ? full.automatiques + ' dossiers sur ' + s.cases : '')
        + card('Taux d’examen par un gestionnaire', pc(m.human_review_rate_pct), 'dossiers confiés à un humain')
        + card('Taux d’alertes de risque', alerts == null ? '—' : pc(alerts / s.cases * 100), alerts == null ? '' : alerts + ' dossiers signalés, jamais une accusation')
        + card('Erreurs graves', s.serious_errors, 'décision automatique alors qu’un humain était nécessaire')
        + card('Décisions justifiées', pc(m.valid_citations_pct), 'chaque décision cite des preuves existantes')
        + card('Temps de traitement moyen', m.mean_latency_ms == null ? '—' : m.mean_latency_ms.toLocaleString('fr-FR') + ' ms', 'par dossier, mesuré sur le jeu de test')
        + card('Orientation juste', pc(s.routing_accuracy_pct), s.routing_correct + ' sur ' + s.cases) + '</div></div>';
    }
    host.innerHTML = '<div class="notice">Synthèse pour un responsable sinistres. Le détail scientifique (matrices, ablation, modèles, tests adverses) est dans les onglets suivants. Aucune valeur n’est recalculée ici : tout vient des mesures du backend.</div>' + test + port;
  }
  function evalSetup() {
    if (typeof PANES === 'undefined' || typeof evalTab !== 'function' || document.getElementById('ep-vue')) return;
    const first = document.querySelector('#v-evaluation .epane'); if (!first) return;
    const p = document.createElement('div'); p.className = 'epane'; p.id = 'ep-vue'; first.insertAdjacentElement('beforebegin', p);
    const rest = { ...PANES }; Object.keys(PANES).forEach(k => delete PANES[k]); PANES.vue = ['Vue d’ensemble', []]; Object.assign(PANES, rest);
    const ev0 = evalTab; evalTab = function (t) { ev0(t); if (t === 'vue') overview(); };
    evalTab('vue');
    fetch('/metrics', { credentials: 'same-origin' }).then(r => r.ok ? r.json() : null).then(d => { M = d; overview(); }).catch(() => { M = null; const h = document.getElementById('ep-vue'); if (h) h.insertAdjacentHTML('beforeend', '<div class="notice">Les mesures sont momentanément indisponibles. Veuillez réessayer.</div>'); });
  }
  window.VCX = () => { dossier(); };
  evalSetup(); dossier();
})();
