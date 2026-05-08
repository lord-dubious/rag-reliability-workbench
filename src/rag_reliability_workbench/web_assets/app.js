const state = { activeRun: null };
const fmt = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });

async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

function metric(label, value) {
  return `<div class="metric"><span>${label}</span><b>${value}</b></div>`;
}

function runCard(run) {
  const active = run.id === state.activeRun ? ' active' : '';
  return `<div class="run${active}" data-run="${run.id}"><strong>${run.label}</strong><small>${run.retriever} · ${run.status} · ${run.regressions} regressions</small></div>`;
}

function answerCard(check) {
  const cls = check.supported ? '' : ' bad';
  return `<div class="card"><strong class="${cls}">${check.supported ? 'Supported' : 'Needs review'}</strong><small>${check.question_id}</small><p>${check.answer}</p><div class="bar"><i style="width:${Math.round(check.answer_score * 100)}%"></i></div><small>recall ${fmt.format(check.citation_recall)} · precision ${fmt.format(check.citation_precision)}</small></div>`;
}

function evidenceCard(row) {
  return `<div class="card"><strong>${row.chunk_id}</strong><small>rank ${row.rank} · score ${fmt.format(row.score)} · citation ${row.citation_used ? 'used' : 'missed'}</small></div>`;
}

async function load(preferred = null) {
  const [summary, runs] = await Promise.all([api('/api/summary'), api('/api/runs')]);
  const preferredExists = preferred && runs.some((run) => run.id === preferred);
  const activeExists = state.activeRun && runs.some((run) => run.id === state.activeRun);
  state.activeRun = preferredExists ? preferred : activeExists ? state.activeRun : runs[0]?.id;
  document.querySelector('#hero-title').textContent = `${summary.question_count} reliability questions across ${summary.document_count} portfolio docs`;
  document.querySelector('#hero-copy').textContent = `${summary.regression_count} regressions tracked with citation recall ${fmt.format(summary.average_citation_recall)}.`;
  document.querySelector('#score').textContent = fmt.format(summary.average_answer_score);
  document.querySelector('#metrics').innerHTML =
    metric('Documents', summary.document_count) +
    metric('Chunks', summary.chunk_count) +
    metric('Runs', summary.run_count) +
    metric('Regressions', summary.regression_count);
  document.querySelector('#runs').innerHTML = runs.map(runCard).join('');
  document.querySelectorAll('[data-run]').forEach((el) =>
    el.addEventListener('click', () => load(el.dataset.run)),
  );
  if (state.activeRun) {
    const detail = await api(`/api/runs/${state.activeRun}`);
    document.querySelector('#answers').innerHTML = detail.answer_checks.map(answerCard).join('');
    document.querySelector('#evidence').innerHTML = detail.retrieved_chunks.map(evidenceCard).join('');
  }
}

function initEvaluation() {
  const button = document.querySelector('#evaluate');
  const status = document.querySelector('#evaluate-status');
  const topK = document.querySelector('#top-k');
  button.addEventListener('click', async () => {
    status.textContent = 'Running deterministic retriever...';
    status.className = '';
    try {
      const now = Date.now();
      const detail = await api('/api/runs/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          id: `run_dashboard_${now}`,
          label: 'dashboard local evaluation',
          retriever: 'local_keyword_overlap_v2',
          top_k: Number(topK.value || 2),
          notes: 'Created from the browser dashboard using the local deterministic retriever.',
        }),
      });
      status.textContent = `Saved ${detail.run.status} run with ${detail.run.regressions} regressions.`;
      status.className = 'success';
      await load(detail.run.id);
    } catch (error) {
      status.textContent = error.message;
      status.className = 'error';
    }
  });
}

document.querySelector('#reset').addEventListener('click', async () => {
  await api('/api/demo/reset', { method: 'POST' });
  state.activeRun = null;
  await load();
});

initEvaluation();
load().catch((error) => {
  document.querySelector('#hero-title').textContent = 'Dashboard failed to load';
  document.querySelector('#hero-copy').textContent = error.message;
});