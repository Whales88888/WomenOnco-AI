const API = "/api/v1";
let currentPatients = [];
let selectedPatientId = null;
let currentRole = "doctor";

async function fetchJson(url, options = {}) {
  const headers = { ...(options.headers || {}), "X-Clinical-Role": currentRole };
  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`HTTP ${res.status}: ${errText}`);
  }
  return res.json();
}

function esc(str) {
  return String(str ?? "").replace(/[&<>"']/g, s => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[s]));
}

async function init() {
  document.querySelectorAll(".tab").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });

  document.getElementById("roleSelect").addEventListener("change", e => {
    currentRole = e.target.value;
    loadAllTiersForPatient();
  });
  document.getElementById("cancerFilter").addEventListener("change", loadPatients);
  document.getElementById("patientSelect").addEventListener("change", e => {
    selectedPatientId = Number(e.target.value);
    loadAllTiersForPatient();
  });

  document.getElementById("btnAddPatient").addEventListener("click", () => document.getElementById("modalPatient").showModal());
  document.getElementById("btnAddBiomarker").addEventListener("click", () => document.getElementById("modalBiomarker").showModal());

  document.getElementById("formPatient").addEventListener("submit", async e => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const symptoms = String(fd.get("symptoms") || "").split(",").map(s => s.trim()).filter(Boolean);
    try {
      const created = await fetchJson(`${API}/foundation/patients`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          patient_code: fd.get("patient_code"),
          full_name: fd.get("full_name"),
          age: Number(fd.get("age")),
          cancer_type: fd.get("cancer_type"),
          symptoms,
        }),
      });
      document.getElementById("modalPatient").close();
      e.target.reset();
      await loadCohortSummary();
      await loadPatients();
      selectedPatientId = created.id;
      document.getElementById("patientSelect").value = String(created.id);
      await loadAllTiersForPatient();
    } catch (err) {
      alert(`Cannot create patient: ${err.message}`);
    }
  });

  document.getElementById("formBiomarker").addEventListener("submit", async e => {
    e.preventDefault();
    if (!selectedPatientId) return;
    const fd = new FormData(e.target);
    const ctdna = fd.get("ctdna_vaf_pct");
    try {
      await fetchJson(`${API}/foundation/patients/${selectedPatientId}/biomarkers`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          event_date: fd.get("event_date"),
          er_status: fd.get("er_status") || null,
          her2_status: fd.get("her2_status") || null,
          ctdna_vaf_pct: ctdna ? Number(ctdna) : null,
          pik3ca_mut: fd.get("pik3ca_mut") === "on",
          esr1_mut: fd.get("esr1_mut") === "on",
        }),
      });
      document.getElementById("modalBiomarker").close();
      e.target.reset();
      await loadAllTiersForPatient();
    } catch (err) {
      alert(`Cannot save biomarker: ${err.message}`);
    }
  });

  await loadCohortSummary();
  await loadPatients();
}

async function loadCohortSummary() {
  const summary = await fetchJson(`${API}/foundation/cohort/summary`);
  document.getElementById("kpiTotal").textContent = summary.total_patients;
  document.getElementById("kpiHighRisk").textContent = summary.high_risk_screenings;
  document.getElementById("kpiActiveTx").textContent = summary.active_treatments;
}

async function loadPatients() {
  const ct = document.getElementById("cancerFilter").value;
  const url = ct ? `${API}/foundation/patients?cancer_type=${ct}` : `${API}/foundation/patients`;
  currentPatients = await fetchJson(url);

  const sel = document.getElementById("patientSelect");
  sel.innerHTML = currentPatients.map(p =>
    `<option value="${p.id}">${esc(p.patient_code)} — ${esc(p.full_name)} (${esc(p.cancer_type)})</option>`
  ).join("");

  if (currentPatients.length > 0) {
    selectedPatientId = currentPatients[0].id;
    sel.value = String(selectedPatientId);
    await loadAllTiersForPatient();
  }
}

async function loadAllTiersForPatient() {
  if (!selectedPatientId) return;
  const p = currentPatients.find(x => x.id === selectedPatientId);
  document.getElementById("kpiSelected").textContent = p ? `${p.patient_code} (${p.latest_stage || "Screening"})` : "-";

  await Promise.all([
    renderTier1(selectedPatientId),
    renderTier2(selectedPatientId),
    renderTier3(selectedPatientId),
    renderTier4(selectedPatientId),
    renderTier5(selectedPatientId),
    renderTier6(selectedPatientId),
  ]);
}

async function renderTier1(id) {
  const [detail, timeline, kb] = await Promise.all([
    fetchJson(`${API}/foundation/patients/${id}`),
    fetchJson(`${API}/foundation/patients/${id}/timeline`),
    fetchJson(`${API}/foundation/knowledge-base`),
  ]);

  const guideline = kb.find(g => g.cancer_type === detail.cancer_type);

  document.getElementById("tier1").innerHTML = `
    <div class="grid-2">
      <div class="card">
        <h2>Patient Foundation Record — ${esc(detail.full_name)}</h2>
        <p><span class="badge">${esc(detail.cancer_type.toUpperCase())}</span> Age ${detail.age} · BMI ${detail.bmi} · ${esc(detail.ethnicity)}</p>
        <p><strong>Symptoms:</strong> ${esc((detail.symptoms || []).join(", ") || "None")}</p>
        <p><strong>Reproductive History:</strong> ${esc(JSON.stringify(detail.menstrual_reproductive_history))}</p>
        <p><strong>Family History:</strong> ${esc(JSON.stringify(detail.family_history))}</p>
      </div>
      <div class="card">
        <h2>Cancer Knowledge Base — ${esc(guideline?.display_name || detail.cancer_type)}</h2>
        <p>${esc(guideline?.epidemiology_note || "")}</p>
        <p><strong>Gold Standard:</strong> ${esc(guideline?.diagnostic_gold_standard || "")}</p>
        <ul>${(guideline?.who_guideline_highlights || []).map(h => `<li>${esc(h)}</li>`).join("")}</ul>
      </div>
    </div>
    <div class="card">
      <h2>Unified Longitudinal Patient Timeline (${timeline.total_events} events)</h2>
      ${timeline.events.map(ev => `
        <div class="timeline-item ${esc(ev.severity)}">
          <div><strong>${esc(ev.event_date)}</strong> · <span class="badge ${esc(ev.severity)}">${esc(ev.domain)}</span> · <strong>${esc(ev.title)}</strong></div>
          <div>${esc(ev.summary)}</div>
        </div>
      `).join("")}
    </div>
  `;
}

async function renderTier2(id) {
  const [ed, dx, st, tx, alerts] = await Promise.all([
    fetchJson(`${API}/clinical-ai/patients/${id}/early-detection`),
    fetchJson(`${API}/clinical-ai/patients/${id}/diagnosis-support`),
    fetchJson(`${API}/clinical-ai/patients/${id}/staging-support`),
    fetchJson(`${API}/clinical-ai/patients/${id}/treatment-management`),
    fetchJson(`${API}/clinical-ai/alerts/cohort`),
  ]);

  document.getElementById("tier2").innerHTML = `
    <div class="card">
      <h2>Hospital Safety-Net: Live Cohort Alerts (${alerts.total_alerts} active · ${alerts.critical_count} critical)</h2>
      <ul>${alerts.alerts.slice(0, 6).map(a => `<li><span class="badge ${esc(a.severity)}">${esc(a.severity)}</span> <strong>${esc(a.patient_code)} (${esc(a.category)}):</strong> ${esc(a.message)}</li>`).join("") || "<li>No active safety-net alerts.</li>"}</ul>
    </div>
    <div class="grid-2">
      <div class="card">
        <h2>2.1 Early Detection &amp; Screening Triage</h2>
        <p>Risk Tier: <span class="badge ${esc(ed.risk_tier)}">${esc(ed.risk_tier)} (${Math.round(ed.risk_score * 100)}%)</span>
        ${ed.screening_gap_detected ? '<span class="badge critical">Follow-up Gap Detected</span>' : ""}</p>
        <ul>${ed.key_findings.map(f => `<li>${esc(f)}</li>`).join("")}</ul>
        <h3>Recommended Next Steps</h3>
        <ul>${ed.recommended_next_steps.map(s => `<li>${esc(s)}</li>`).join("")}</ul>
      </div>
      <div class="card">
        <h2>2.2 Diagnosis Support (Multi-Modal)</h2>
        <p><strong>Impression:</strong> ${esc(dx.suspected_diagnosis)} (${esc(dx.molecular_subtype_impression)})</p>
        <p>Confidence: <strong>${Math.round(dx.diagnostic_confidence * 100)}%</strong> · Biopsy Confirmed: <strong>${dx.biopsy_confirmed ? "Yes" : "No"}</strong></p>
        <ul>${Object.entries(dx.synthesized_evidence).flatMap(([k, arr]) => arr.map(v => `<li><strong>${esc(k)}:</strong> ${esc(v)}</li>`)).join("")}</ul>
        <p class="disclaimer">${esc(dx.disclaimer)}</p>
      </div>
      <div class="card">
        <h2>2.3 Staging Support (${esc(st.staging_system)})</h2>
        <p><strong>Overall Stage:</strong> <span class="badge warning">${esc(st.overall_stage)}</span></p>
        <p>${st.computed_tnm ? `TNM: ${esc(st.computed_tnm)}` : `FIGO: ${esc(st.computed_figo || "-")}`}</p>
        <ul>${st.rationale.map(r => `<li>${esc(r)}</li>`).join("")}</ul>
      </div>
      <div class="card">
        <h2>2.4 Treatment Management Options</h2>
        <p>Subtype: <strong>${esc(tx.molecular_subtype)}</strong> · Stage: <strong>${esc(tx.stage)}</strong></p>
        <ul>${tx.recommended_options.map(o => `<li><span class="badge">${esc(o.priority)}</span> <strong>${esc(o.modality)}:</strong> ${esc(o.regimen)} <em>(${esc(o.intent)})</em></li>`).join("")}</ul>
      </div>
    </div>
  `;
}

async function renderTier3(id) {
  const [prof, trials] = await Promise.all([
    fetchJson(`${API}/precision/patients/${id}/profile`),
    fetchJson(`${API}/precision/patients/${id}/clinical-trials`),
  ]);

  document.getElementById("tier3").innerHTML = `
    <div class="card">
      <h2>Personalized Patient Cancer Profile — ${esc(prof.patient_code)}</h2>
      <p><strong>Subtype:</strong> ${esc(prof.molecular_subtype)} · <strong>Stage:</strong> ${esc(prof.stage)} · <strong>Tumor Burden Index:</strong> ${prof.tumor_burden_index}/10</p>
      <p><strong>Genomic Drivers:</strong> ${prof.genomic_drivers.map(d => `<span class="badge">${esc(d)}</span>`).join(" ")}</p>
      <p><strong>Actionable Biomarkers:</strong> ${prof.actionable_biomarkers.map(b => `<span class="badge info">${esc(b)}</span>`).join(" ")}</p>
    </div>
    <div class="card">
      <h2>Predicted Drug / Regimen Response (Decision Support)</h2>
      ${prof.drug_predictions.map(d => `
        <div class="bar-row">
          <div class="bar-head">
            <span><strong>${esc(d.regimen_name)}</strong> <span class="badge">${esc(d.match_tier)}</span></span>
            <strong>${d.predicted_response_pct}%</strong>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${d.predicted_response_pct}%"></div></div>
          <div style="font-size:0.8rem; color:var(--muted)">
            ${d.positive_drivers.length ? `+ ${esc(d.positive_drivers.join("; "))}` : ""}
            ${d.negative_drivers.length ? ` | - ${esc(d.negative_drivers.join("; "))}` : ""}
          </div>
        </div>
      `).join("")}
      <p class="disclaimer">${esc(prof.disclaimer)}</p>
    </div>
    <div class="card">
      <h2>2026–2027 Precision Clinical Trial &amp; Access Matcher (${trials.matched_trials_count} matches)</h2>
      <div class="grid-2">
        ${trials.trials.map(t => `
          <div class="card" style="margin-bottom:0; background:var(--surface-2)">
            <div><span class="badge ${t.eligibility_status === "High Match" ? "info" : "warning"}">${esc(t.eligibility_status)} (${Math.round(t.match_score * 100)}%)</span> <strong>${esc(t.trial_id)}</strong></div>
            <h3 style="margin:0.4rem 0">${esc(t.title)}</h3>
            <p style="font-size:0.83rem"><strong>Mechanism:</strong> ${esc(t.target_mechanism)} · <em>${esc(t.phase)}</em></p>
            <p style="font-size:0.83rem; color:var(--accent-2)"><strong>Patient Benefit:</strong> ${esc(t.patient_benefit)}</p>
          </div>
        `).join("") || "<p>No precision trial match recorded for current panel.</p>"}
      </div>
    </div>
  `;
}

async function renderTier4(id) {
  const [res, met, rec, evo] = await Promise.all([
    fetchJson(`${API}/evolution/patients/${id}/resistance`),
    fetchJson(`${API}/evolution/patients/${id}/metastasis`),
    fetchJson(`${API}/evolution/patients/${id}/recurrence`),
    fetchJson(`${API}/evolution/patients/${id}/tumor-evolution`),
  ]);

  document.getElementById("tier4").innerHTML = `
    <div class="grid-2">
      <div class="card">
        <h2>4.1 Treatment Resistance Predictor</h2>
        <p>Current/Last Regimen: <strong>${esc(res.current_or_last_regimen)}</strong></p>
        <p>Resistance Risk: <span class="badge ${esc(res.resistance_risk_tier)}">${esc(res.resistance_risk_tier)} (${Math.round(res.resistance_probability * 100)}%)</span></p>
        <ul>${res.suspected_mechanisms.map(m => `<li>${esc(m)}</li>`).join("")}</ul>
        <h3>Longitudinal Signals</h3>
        <ul>${res.longitudinal_signals.map(s => `<li>${esc(s)}</li>`).join("")}</ul>
      </div>
      <div class="card">
        <h2>4.2 Site-Specific Metastasis Risk</h2>
        <p>Overall Estimated Risk: <strong>${met.overall_metastatic_risk_pct}%</strong></p>
        ${met.organ_risks.map(o => `
          <div class="bar-row">
            <div class="bar-head"><span>${esc(o.organ)} <span class="badge ${esc(o.risk_level)}">${esc(o.risk_level)}</span></span><strong>${o.estimated_risk_pct}%</strong></div>
            <div class="bar-track"><div class="bar-fill" style="width:${o.estimated_risk_pct}%"></div></div>
          </div>
        `).join("")}
      </div>
      <div class="card">
        <h2>4.3 Longitudinal Recurrence Risk</h2>
        <p>Category: <span class="badge ${esc(rec.risk_category)}">${esc(rec.risk_category)}</span></p>
        <ul>${rec.horizons.map(h => `<li><strong>${h.horizon_years}-Year Recurrence Risk:</strong> ${h.estimated_recurrence_risk_pct}% (RFS: ${h.recurrence_free_survival_pct}%)</li>`).join("")}</ul>
        <p><strong>Drivers:</strong> ${esc(rec.historical_drivers.join(", "))}</p>
      </div>
      <div class="card">
        <h2>4.4 Tumor Evolution Model</h2>
        <p><strong>Escape Pathway:</strong> ${esc(evo.dominant_escape_pathway)}</p>
        ${evo.evolution_trajectory.map(n => `
          <div class="timeline-item">
            <strong>Step ${n.step}: ${esc(n.label)}</strong> — Dominant: <em>${esc(n.dominant_clone)}</em>
            <div style="font-size:0.82rem; color:var(--muted)">Pressure: ${esc(n.selective_pressure)} · Resistant Fraction: ${Math.round(n.estimated_resistance_fraction * 100)}%</div>
          </div>
        `).join("")}
      </div>
    </div>
  `;
}

function buildTrajectorySvg(scenarios, horizonWeeks) {
  const colors = ["#94a3b8", "#38bdf8", "#22c55e", "#f59e0b", "#a855f7", "#ec4899"];
  const w = 640, h = 210, pad = 32;
  const maxY = 200;
  const xScale = wk => pad + (wk / horizonWeeks) * (w - pad * 2);
  const yScale = pct => h - pad - (Math.min(pct, maxY) / maxY) * (h - pad * 2);

  const lines = scenarios.map((sc, idx) => {
    const pts = sc.trajectory.map(pt => `${xScale(pt.week).toFixed(1)},${yScale(pt.tumor_burden_pct_of_baseline).toFixed(1)}`).join(" ");
    return `<polyline fill="none" stroke="${colors[idx % colors.length]}" stroke-width="2.2" points="${pts}" />`;
  }).join("");

  return `
    <svg class="chart" viewBox="0 0 ${w} ${h}">
      <line x1="${pad}" y1="${yScale(100)}" x2="${w - pad}" y2="${yScale(100)}" stroke="#334155" stroke-dasharray="4" />
      <text x="${pad}" y="${yScale(100) - 4}" fill="#94a3b8" font-size="10">Baseline 100%</text>
      ${lines}
    </svg>
  `;
}

async function renderTier5(id) {
  const [sim, hyp, inv] = await Promise.all([
    fetchJson(`${API}/frontier/patients/${id}/simulate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ weeks: 24 }),
    }),
    fetchJson(`${API}/frontier/hypotheses`),
    fetchJson(`${API}/frontier/patients/${id}/future-inventions`),
  ]);

  const colors = ["#94a3b8", "#38bdf8", "#22c55e", "#f59e0b", "#a855f7", "#ec4899"];

  document.getElementById("tier5").innerHTML = `
    <div class="card">
      <h2>5.1 Digital Tumor Twin &amp; Treatment Simulation (24 Weeks)</h2>
      <p>
        Proliferation: <strong>${sim.twin_state.proliferation_rate_per_week}/wk</strong> ·
        Heterogeneity: <strong>${sim.twin_state.clonal_heterogeneity_index}</strong> ·
        Baseline Resistant Clone: <strong>${sim.twin_state.baseline_resistant_clone_pct}%</strong> ·
        Optimal Research Scenario: <span class="badge info">${esc(sim.optimal_research_scenario)}</span>
      </p>
      ${buildTrajectorySvg(sim.scenarios, sim.horizon_weeks)}
      <div style="display:flex; flex-wrap:wrap; gap:0.75rem; margin-top:0.75rem; font-size:0.82rem;">
        ${sim.scenarios.map((s, i) => `
          <span><strong style="color:${colors[i % colors.length]}">●</strong> ${esc(s.scenario_name)}: <strong>${s.week_end_tumor_burden_pct}%</strong> (${esc(s.predicted_recist_category)})</span>
        `).join("")}
      </div>
      <p class="disclaimer">${esc(sim.disclaimer)}</p>
    </div>
    <div class="card">
      <h2>5.2 AI Hypothesis Generator (Cohort Discovery: ${hyp.total_patients_analyzed} patients)</h2>
      <div class="grid-2">
        ${hyp.hypotheses.map(h => `
          <div class="card" style="margin-bottom:0; background:var(--surface-2)">
            <div><span class="badge ${esc(h.statistical_signal)}">${esc(h.statistical_signal)}</span> <strong>${esc(h.hypothesis_id)}</strong></div>
            <h3 style="margin:0.4rem 0">${esc(h.title)}</h3>
            <p style="font-size:0.85rem">${esc(h.pattern_description)} -> <strong>${esc(h.target_outcome)}</strong></p>
            <p style="font-size:0.82rem; color:var(--muted)">Support: ${h.cohort_support_count}/${h.cohort_total_evaluated} · Rate: ${h.outcome_rate_in_pattern_pct}% vs ${h.baseline_outcome_rate_pct}% baseline (Lift ${h.enrichment_lift}x)</p>
            <p style="font-size:0.82rem"><em>Validation: ${esc(h.suggested_validation_study)}</em></p>
          </div>
        `).join("")}
      </div>
      <p class="disclaimer">${esc(hyp.disclaimer)}</p>
    </div>
    <div class="card">
      <h2>5.3 Future IT/AI Inventions for Women (Beyond Current Standard Medicine)</h2>
      <div class="grid-2">
        ${inv.inventions.map(item => `
          <div class="card" style="margin-bottom:0; background:var(--surface-2)">
            <div><span class="badge warning">${esc(item.readiness_level)}</span> <span class="badge">${esc(item.category)}</span></div>
            <h3 style="margin:0.4rem 0">${esc(item.title)}</h3>
            <p style="font-size:0.84rem"><strong>Gap:</strong> ${esc(item.clinical_gap_addressed)}</p>
            <p style="font-size:0.84rem; color:var(--accent-2)"><strong>Patient Signal:</strong> ${esc(item.personalized_patient_output)}</p>
            <p style="font-size:0.82rem; color:var(--muted)"><strong>Impact for Women:</strong> ${esc(item.how_it_helps_women)}</p>
          </div>
        `).join("")}
      </div>
      <p class="disclaimer">${esc(inv.disclaimer)}</p>
    </div>
  `;
}

async function trainCohortMl() {
  try {
    const res = await fetchJson(`${API}/frontier/ml/train`, { method: "POST" });
    alert(`ML Risk Model trained on ${res.trained_samples} patients (Brier score: ${res.cohort_brier_score})`);
    await renderTier6(selectedPatientId);
  } catch (err) {
    alert(`ML train failed: ${err.message}`);
  }
}

async function handleCsvUpload(event) {
  const file = event.target.files?.[0];
  if (!file) return;
  try {
    const csv_text = await file.text();
    const res = await fetchJson(`${API}/foundation/patients/import-csv`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ csv_text }),
    });
    alert(`Imported ${res.imported_count} patients (skipped ${res.skipped_count}).`);
    await loadCohortSummary();
    await loadPatients();
  } catch (err) {
    alert(`CSV import failed: ${err.message}`);
  }
}

async function exportFhirBundle(id) {
  try {
    const bundle = await fetchJson(`${API}/interop/fhir/patients/${id}`);
    const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `womenonco-fhir-patient-${id}.json`;
    a.click();
    await renderTier6(id);
  } catch (err) {
    alert(`FHIR export failed: ${err.message}`);
  }
}

async function renderTier6(id) {
  const [comp, mlRisk] = await Promise.all([
    fetchJson(`${API}/companion/patients/${id}`),
    fetchJson(`${API}/frontier/ml/patients/${id}/risk`),
  ]);

  let auditHtml = `<p style="color:var(--muted)">Audit logs are restricted to Doctor / Researcher roles.</p>`;
  if (currentRole !== "patient") {
    try {
      const logs = await fetchJson(`${API}/audit/logs?limit=8`);
      auditHtml = logs.length
        ? `<table class="audit-table"><thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Resource</th><th>Details</th></tr></thead><tbody>` +
          logs.map(l => `<tr><td>${esc(l.timestamp.slice(0, 19))}</td><td>${esc(l.actor_username)} (${esc(l.actor_role)})</td><td><span class="badge">${esc(l.action)}</span></td><td>${esc(l.resource_type)}#${esc(l.resource_id)}</td><td>${esc(l.details)}</td></tr>`).join("") +
          `</tbody></table>`
        : `<p style="color:var(--muted)">No audit events recorded yet.</p>`;
    } catch {
      auditHtml = `<p style="color:var(--muted)">Unable to load audit logs.</p>`;
    }
  }

  document.getElementById("tier6").innerHTML = `
    <div class="grid-2">
      <div class="card">
        <h2>Patient-Facing Plain-Language Companion</h2>
        <p>${esc(comp.plain_language_summary_vi)}</p>
        <h3>Giải thích chỉ dấu sinh học dễ hiểu</h3>
        <ul>${comp.biomarker_explanations.map(b => `<li><strong>${esc(b.term)}:</strong> ${esc(b.meaning_vi)}</li>`).join("") || "<li>Chưa có xét nghiệm biomarker.</li>"}</ul>
        <h3>Câu hỏi gợi ý cho lần khám tới</h3>
        <ul>${comp.questions_for_next_doctor_visit.map(q => `<li>${esc(q)}</li>`).join("")}</ul>
      </div>
      <div class="card">
        <h2>WHO &lt;60-Day Care Cascade &amp; HL7 FHIR R4</h2>
        <p>
          Days from screen to treatment: <strong>${comp.who_60_day_cascade.days_from_screen_to_treatment ?? "N/A"}</strong> ·
          WHO &lt;60d Target: <span class="badge ${comp.who_60_day_cascade.who_60_day_target_met ? "info" : "warning"}">${comp.who_60_day_cascade.who_60_day_target_met === null ? "Pending" : (comp.who_60_day_cascade.who_60_day_target_met ? "Met" : "Delayed")}</span>
        </p>
        <ul>${comp.who_60_day_cascade.steps.map(s => `<li>${s.completed ? "✅" : "⏳"} ${esc(s.step)}</li>`).join("")}</ul>
        <div style="display:flex; gap:0.5rem; margin-top:0.85rem; flex-wrap:wrap;">
          <button class="btn-primary" onclick="exportFhirBundle(${id})">Export HL7 FHIR R4 Bundle</button>
          <button class="btn-outline" onclick="trainCohortMl()">Train Cohort ML Risk Model</button>
          <label class="btn-outline" style="margin:0; display:inline-block;">
            Import Cohort CSV
            <input type="file" accept=".csv" style="display:none" onchange="handleCsvUpload(event)" />
          </label>
        </div>
        <div style="margin-top:0.85rem; padding-top:0.75rem; border-top:1px solid var(--border);">
          <strong>Calibrated ML Progression Risk:</strong> <span class="badge warning">${Math.round(mlRisk.ml_progression_probability * 100)}%</span>
          <span style="font-size:0.8rem; color:var(--muted)">(Trained samples: ${mlRisk.model_trained_samples}, Brier: ${mlRisk.cohort_brier_score ?? "baseline"})</span>
        </div>
      </div>
    </div>
    <div class="card">
      <h2>Clinical Access &amp; Modification Audit Trail</h2>
      ${auditHtml}
    </div>
  `;
}

init().catch(err => console.error("Dashboard init failed:", err));
