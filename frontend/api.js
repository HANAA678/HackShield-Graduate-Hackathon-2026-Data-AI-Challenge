// Relie la maquette V10 au backend. Chargé après le script de la maquette.
// Si le backend est arrêté, la page garde ses données de démonstration.
(async () => {
  const el = id => document.getElementById(id);
  const call = async (url, options) => {
    const r = await fetch(url, options);
    if (!r.ok) throw Error((await r.json().catch(() => ({}))).detail || 'Erreur ' + r.status);
    return r.json();
  };
  const post = (url, body) => call(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
  const ROUTE = { automatic: 'auto', human_review: 'hum', fraud_review: 'fr' };
  const ENDS = { automatic: 'Décision automatique', human_review: 'Revue humaine', fraud_review: 'Revue fraude' };
  const TITLE = { covered: 'Pris en charge', not_covered: 'Non couvert', undetermined: 'Indéterminé' };
  const REVIEW = { covered: 'Pris en charge', not_covered: 'Non couvert', piece: 'Pièce ou explications demandées', escalate: 'Escaladé à la cellule fraude', close: 'Classé sans suite' };

  // ----- 1. Transformer une réponse de l'API en dossier affichable -----
  function put(i, c) {
    const d = c.decision, b = c.board, x = b.x, ded = x.pol.ded;
    Object.assign(K[i], {
      ev: b.r.ev.map(e => [e.id, e.kind, esc(e.text), e.conf, e.ref]), cit: d.citations,
      route: ROUTE[d.route], fin: ENDS[d.route], dt: TITLE[d.decision],
      dx: b.r.phrases.map(p => p[0]).join('. ') + '.',
      amt: d.eligible_amount_eur === null ? null : [d.eligible_amount_eur + ded, ded],
      f: d.fraud_score, cf: d.confidence, let: c.letter, acts: [], runs: c.runs,
      sig: d.fraud_signals.length ? d.fraud_signals.map(s => esc(s.replace(/ \(ev-[^)]*\)/, '')))
        : [d.fraud_score === null ? 'Score non évalué.' : 'Aucun signal détecté.'],
      nt: 'Résultat calculé par le backend.', x, board: { ...b.r, phrases: b.r.phrases.map(p => [esc(p[0]), p[1]]), tags: b.r.tags.map(t => ({ ...t, text: esc(t.text) })) }, files: b.files,
      missing: !x.est && x.type === 'collision',
      store: c.store, requests: c.requests || [],
      docs: [['Déclaration', 'Reçue'], ['Photos', b.files.some(f => f.kind === 'image') ? 'Reçues' : x.type === 'collision' ? 'Manquant' : 'Non jointes'], ['Devis', x.est ? 'Reçu' : x.estNote ? 'À vérifier' : 'Manquant']],
    });
    coherence[i] = { status: c.store.consistency.status, issues: c.issues };
    DEC[i] = d.decision;
    const r = c.review;
    if (r) REV[i] = { lab: REVIEW[r.decision] + (r.decision === 'covered' ? ' · ' + eur(r.amount_eur) : ''), why: r.reason, cit: r.citations, final: ['covered', 'not_covered', 'close'].includes(r.decision) };
    else delete REV[i];
    if (c.contested) CONTEST[i] = 1; else delete CONTEST[i];
    if (c.client_docs) CLIENTDOC[i] = 1; else delete CLIENTDOC[i];
  }
  function add(c) {                       // nouveau dossier déposé par un client
    const q = c.claim, i = K.length;
    const type = { collision: 'Collision', mechanical_failure: 'Panne mécanique' }[q.incident_type] || 'Autre sinistre';
    K.push({ id: q.claim_id, lab: 'Nouveau dépôt client', sub: type + ' · ' + eFr(q.incident_date) });
    CLAIMS.push({ claim_id: q.claim_id, policy_id: q.policy_id, incident: { date: q.incident_date, type: q.incident_type, description: q.description }, estimated_amount_eur: q.amount_eur });
    POLICIES.push(c.policy || { policy_id: esc(q.policy_id) + ' (inconnue)', coverage: [], deductible_eur: 0 });
    put(i, c);
    return i;
  }
  const reload = async i => { put(i, await call('/claims/' + K[i].id)); refresh(); };
  function refresh() { if (cur < K.length) render(cur); drawQ(); drawAgency(); track(trackIndex); }

  // ----- 1 bis. Connexion -----
  let ME = { auth: false };
  try { ME = await call('/me'); } catch (err) { console.warn('Backend indisponible, démonstration conservée', err); return; }
  const HOME = { client: 'client', agent: 'agence' };
  if (ME.auth) {
    document.body.insertAdjacentHTML('beforeend', '<dialog class="trdlg" id="logdlg" aria-labelledby="logt"><header><b id="logt">Connexion</b><button type="button" id="logx" aria-label="Fermer">×</button></header><div><form id="logform"><label class="field">Nom d’utilisateur<input id="logn" autocomplete="username" required></label><label class="field">Mot de passe<input id="logp" type="password" autocomplete="current-password" required></label><p class="err" id="loge" role="alert"></p><button class="primary">Se connecter</button><p class="note">Les comptes de démonstration sont dans le fichier comptes-demo.txt.</p></form></div></dialog>');
    el('logx').onclick = () => el('logdlg').close();
    document.addEventListener('click', e => {
      const b = e.target.closest('button[data-space]');
      if (!b || ME.role === b.dataset.space) return;
      e.stopImmediatePropagation(); e.preventDefault();
      el('logt').textContent = b.dataset.space === 'agent' ? 'Connexion du gestionnaire' : 'Connexion du client';
      el('logdlg').dataset.want = b.dataset.space; el('loge').textContent = ''; el('logdlg').showModal(); el('logn').focus();
    }, true);
    el('logform').addEventListener('submit', async e => {
      e.preventDefault();
      try {
        const r = await post('/login', { name: el('logn').value, password: el('logp').value });
        if (r.role !== el('logdlg').dataset.want) { await post('/logout'); throw Error('Ce compte n’a pas accès à cet espace.'); }
        location.hash = HOME[r.role]; location.reload();
      } catch (err) { el('loge').textContent = err.message; el('logp').value = ''; }
    });
    const foot = [...document.querySelectorAll('#v-accueil p')].find(p => p.textContent.includes('remplace la connexion'));
    if (foot) foot.innerHTML = foot.innerHTML.replace(/Démonstration : le choix[^.]*\.[^.]*\./, 'Chaque espace est protégé par un compte.');
    const jury = [...document.querySelectorAll('#v-accueil a, #v-accueil button')].find(x => x.textContent.includes('présentation au jury'));
    if (jury && ME.role !== 'agent') jury.hidden = true;
    if (!ME.role) return;
    // Quitter un espace, c'est se déconnecter.
    el('switch').onclick = async () => { try { await post('/logout'); } catch { /* session déjà finie */ } location.hash = ''; location.reload(); };
    el('switch').textContent = 'Se déconnecter';
  }

  // ----- 2. Charger tous les dossiers -----
  try {
    const list = await call('/claims');
    for (const { claim_id } of list) {
      const c = await call('/claims/' + claim_id), i = K.findIndex(k => k.id === claim_id);
      if (i >= 0) put(i, c); else add(c);
    }
  } catch (err) { console.warn('Backend indisponible, démonstration conservée', err); return; }

  // ----- 3. Adapter l'affichage aux dossiers du backend -----
  qList = () => K.map((k, i) => ({ i, n: k.route === 'fr' ? 0 : 1 })).filter(q => K[q.i].route !== 'auto' || CONTEST[q.i]).sort((a, b) => a.n - b.n);
  const files0 = renderFiles, preview0 = preview, dom0 = tDom;
  const NEW = i => i > 4, name = (f, n) => ({ image: 'Photo', doc: 'Document', audio: 'Audio' })[f.kind] + ' ' + (n + 1);
  renderFiles = i => {
    if (!NEW(i)) return files0(i);
    const list = K[i].files.map(name);
    el('filepreview').innerHTML = [...list, 'claims.json', 'auto-policy-synthetic.md'].map(f => '<button data-file="' + f + '">' + f + '</button>').join('');
    preview(list[0] || 'claims.json');
  };
  preview = f => {
    const n = NEW(cur) ? K[cur].files.map(name).indexOf(f) : -1;
    if (n < 0) return preview0(f);
    const p = K[cur].files[n];
    document.querySelectorAll('[data-file]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.file === f)));
    el('car').innerHTML = p.kind === 'image' ? '<img alt="Pièce déposée" src="' + p.url + '">' : p.kind === 'audio' ? '<audio controls src="' + p.url + '"></audio>' : '<a href="' + p.url + '" target="_blank" rel="noopener">Ouvrir le document</a>';
  };
  tDom = () => {
    if (!NEW(cur)) return dom0();
    const x = K[cur].x;
    return '<table><tr><th>Champ du devis</th><th>Valeur</th></tr><tr><td>Montant TTC</td><td>' + (x.est ? eNum(x.estAmt) : 'Non lu') + '</td></tr><tr><td>Date</td><td>' + (x.est && x.estDate ? eFr(x.estDate) : 'Non lue') + '</td></tr></table>';
  };

  // Un client ne voit que ses propres dossiers.
  if (ME.role === 'client') {
    const track0 = track, box = el('trackcases');
    track = i => {
      const mine = K.map((_, j) => j).filter(j => j > 4);
      if (!(i === 99 && localCase) && !mine.includes(i)) i = mine[mine.length - 1];
      const none = i === undefined;
      const v = box.parentElement; v.querySelector('.demoline').style.display = 'none'; v.querySelector('.layout').style.display = none ? 'none' : '';
      if (none) { box.innerHTML = '<p>Vous n’avez pas encore déclaré de sinistre.</p>'; return; }
      track0(i);
      box.querySelectorAll('[data-track]').forEach(b => { if (+b.dataset.track < 5) b.remove(); });
    };
  }

  // ----- 4. Espace client -----
  // Dépôt en direct : chaque étape s'affiche dès que le serveur l'annonce (flux SSE sur POST /claims/live).
  // Si le flux ne marche pas (ancien serveur, proxy), on revient au dépôt classique.
  const STEP_ORDER = ['lecture', 'pieces', 'contrat', 'controle', 'decision'];
  const STEP_LABEL = { lecture: 'Vérification du dossier', pieces: 'Analyse des pièces justificatives', contrat: 'Vérification du contrat et des risques', controle: 'Contrôle de la cohérence', decision: 'Élaboration de la décision' };
  const wait = ms => new Promise(r => setTimeout(r, ms));
  async function live(fd, out) {
    let r;
    try { r = await fetch('/claims/live', { method: 'POST', body: fd }); } catch { r = null; }
    if (!r || r.status === 404 || r.status === 405 || !r.body) return (await call('/claims', { method: 'POST', body: fd })).claim_id;
    if (!r.ok) throw Error((await r.json().catch(() => ({}))).detail || 'Erreur ' + r.status);
    const box = document.createElement('ol'); box.className = 'livesteps'; box.setAttribute('aria-live', 'polite');
    out.hidden = false; out.querySelectorAll('.livesteps').forEach(x => x.remove()); out.appendChild(box);
    const row = {}, agents = {};
    STEP_ORDER.forEach(k => { const li = document.createElement('li'); li.dataset.state = 'pending'; li.innerHTML = '<b></b><span></span>'; box.appendChild(li); row[k] = li; });
    const show = async ev => {
      if (ev.type === 'step') {
        const li = row[ev.step]; li.dataset.state = ev.state;
        li.querySelector('b').textContent = STEP_LABEL[ev.step] || ev.label;
        // Le client ne voit pas l'indice de risque interne : seulement que le contrat a été vérifié.
        const detail = ev.step === 'contrat' && ev.state === 'done' ? 'Contrat vérifié' : ev.detail;
        if (detail) li.querySelector('span').textContent = detail;
        else if (ev.state === 'running') li.querySelector('span').textContent = 'en cours…';
        await wait(ev.state === 'done' ? 260 : 120);     // rythme de lecture : le calcul, lui, est déjà fini
      } else if (ev.type === 'agent') {
        agents[ev.agent] = ev.label + (ev.status === 'ok' ? ' ✓' : ev.status === 'skipped' ? ' : absent' : ' : à vérifier');
        row.pieces.querySelector('span').textContent = Object.values(agents).join(' · ');
        await wait(90);
      }
    };
    const reader = r.body.getReader(), dec = new TextDecoder();
    let buf = '', end = null;
    STEP_ORDER.forEach(k => row[k].querySelector('b').textContent = STEP_LABEL[k]);
    while (!end) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let k;
      while ((k = buf.indexOf('\n\n')) >= 0) {
        const line = buf.slice(0, k); buf = buf.slice(k + 2);
        if (!line.startsWith('data: ')) continue;
        const ev = JSON.parse(line.slice(6));
        if (ev.type === 'done' || ev.type === 'error') end = ev; else await show(ev);
      }
    }
    STEP_ORDER.forEach(k => { if (row[k].dataset.state !== 'done') { row[k].dataset.state = 'skipped'; row[k].querySelector('span').textContent = 'étape non réalisée : un gestionnaire examinera le dossier'; } });
    if (!end || end.type === 'error') throw Error(end ? end.detail : 'Flux interrompu');
    return end.claim_id;
  }

  el('claimform').addEventListener('submit', async () => {
    if (!localCase) return;                      // refusé par les contrôles de la page
    const v = id => el(id).value.trim(), out = el('uploadresult'), fd = new FormData();
    const type = v('incidenttype').startsWith('Collision') ? 'collision' : v('incidenttype') === 'Panne mécanique' ? 'mechanical_failure' : 'other';
    Object.entries({ policy_id: v('policy'), incident_date: v('incidentdate'), incident_type: type, amount_eur: v('claimamount'), description: v('description'), domain: v('domain') }).forEach(([k, x]) => fd.append(k, x));
    // Le devis d'abord : c'est le document que l'agent lit.
    for (const id of ['estimate', 'photos', 'audio', 'formfile']) for (const f of el(id).files) fd.append('files', f);
    const first = out.querySelector('p');
    try {
      const claim_id = await live(fd, out);
      const i = add(await call('/claims/' + claim_id));
      first.textContent = 'Votre dossier est enregistré. Numéro : ' + claim_id + '.';
      trackIndex = i;
    } catch (err) {
      out.replaceChildren(first); first.textContent = 'Votre dossier n’a pas pu être enregistré. Vérifiez vos informations et réessayez.';
      console.warn(err); trackIndex = 0;
    }
    localCase = null; delete REV[99]; refresh();
  });
  document.addEventListener('click', async e => {
    const b = e.target.closest('[data-cdoc],[data-contest]');
    if (!b) return;
    const i = trackIndex, u = '/claims/' + K[i].id;
    try {
      if (b.dataset.contest) await post(u + '/contest');
      else {
        const f = el('trackupload').files[0];
        if (!f || !f.size || !/\.(pdf|txt|jpe?g|png|webp|svg)$/i.test(f.name)) return;
        const fd = new FormData(); fd.append('files', f);
        await call(u + '/documents', { method: 'POST', body: fd });
      }
      await reload(i);
    } catch (err) { el('trackmsg').textContent = 'L’envoi a échoué. Réessayez.'; }
  }, true);

  // Pièces demandées au client : la liste vient du backend.
  const track1 = track;
  track = i => {
    track1(i);
    const k = K[trackIndex], ask = (k && k.requests) || [], r = REV[trackIndex];
    if (!ask.length || trackIndex === 99 || (r && r.final)) return;
    el('tracknext').textContent = 'Il nous manque une pièce'.replace('une pièce', ask.length > 1 ? 'des pièces' : 'une pièce');
    el('trackmsg').textContent = 'Envoyez-la ici pour que nous puissions continuer.'.replace('la', ask.length > 1 ? 'les' : 'la');
    el('trackaction').innerHTML = '<ul class="asklist">' + ask.map(a => '<li><b>' + esc(a.title) + '</b><br>' + esc(a.text) + '</li>').join('') + '</ul><label class="field">Ajouter un document<input id="trackupload" type="file" accept=".pdf,.txt,image/*"></label><button class="primary" data-cdoc="1" style="margin-top:12px">Envoyer</button>';
  };

  // ----- 5. Revue humaine -----
  document.addEventListener('submit', e => {
    if (e.target.id !== 'revform' || qsel > 90) return;
    const i = qsel, decision = el('revdec').value, reason = el('revwhy').value.trim();
    const cites = [...e.target.querySelectorAll('input:checked')].map(x => x.value), amount = +el('revamt').value;
    const final = ['covered', 'not_covered'].includes(decision);
    if (!reason || (final && !cites.length) || (decision === 'covered' && !(amount > 0))) return;   // la page affiche l'erreur
    post('/claims/' + K[i].id + '/review', { decision, reason, citations: cites, amount_eur: decision === 'covered' ? amount : null })
      .then(() => reload(i)).then(() => { el('reviewstatus').textContent = K[i].id + ' : décision enregistrée.'; })
      .catch(err => { delete REV[i]; drawQ(); el('reviewstatus').textContent = 'Décision refusée : ' + err.message; });
  }, true);

  // ----- 6. Tableau d'enquête : chaque essai est recalculé par le backend -----
  let turn = 0;
  const labPage = lab;
  lab = async () => {
    const mine = ++turn, i = cur, o = base(i), samePhoto = JSON.stringify(X.photos) === JSON.stringify(o.photos);
    delete X.r;
    try {
      const b = await post('/claims/' + K[i].id + '/simulate', {
        incident_date: X.date, incident_type: X.type === 'other' ? null : X.type, amount_eur: X.amount,
        estimate: X.est === o.est ? 'keep' : X.est ? 'add' : 'none',
        photo: samePhoto ? 'keep' : X.photos.includes('left') ? 'left' : 'none',
        attack: X.fake ? 'fake' : X.inj ? 'inject' : null });
      if (mine !== turn || i !== cur) return;    // un essai plus récent est en cours
      X.r = b.r;
    } catch (err) { console.warn('Calcul local', err); }
    if (mine === turn) labPage();
  };
  document.querySelector('#lab .note').textContent = 'Chaque essai est recalculé par le backend, sans rien enregistrer.';

  // ----- 7. Outils du dossier -----
  ask = async q => {
    q = q.trim(); if (!q) return;
    const i = cur, log = CHATS[i] = CHATS[i] || [];
    log.push({ me: 1, t: q });
    el('chatin').value = ''; drawChat(true);
    try { const a = await post('/claims/' + K[i].id + '/chat', { question: q }); log.push({ t: a.text, c: a.citations }); }
    catch { log.push({ t: 'L’assistant ne répond pas. Réessayez.' }); }
    if (cur === i) drawChat();
  };
  const audio0 = tAudio;
  tAudio = () => {
    const e = K[cur].store && K[cur].store.evidences.find(x => x.evidence_id === 'ev-audio-statement');
    if (!e) return audio0();
    const kinds = { collision: 'Un choc', mechanical_failure: 'Une panne', mixed: 'Un choc et une panne' };
    return '<h3>Analyste de déclaration</h3><div class="docpreview">« ' + esc(e.attributes.text) + ' »</div><p>Entendu : ' + (kinds[e.attributes.incident_type] || 'type de sinistre non précisé') + (e.attributes.dates.length ? ', le ' + e.attributes.dates.map(eFr).join(', ') : '') + '. Confiance : ' + Math.round(e.confidence * 100) + ' %.</p>';
  };
  const SIM = {};
  tSim = () => {
    const i = cur;
    if (!SIM[i]) { call('/claims/' + K[i].id + '/similar').then(s => { SIM[i] = s; if (tab === 'sim' && cur === i) drawTool(); }).catch(console.warn); return '<p>Recherche en cours…</p>'; }
    return '<h3>Dossiers similaires</h3><div class="tablewrap"><table><tr><th>Dossier</th><th>Similarité</th><th>Points communs</th><th></th></tr>' + SIM[i].map(s => '<tr><td><b>' + s.claim_id + '</b></td><td>' + Math.round(s.score * 100) + ' %</td><td>' + s.common.join(', ') + '</td><td><button class="secondary" data-go="' + (K.findIndex(k => k.id === s.claim_id) + 1) + '">Ouvrir</button></td></tr>').join('') + '</table></div>';
  };
  const AGENT = { validation: 'Validation', form: 'Formulaire', image: 'Image', pdf: 'Devis', audio: 'Audio', contract: 'Contrat', fraud: 'Fraude', audit: 'Cohérence', arbiter: 'Arbitre', writer: 'Lettre', classifier: 'Classification' };
  let PR = {};
  tPert = () => {
    const i = cur, p = pert, key = i + p, k = K[i];
    let h = '<h3>Tester un dossier perturbé</h3><p class="note">Le test est exécuté par le backend. Le dossier d’origine n’est pas modifié.</p><div class="tabs">' + Object.keys(PERT).map(x => '<button data-pert="' + x + '" aria-pressed="' + (x === p) + '">' + PERT[x] + '</button>').join('') + '</div>';
    if (!p) return h;
    if (!PR[key]) { post('/claims/' + k.id + '/perturb/' + p).then(r => { PR[key] = r; if (tab === 'pert' && cur === i) drawTool(); }).catch(console.warn); return h + '<p>Test en cours…</p>'; }
    const r = PR[key], n = x => DT(x) + (x.amount != null ? ', ' + eNum(x.amount) : '');
    return h + (r.runs.length ? r.runs.map(x => '<p><span class="codebadge err">' + x.status + '</span> ' + (AGENT[x.agent] || 'Registre de preuves') + (x.attempts > 1 ? ', ' + x.attempts + ' essais' : '') + '</p>').join('') : '<p><span class="codebadge ok">Aucune panne</span></p>') + '<div class="baft"><div><small>Avant</small><br><b>' + n(k.board) + '</b><br>' + k.board.ev.length + ' preuves</div><div><small>Après</small><br><b>' + n(r.board.r) + '</b><br>' + r.board.r.ev.length + ' preuves</div></div>';
  };

  // ----- 8. Évaluation -----
  el('benchgo').onclick = async () => {
    const b = el('benchgo'); b.disabled = true; b.textContent = 'Calcul en cours…';
    try {
      const r = await post('/bench'), c = { automatic: 0, human_review: 0, fraud_review: 0 };
      r.routes.forEach(x => c[x]++); drawBench(r.routes, c, r.broken, r.citations);
    } catch { bench(); }
    b.disabled = false; b.textContent = 'Lancer 500 dossiers';
  };
  try { (await call('/rejected')).forEach(r => rejectedLog.push({ timestamp: r.at, claim_id: r.claim_id, status: r.state, origin: 'backend', missing_evidence_ids: [r.detail] })); renderRejected(); } catch (err) { console.warn(err); }
  try { displayResults(await call('/metrics'), 'mesures du backend'); document.querySelectorAll('#metriccards small').forEach(s => { s.textContent = s.textContent.replace(' · à mesurer', ''); }); } catch { /* lancer evaluation.run_eval */ }

  document.querySelector('.tag').textContent = 'Service disponible';
  refresh();
  if (ME.role) {
    const v = location.hash.slice(1);
    setSpace(ME.role);
    const go = v && v !== 'accueil' && allowed(v) ? v : HOME[ME.role];
    history.replaceState(null, '', '#' + go); show(go);
  }
})();
