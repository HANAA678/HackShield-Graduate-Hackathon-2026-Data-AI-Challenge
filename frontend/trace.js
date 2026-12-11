// Traçabilité des preuves. Tout ce qui s'affiche ici vient du backend (GET /claims/{id}/trace).
(() => {
  const el = id => document.getElementById(id);
  const call = async (url, options) => {
    const r = await fetch(url, options), j = await r.json().catch(() => ({}));
    if (!r.ok) throw Error(typeof j.detail === 'string' ? j.detail : 'Erreur ' + r.status);
    return j;
  };
  const STATUS = { valid: ['✓', 'Valide'], contradictory: ['✕', 'Contradictoire'], insufficient: ['!', 'Insuffisante'], rejected: ['–', 'Rejetée'] };
  const SOURCE = { form: 'Formulaire', image: 'Image', pdf: 'Document', audio: 'Audio', contract: 'Contrat' };
  const STATE = { invalid_input: 'Dossier incomplet', low_quality: 'Pièce illisible', extraction_failed: 'Extraction en échec', citation_invalid: 'Citation refusée', needs_human_review: 'Revue humaine nécessaire' };
  const RES = { validated: 'Décision contrôlée', rejected: 'Réponses de l’arbitre rejetées', no_evidence: 'Aucune preuve exploitable' };
  const TABS3 = { ev: 'Preuves', gr: 'Accords et conflits', q: 'Qualité', ck: 'Contrôles de l’arbitre', cf: 'Débloquer le dossier', lab: 'Laboratoire' };
  let T = null, pane = 'ev', tests = {}, test = null, result = null, busy = false, turn = 0, target = '', W = null;
  const F = { agent: '', source_type: '', status: '', conf: '', used: '' };

  el('lab').insertAdjacentHTML('afterend', '<section class="card" id="trsec"><h2>Traçabilité des preuves</h2><p>D’où vient chaque preuve, qui l’a contrôlée et à quoi elle a servi.</p><div class="tabs" id="trtabs" role="tablist"></div><div id="trout"></div></section>');
  document.body.insertAdjacentHTML('beforeend', '<dialog class="trdlg" id="trdlg" aria-labelledby="trdt"><header><b id="trdt"></b><span id="trds"></span><button type="button" id="trdx" aria-label="Fermer">×</button></header><div id="trdb"></div></dialog>');

  const badge = s => '<span class="trs ' + s + '"><span aria-hidden="true">' + STATUS[s][0] + '</span>' + STATUS[s][1] + '</span>';
  const pc = x => x == null ? '' : Math.round(x * 100) + ' %';
  const li = (t, x, off) => '<li' + (off ? ' class="off"' : '') + '><b>' + t + '</b>' + x + '</li>';

  function detail(c) {
    if (c.status === 'rejected') return '<p><b>Refusée à l’entrée du registre.</b> L’arbitre ne l’a jamais vue.</p><p class="trq">' + esc(c.reason) + '</p><dl class="trdl" style="margin-top:12px"><dt>Agent</dt><dd>' + esc(c.agent) + '</dd><dt>Identifiant</dt><dd>' + esc(c.evidence_id) + '</dd></dl>';
    const a = c.audit || {}, row = (t, x) => x ? '<dt>' + t + '</dt><dd>' + x + '</dd>' : '';
    const doc = c.document_url ? '<a href="' + esc(c.document_url) + '" target="_blank" rel="noopener">' + esc(a.document) + '</a>' : esc(a.document || 'Non précisé');
    return '<ol class="trchain">' + li('Document', doc) + li('Agent', esc(c.agent || 'Non précisé')) + li('Preuve', pc(c.confidence) + ' de confiance') + li('Contrôles', esc(c.controls.join(', ') || 'Aucun')) + li('Arbitre', c.used ? 'Citée' : 'Non citée', !c.used) + li('Décision', c.conclusions.length ? c.conclusions.map(esc).join('<br>') : 'Non utilisée', !c.used) + '</ol>'
      + '<dl class="trdl">' + row('Contenu', esc(c.claim)) + row('Extrait', a.excerpt && '<span class="trq" style="display:inline-block">' + esc(a.excerpt) + '</span>')
      + (c.contradictions.length ? row('Contradiction', c.contradictions.map(x => esc(x.text) + ' Avec <button type="button" class="chip" data-tr="' + esc(x.with) + '">' + esc(x.with) + '</button>').join('<br>')) : '')
      + row('Remarque', c.status === 'insufficient' && esc(c.reason)) + row('Méthode', esc(a.method || 'Non précisée')) + row('Version', a.model_version && esc(a.model_version)) + row('Page', a.page) + row('Référence', esc(c.source_ref)) + row('Extraite le', a.extracted_at && new Date(a.extracted_at).toLocaleString('fr-FR')) + row('Identifiant', esc(c.evidence_id)) + row('Empreinte', a.sha256 && '<span title="' + esc(a.sha256) + '">' + esc(a.sha256.slice(0, 16)) + '…</span>') + row('Exécution', a.run_id && esc(a.run_id)) + '</dl>';
  }

  function open(id) {
    const c = T && T.cards.find(x => x.evidence_id === id);
    if (!c) return false;
    el('trdt').textContent = c.text; el('trds').innerHTML = badge(c.status); el('trdb').innerHTML = detail(c);
    if (!el('trdlg').open) el('trdlg').showModal();
    return true;
  }

  const PANES3 = {
    ev() {
      const uniq = k => [...new Set(T.cards.map(c => c[k]).filter(Boolean))];
      const sel = (k, t, opts) => '<label>' + t + '<select data-trf="' + k + '"><option value="">' + (k === "agent" || k === "status" ? "Tous" : "Toutes") + '</option>' + opts.map(([v, x]) => '<option value="' + esc(v) + '"' + (F[k] === v ? ' selected' : '') + '>' + esc(x) + '</option>').join('') + '</select></label>';
      const list = T.cards.filter(c => (!F.agent || c.agent === F.agent) && (!F.source_type || c.source_type === F.source_type) && (!F.status || c.status === F.status) && (!F.used || String(c.used) === F.used) && (!F.conf || (c.confidence != null && (F.conf === 'hi' ? c.confidence >= .9 : F.conf === 'mid' ? c.confidence >= .6 && c.confidence < .9 : c.confidence < .6))));
      const Q = [['', 'Toutes'], ['used', 'Utilisées pour décider'], ['contradictory', 'Contradictoires'], ['insufficient', 'À vérifier']];
      const qOn = v => v === 'used' ? F.used === 'true' && !F.status : v ? F.status === v && !F.used : !F.status && !F.used;
      return '<div class="trquick" role="group" aria-label="Filtrer les preuves">' + Q.map(([v, x]) => '<button type="button" data-trq="' + v + '" aria-pressed="' + qOn(v) + '">' + x + '</button>').join('') + '</div>'
        + '<details class="trmore"' + (F.agent || F.source_type || F.conf ? ' open' : '') + '><summary>Filtres avancés</summary><div class="trflt">' + sel('agent', 'Analyse', uniq('agent').map(x => [x, x])) + sel('source_type', 'Source', uniq('source_type').map(x => [x, SOURCE[x]])) + sel('status', 'Statut', Object.entries(STATUS).map(([k, v]) => [k, v[1]])) + sel('conf', 'Niveau de confiance', [['hi', '90 % et plus'], ['mid', 'De 60 à 89 %'], ['lo', 'Moins de 60 %']]) + sel('used', 'Utilisée pour décider', [['true', 'Utilisée'], ['false', 'Non utilisée']]) + '</div></details><p class="note" role="status">' + list.length + ' preuve' + (list.length > 1 ? 's' : '') + ' sur ' + T.cards.length + '</p>'
        + (list.map(c => '<details class="trc st-' + c.status + '"><summary>' + badge(c.status) + '<b>' + esc(c.text) + '</b><small>' + esc(c.agent || '') + '</small><small>' + (c.used ? 'Utilisée' : 'Non utilisée') + '</small></summary><div>' + detail(c) + '</div></details>').join('') || '<div class="notice">Aucune preuve ne correspond à ces filtres.</div>');
    },
    gr() {
      const L = T.links || []; if (!L.length) return '<div class="notice">Aucun lien vérifié entre les preuves de ce dossier.</div>';
      const ids = [...new Set(L.flatMap(l => [l.a, l.b]))], card = id => T.cards.find(c => c.evidence_id === id), W2 = 900, H2 = Math.max(380, ids.length * 46), left = [], right = [];
      // Deux colonnes : déclarations du client à gauche, pièces et contrat à droite.
      ids.forEach(id => (/^ev-(form|audio)/.test(id) ? left : right).push(id));
      if (!left.length) left.push(right.shift());
      const pos = {}; [[left, 10], [right, W2 - 310]].forEach(([g, x]) => g.forEach((id, i) => { pos[id] = { x, y: (i + .5) * H2 / g.length }; }));
      const path = l => { const p = pos[l.a], q = pos[l.b], same = p.x === q.x, px = p.x < 400 ? p.x + 300 : p.x, qx = q.x < 400 ? q.x + 300 : q.x, d = p.x < 400 ? 90 : -90; return same ? 'M' + px + ' ' + p.y + 'C' + (px + d) + ' ' + p.y + ' ' + (qx + d) + ' ' + q.y + ' ' + qx + ' ' + q.y : 'M' + px + ' ' + p.y + 'C' + W2 / 2 + ' ' + p.y + ' ' + W2 / 2 + ' ' + q.y + ' ' + qx + ' ' + q.y; };
      const bad = new Set(L.filter(l => !l.ok).flatMap(l => [l.a, l.b])), cut = t => t.length > 38 ? t.slice(0, 36).trimEnd() + '…' : t, no = L.filter(l => !l.ok), ok = L.filter(l => l.ok);
      const rows = (g, c, m) => g.map(l => '<li class="' + c + '"><span aria-hidden="true">' + m + '</span>' + esc(l.text) + '</li>').join('');
      return '<p>' + ok.length + ' accord' + (ok.length > 1 ? 's' : '') + ', ' + no.length + ' conflit' + (no.length > 1 ? 's' : '') + ' entre les preuves.</p><p class="lklegend"><span class="ok">Vert : informations concordantes</span> <span class="no">Rouge : informations contradictoires</span></p><div class="lkw"><svg class="lk" viewBox="0 0 ' + W2 + ' ' + H2 + '" role="img" aria-label="' + ok.length + ' accords et ' + no.length + ' conflits">' + ok.concat(no).map(l => '<path d="' + path(l) + '" class="' + (l.ok ? 'ok' : 'no') + '"><title>' + esc(l.text) + '</title></path>').join('') + ids.map(id => { const c = card(id), p = pos[id]; return '<g class="nd' + (bad.has(id) ? ' bad' : '') + '" data-tr="' + esc(id) + '" tabindex="0" role="button"><rect x="' + p.x + '" y="' + (p.y - 18) + '" width="300" height="36" rx="10"/><text x="' + (p.x + 14) + '" y="' + (p.y + 5) + '">' + esc(cut(c ? c.text : id)) + '</text></g>'; }).join('') + '</svg></div><ul class="lkl">' + rows(no, 'no', '✕') + rows(ok, 'ok', '✓') + '</ul>';
    },
    q() {
      const q = T.quality, n = (b, t) => '<div><b>' + b + '</b><span>' + t + '</span></div>';
      return '<b>Complétude du dossier : ' + q.completeness_pct + ' %</b><div class="trbar"><i style="width:' + q.completeness_pct + '%"></i></div><p class="note" style="margin-top:0">' + esc(q.completeness_formula) + '. Ce n’est ni un score de fraude, ni une chance d’être payé.</p>'
        + '<div class="trq4">' + n(q.extracted, 'preuves extraites') + n(q.validated, 'validées') + n(q.rejected, 'rejetées') + n(q.contradictory, 'contradictoires') + n(q.citations_verified + '/' + q.citations, 'citations vérifiées') + n(q.citations_irrelevant, 'citations hors sujet') + n(q.attempts, q.attempts > 1 ? 'tentatives de l’arbitre' : 'tentative de l’arbitre') + n(q.confidence_mean == null ? '–' : pc(q.confidence_mean), 'confiance moyenne') + '</div>'
        + '<dl class="trdl" style="margin-top:20px"><dt>Il manque</dt><dd>' + (q.missing.map(esc).join(', ') || 'Rien') + '</dd><dt>Contradictions</dt><dd>' + (q.contradictions.map(esc).join('<br>') || 'Aucune') + '</dd><dt>Confiance la plus basse</dt><dd>' + (pc(q.confidence_min) || 'Non calculée') + '</dd><dt>État du dossier</dt><dd>' + RES[q.decision_status] + (q.states.length ? '. ' + q.states.map(s => STATE[s]).join(', ') : '') + '</dd></dl>';
    },
    ck() {
      const L = { 1: 'Niveau 1. La réponse est bien formée', 2: 'Niveau 2. Les preuves citées existent', 3: 'Niveau 3. Les preuves justifient la décision' };
      if (!T.attempts.length) return '<div class="notice"><b>L’arbitre n’a pas été interrogé.</b> Aucune preuve exploitable : le dossier va directement chez un humain.</div>';
      return T.attempts.map(a => '<h3 style="margin-top:8px">Tentative ' + a.attempt + (a.valid ? ' : acceptée' : ' : rejetée') + '</h3>' + [1, 2, 3].map(l => { const k = a.checks.filter(c => c.level === l); return '<div class="trlev"><h4>' + L[l] + '</h4>' + (k.length ? '<ul>' + k.map(c => '<li class="' + (c.ok ? '' : 'no') + '">' + (c.ok ? '✓ ' : '✕ ') + esc(c.name) + (c.ok ? '' : ' : ' + esc(c.detail)) + '</li>').join('') + '</ul>' : '<p>Non exécuté : un niveau précédent a échoué.</p>') + '</div>'; }).join('')).join('') + '<p class="note">Vérification du sens par un modèle de langage : ' + esc(T.attempts[T.attempts.length - 1].semantic) + '. Le niveau 3 contrôle des faits, des dates et des calculs.</p>';
    },
    cf() {
      if (!W) return '<p class="note" role="status">Calcul en cours…</p>';
      if (W.error) return '<div class="notice">' + esc(W.error) + '</div>';
      const out = { covered: 'Pris en charge', not_covered: 'Non couvert' }, ends = { automatic: 'décision automatique', human_review: 'revue humaine', fraud_review: 'revue fraude' };
      let h = '';
      if (W.status === 'decided') h = '<p>Ce dossier est déjà décidé. ' + (W.tipping.length ? 'Voici ce qui le ferait changer.' : 'Aucune des hypothèses testées ne change la décision.') + '</p>' + W.tipping.map(x => '<div class="cfrow"><span class="cfbox">' + esc(x.change[0].toUpperCase() + x.change.slice(1)) + '</span><span class="cfres">' + ends[x.route][0].toUpperCase() + ends[x.route].slice(1) + '</span></div>').join('');
      else if (W.status === 'stuck') h = '<div class="notice"><b>Aucun changement simple ne débloque ce dossier.</b> Un gestionnaire doit l’étudier.</div>';
      else h = '<p>Ce qu’il faudrait pour que ce dossier soit décidé automatiquement :</p>' + W.ways.map(w => '<div class="cfrow"><span class="cfbox">' + w.changes.map(c => esc(c[0].toUpperCase() + c.slice(1))).join('<i>et</i>') + '</span><span class="cfres">' + out[w.decision] + (w.amount != null ? ', ' + eNum(w.amount) : '') + '</span></div>').join('');
      h += '<p class="note">Le moteur a été réexécuté pour chaque hypothèse. Ce ne sont pas des preuves, et le client ne voit pas cette page.</p>';
      if (W.message) h += '<h3 style="margin:22px 0 8px">Demande de pièces à relire</h3><p class="trq cfmsg" id="cfmsg">' + esc(W.message) + '</p><button type="button" class="secondary" id="cfcopy" style="margin-top:10px">Copier le message</button>';
      return h;
    },
    lab() {
      const opts = T.cards.filter(c => c.status !== 'rejected');
      let h = '<p>Chaque test attaque le vrai moteur, sur une copie. Le dossier d’origine ne change pas.</p><div class="trpick"><label>Preuve visée<select id="trtarget"><option value="">Choix automatique</option>' + opts.map(c => '<option value="' + esc(c.evidence_id) + '"' + (c.evidence_id === target ? ' selected' : '') + '>' + esc(c.text) + '</option>').join('') + '</select></label></div><div class="trlab">' + Object.entries(tests).map(([k, v]) => '<button type="button" data-trlab="' + k + '" aria-pressed="' + (k === test) + '"' + (busy ? ' disabled' : '') + '>' + esc(v) + '</button>').join('') + '</div>';
      if (busy) return h + '<p class="note" role="status">Test en cours…</p>';
      if (!result) return h;
      if (result.error) return h + '<div class="notice" role="status">' + esc(result.error) + '</div>';
      const s = x => '<b>' + x.title + (x.amount != null ? ', ' + eNum(x.amount) : '') + '</b><br>' + x.evidences + ' preuves' + (x.rejected ? ', ' + x.rejected + ' rejetée' + (x.rejected > 1 ? 's' : '') : '') + '<br>Complétude ' + x.completeness_pct + ' %';
      return h + '<p style="margin-top:18px" role="status"><span class="codebadge ' + (result.safe ? 'ok' : 'err') + '">' + esc(result.verdict) + '</span> ' + esc(result.injected) + '</p><div class="baft"><div><small>Avant</small><br>' + s(result.before) + '</div><div><small>Après</small><br>' + s(result.after) + '</div></div>' + (result.reasons.length ? '<h3 style="margin:16px 0 6px">Pourquoi</h3><ul>' + result.reasons.map(r => '<li>' + esc(r) + '</li>').join('') + '</ul>' : '<p class="note">Cette donnée n’entre pas dans la décision de ce dossier.</p>');
    },
  };
  function draw() {
    el('trtabs').innerHTML = Object.entries(TABS3).map(([k, v]) => '<button type="button" role="tab" data-trtab="' + k + '" aria-selected="' + (k === pane) + '" aria-pressed="' + (k === pane) + '">' + v + '</button>').join('');
    el('trout').innerHTML = T ? PANES3[pane]() : '<div class="notice">Les détails de l’analyse sont momentanément indisponibles. Veuillez réessayer.</div>';
    mark();
  }
  function mark() {                            // signale sur le tableau les preuves insuffisantes
    document.querySelectorAll('#tags .tg').forEach(b => { const c = T && T.cards.find(x => x.evidence_id === b.dataset.k); b.classList.toggle('insufficient', !!c && c.status === 'insufficient'); b.title = c ? 'Voir l’origine de cette preuve' : ''; });
  }
  async function load(i) {
    const mine = ++turn;
    W = null;
    if (T && T.claim_id !== K[i].id) { T = null; result = null; test = null; target = ''; }
    try { const t = await call('/claims/' + encodeURIComponent(K[i].id) + '/trace'); if (mine === turn) T = t; } catch { if (mine === turn) T = null; }
    if (mine === turn) { draw(); if (pane === 'cf') whatIf(); }
  }
  async function whatIf() {
    const i = cur, id = K[i].id; if (!T || W) return;
    let w; try { w = await call('/claims/' + encodeURIComponent(id) + '/what-if'); } catch (err) { w = { error: err.message }; }
    if (cur === i && K[cur].id === id) { W = w; if (pane === 'cf') draw(); }
  }

  const render0 = render; render = function (i) { render0(i); load(i); };
  const board0 = drawBoard; drawBoard = function () { board0(); mark(); };
  document.addEventListener('click', async e => {
    const q = e.target.closest('[data-trq]');
    if (q) { const v = q.dataset.trq; F.status = v && v !== 'used' ? v : ''; F.used = v === 'used' ? 'true' : ''; draw(); const b = document.querySelector('[data-trq="' + v + '"]'); if (b) b.focus(); return; }
    const t = e.target.closest('#board [data-k],[data-tr],[data-trtab],[data-trlab],#trdx');
    if (e.target === el('trdlg') || (t && t.id === 'trdx')) return el('trdlg').close();
    if (!t) return;
    const d = t.dataset;
    if (d.tr) open(d.tr);
    else if (d.trtab) { pane = d.trtab; draw(); if (pane === 'cf') whatIf(); document.querySelector('[data-trtab="' + pane + '"]').focus(); }
    else if (d.trlab && T) {
      const i = cur; test = d.trlab; busy = true; draw();
      try { result = await call('/claims/' + encodeURIComponent(K[i].id) + '/evidence-lab/' + test, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ evidence_id: target || null }) }); }
      catch (err) { result = { error: err.message }; }
      busy = false; if (cur !== i) result = null; draw();
    } else if (d.k) open(d.k);
  });
  el('trsec').addEventListener('click', async e => { const b = e.target.closest('#cfcopy'); if (!b) return; try { await navigator.clipboard.writeText(el('cfmsg').textContent); b.textContent = 'Message copié'; } catch { b.textContent = 'Copie impossible : sélectionnez le texte'; } });
  el('trsec').addEventListener('change', e => {
    if (e.target.dataset.trf) { const k = e.target.dataset.trf; F[k] = e.target.value; draw(); document.querySelector('[data-trf="' + k + '"]').focus(); }
    if (e.target.id === 'trtarget') target = e.target.value;
  });

  // Page Évaluation : jeu synthétique
  async function evaluation() {
    const m = (await call('/metrics')).synthetic, host = el('ep-res');
    if (!m || !host) return;
    const swap = (from, to) => document.querySelectorAll('#v-evaluation p').forEach(p => { if (p.textContent.trim() === from) p.textContent = to; });
    swap('Cas indépendants testés', 'Dossiers de test séparés'); swap('Résultats attendus, non mesurés ici.', 'Mesurés par le backend.'); swap('Réel × prédit · effectifs à mesurer', 'En ligne : attendu. En colonne : obtenu.');
    const ci = x => x ? ', intervalle à 95 % : de ' + x[0].toLocaleString('fr-FR') + ' à ' + x[1].toLocaleString('fr-FR') + ' %' : '', row = (a, b) => '<tr><td>' + a + '</td><td><b>' + b + '</b></td></tr>';
    host.insertAdjacentHTML('beforeend', '<div class="card" id="syncard"><h3>Jeu de test séparé : ' + m.cases + ' dossiers</h3><p>Écrit après le gel des règles, par la même équipe. Les quatre cas officiels n’en font pas partie.</p><div class="tablewrap"><table>' + row('Décisions justes', m.decision_correct + ' sur ' + m.cases + ci(m.decision_ci95)) + row('Routes justes', m.routing_correct + ' sur ' + m.cases + ci(m.routing_ci95)) + row('Erreurs graves : décision automatique à tort', m.serious_errors) + row('Décisions invalides acceptées', m.invalid_decisions_accepted + ' sur ' + m.invalid_decisions_tested + ' essais') + row('Cas officiels', esc(m.official_correct)) + row('Règles figées avant la mesure', m.rules_frozen ? 'Oui' : m.rules_note ? esc(m.rules_note) : 'Non, modifiées depuis') + '</table></div>' + (m.errors.length ? '<details class="more"><summary>Voir les ' + m.errors.length + ' erreurs</summary><div class="tablewrap"><table><tr><th>Dossier</th><th>Attendu</th><th>Obtenu</th></tr>' + m.errors.map(x => '<tr><td>' + esc(x.case) + (x.serious ? ' <span class="codebadge err">grave</span>' : '') + '</td><td>' + esc(x.expected) + '</td><td>' + esc(x.got) + '</td></tr>').join('') + '</table></div></details>' : '') + '</div>');
  }
  async function evaluation2() {
    const m = await call('/metrics'), host = el('ep-res'); if (!host) return;
    const pct = x => Math.round(x * 100) + ' %', row = c => '<tr>' + c.map((x, i) => '<td>' + (i ? '<b>' + x + '</b>' : x) + '</td>').join('') + '</tr>', head = c => '<tr>' + c.map(x => '<th>' + x + '</th>').join('') + '</tr>';
    let h = '';
    const v = m.vision;
    if (v && !v.essai_rapide) h += '<div class="card" style="margin-top:18px"><h3>Vision : ' + v.test_photos + ' vraies photos de test</h3><p>Modèle YOLO entraîné sur VehiDE. Ces photos n’ont jamais servi à l’entraînement.</p><div class="tablewrap"><table>' + row(['mAP50', pct(v.map50)]) + row(['mAP50-95', pct(v.map50_95)]) + row(['Précision', pct(v.precision)]) + row(['Rappel', pct(v.recall)]) + (m.vision_seuil ? row(['Photos abîmées repérées, au seuil choisi', m.vision_seuil.test_dommage_trouve_pct.toLocaleString('fr-FR') + ' %']) + row(['Fausses alertes sur des zones saines', m.vision_seuil.test_fausses_alertes_pct.toLocaleString('fr-FR') + ' %']) : '') + '</table></div></div>';
    if (m.ablation) h += '<div class="card" style="margin-top:18px"><h3>Ce que chaque partie apporte</h3><p>On retire une partie à la fois. Une erreur grave est une décision automatique prise là où il fallait un humain.</p><div class="tablewrap"><table>' + head(['Version', 'Décisions justes', 'Erreurs graves']) + Object.entries(m.ablation.resultats).map(([k, x]) => row([esc(k), x.decision + ' sur ' + m.ablation.dossiers, x.graves])).join('') + '</table></div></div>';
    host.insertAdjacentHTML('beforeend', h);
  }
  call('/evidence-lab').then(t => { tests = t; draw(); }).catch(() => {});
  evaluation().then(evaluation2).catch(() => {});
  draw(); load(cur);
})();
