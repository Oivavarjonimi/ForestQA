// The Cloud Edition loopback bridge only accepts these same-origin requests.
function forestRequest(url, options = {}) {
  return fetch(url, {...options, headers: {'X-ForestQA': '1'}});
}

const approveButton = document.querySelector('#approve');
const confirmation = document.querySelector('#confirmation');
let comparisonPassed = false;

function showMainVerification(verification) {
  const state = verification?.status || 'NOT_RUN';
  const badge = document.querySelector('#oracle-status');
  badge.textContent = state;
  badge.className = 'check-status ' + (state === 'PASS' ? 'PASS' : 'FAIL');
  const messages = {
    PASS: 'Molemmat ERP-versiot vastaavat hyväksyttyjä odotusarvoja.',
    FAIL: 'Tulos poikkeaa odotuksesta tai lähtötiedoille ei ole sopivaa odotusarvoa. Hyväksyntä estetty.',
    UNAVAILABLE: 'Odotusarvoja ei voitu tarkistaa. Hyväksyntä estetty.',
    NOT_RUN: 'Riippumatonta tarkistusta ei suoritettu. Hyväksyntä estetty.'
  };
  document.querySelector('#oracle-note').textContent = messages[state] || messages.NOT_RUN;
}

async function loadHistory() {
  const status = document.querySelector('#history-status');
  const refresh = document.querySelector('#refresh-history');
  refresh.disabled = true;
  try {
    const response = await forestRequest('/api/audit-history', {cache: 'no-store'});
    if (!response.ok) throw Error('History unavailable');
    const events = await response.json();
    const list = document.querySelector('#audit-events');
    list.replaceChildren();
    for (const event of events) {
      const row = document.createElement('li');
      row.className = 'audit-event';
      row.dataset.eventId = event.event_id;
      row.id = "audit-" + event.event_id;
      const tone = ['FAILED', 'REJECTED', 'PASSED', 'APPROVED'].includes(event.status)
        ? event.status.toLowerCase() : '';
      const dot = document.createElement('span');
      dot.className = 'event-dot ' + tone;
      dot.setAttribute('aria-hidden', 'true');
      const detail = document.createElement('div');
      const title = document.createElement('p');
      title.className = 'event-title';
      title.textContent = event.event_type;
      const subtitle = document.createElement('p');
      subtitle.className = 'event-detail';
      const requirements = event.requirement_ids.join(', ');
      const findings = event.findings.map(finding => finding.message).join(' · ');
      subtitle.textContent = [requirements, findings].filter(Boolean).join(' · ');
      detail.append(title, subtitle);
      const side = document.createElement('div');
      side.className = 'event-side';
      const time = document.createElement('time');
      time.dateTime = event.timestamp_utc;
      time.textContent = event.timestamp_utc.slice(0, 10) + ' · '
        + event.timestamp_utc.slice(11, 19) + ' UTC';
      const badge = document.createElement('span');
      badge.className = 'badge ' + tone;
      badge.textContent = event.status;
      side.append(time, badge);
      row.append(dot, detail, side);
      list.append(row);
    }
    status.textContent = events.length ? '' : 'Ei vielä tallennettuja tapahtumia.';
  } catch (error) {
    status.textContent = 'Audit-lokin päivitys epäonnistui. Näkyvät tiedot voivat olla vanhentuneita.';
  } finally {
    refresh.disabled = false;
  }
}

approveButton.addEventListener('click', async () => {
  approveButton.disabled = true;
  confirmation.textContent = 'Tarkistetaan hyväksyntä palvelimella…';
  try {
    const response = await forestRequest('/api/approve', {method: 'POST'});
    const result = await response.json();
    if (result.verification) showMainVerification(result.verification);
    if (response.ok && result.approved) {
      confirmation.textContent = 'Vertailu hyväksytty (vain demo). Audit-tapahtuma tallennettu.';
    } else {
      comparisonPassed = false;
      confirmation.textContent = 'Hyväksyntä hylätty: ' +
        (result.error || result.findings?.map(item => item.message).join(' · ') || 'Tarkistus epäonnistui.');
    }
  } catch (error) {
    confirmation.textContent = 'Hyväksyntää ei voitu vahvistaa. Tarkista audit-loki ennen uutta yritystä.';
  } finally {
    await loadHistory();
    approveButton.disabled = !comparisonPassed;
  }
});

document.querySelector('#refresh-history').addEventListener('click', loadHistory);

(async () => {
  try {
    const response = await forestRequest('/api/verification', {cache: 'no-store'});
    if (!response.ok) throw Error('API error');
    const result = await response.json();
    const data = result.comparison;
    showMainVerification(result.verification);
    for (const record of data) {
      const row = document.createElement('tr');
      for (const key of ['id', 'name', 'legacy', 'modern', 'delta', 'status']) {
        const cell = document.createElement('td');
        cell.textContent = record[key];
        if (key === 'status') cell.className = record[key];
        row.append(cell);
      }
      document.querySelector('#rows').append(row);
    }
    const count = data.filter(record => record.status === 'FAIL').length;
    document.querySelector('#summary').textContent = count + ' poikkeamaa / ' + data.length + ' metsäkuviota';
    comparisonPassed = count === 0 && data.length > 0 && result.approval_allowed === true && result.verification?.status === 'PASS';
    approveButton.disabled = !comparisonPassed;
  } catch (error) {
    document.querySelector('#summary').textContent = 'Vertailu epäonnistui';
    showMainVerification(null);
  } finally {
    await loadHistory();
  }
})();


// Developer scenarios are server-owned and never replace the main comparison.
(() => {
  const panel = document.querySelector('#developer-panel');
  const select = document.querySelector('#developer-scenario');
  const runButton = document.querySelector('#developer-run');
  const approve = document.querySelector('#developer-approve');
  const status = document.querySelector('#developer-status');
  const resultPanel = document.querySelector('#developer-result');
  const eventPanel = document.querySelector('#developer-event');
  let scenarios = [];
  let busy = false;

  function setBusy(value) {
    busy = value;
    select.disabled = value || !scenarios.length;
    runButton.disabled = value || !scenarios.length;
    approve.disabled = value || !scenarios.length;
    panel.setAttribute('aria-busy', String(value));
  }

  function tableRows(target, rows, columns) {
    target.replaceChildren();
    for (const record of rows) {
      const row = document.createElement('tr');
      for (const key of columns) {
        const cell = document.createElement('td');
        cell.textContent = record[key] === '' ? '— (puuttuu)' : record[key];
        if (key === 'status' && ['PASS', 'FAIL'].includes(record[key])) cell.className = record[key];
        row.append(cell);
      }
      target.append(row);
    }
  }

  function clearResult() {
    resultPanel.hidden = true;
    eventPanel.hidden = true;
    document.querySelector('#developer-event-id').textContent = '';
    document.querySelector('#developer-event-hash').textContent = '';
  }

  function showScenario() {
    const scenario = scenarios.find(item => item.id === select.value);
    if (!scenario) return;
    clearResult();
    status.textContent = 'Valmis kokeiltavaksi. Valitse tarkistus tai palvelinhyväksyntä.';
    document.querySelector('#developer-description').textContent = scenario.description;
    tableRows(document.querySelector('#developer-inputs'), scenario.inputs, ['id', 'name', 'area', 'protected', 'density']);
    document.querySelector('#developer-expected-decision').textContent =
      'Odotettu hyväksyntä: ' + (scenario.expected.approval ? 'hyväksytään' : 'hylätään');
    document.querySelector('#developer-reason').textContent = scenario.expected.reason;
    document.querySelector('#developer-source').textContent = 'Peruste: ' + scenario.source;
    const values = document.querySelector('#developer-expected-values');
    values.replaceChildren();
    for (const expected of scenario.expected.values) {
      const item = document.createElement('li');
      item.textContent = expected.id + ' = ' + expected.value + ' m³';
      values.append(item);
    }
  }

  async function loadScenarios() {
    if (busy || scenarios.length) return;
    setBusy(true);
    status.textContent = 'Ladataan skenaarioita…';
    try {
      const response = await forestRequest('/api/developer/scenarios', {cache: 'no-store'});
      if (!response.ok) throw Error('Skenaarioiden lataus epäonnistui. Sulje paneeli ja avaa se uudelleen.');
      scenarios = await response.json();
      select.replaceChildren();
      for (const scenario of scenarios) {
        const option = document.createElement('option');
        option.value = scenario.id;
        option.textContent = scenario.title;
        select.append(option);
      }
      showScenario();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      setBusy(false);
    }
  }

  async function execute(action) {
    if (busy || !scenarios.length) return;
    const scenarioId = select.value;
    setBusy(true);
    clearResult();
    status.textContent = 'Palvelin tarkistaa aineiston ja tallentaa tapahtuman…';
    try {
      const response = await forestRequest('/api/developer/' + encodeURIComponent(scenarioId) + '/' + action, {method: 'POST'});
      const result = await response.json();
      if (!result.event) throw Error(result.error || 'Suoritusta ei voitu vahvistaa. Tarkista audit-loki.');
      if (result.scenario_id !== scenarioId) throw Error('Vastaus ei vastaa valittua testitapausta. Tarkista audit-loki.');
      const event = result.event;
      document.querySelector('#developer-outcome').textContent = result.status;
      document.querySelector('#developer-outcome').className =
        ['APPROVED', 'PASSED'].includes(result.status) ? 'PASS' : 'FAIL';
      document.querySelector('#developer-http').textContent = 'HTTP ' + response.status;
      const erpPassed = result.comparison.length > 0 && result.comparison.every(row => row.status === 'PASS');
      const erpStatus = document.querySelector('#developer-erp-status');
      erpStatus.textContent = result.comparison.length ? (erpPassed ? 'PASS' : 'FAIL') : 'NOT_RUN';
      erpStatus.className = erpPassed ? 'PASS' : 'FAIL';
      const oracleStatus = document.querySelector('#developer-oracle-status');
      oracleStatus.textContent = result.verification?.status || 'NOT_RUN';
      oracleStatus.className = oracleStatus.textContent === 'PASS' ? 'PASS' : 'FAIL';
      const oracleRows = (result.verification?.rows || []).map(row => ({
        id: row.id, expected: row.expected ?? '—',
        legacy: (row.legacy ?? '—') + ' (' + row.legacy_status + ')',
        modern: (row.modern ?? '—') + ' (' + row.modern_status + ')', status: row.status
      }));
      tableRows(document.querySelector('#developer-oracle-rows'), oracleRows, ['id', 'expected', 'legacy', 'modern', 'status']);
      document.querySelector('#developer-oracle-table').hidden = !oracleRows.length;
      const findings = document.querySelector('#developer-findings');
      findings.replaceChildren();
      for (const finding of event.findings) {
        const item = document.createElement('li');
        item.textContent = finding.message;
        findings.append(item);
      }
      tableRows(document.querySelector('#developer-result-rows'), result.comparison, ['id', 'legacy', 'modern', 'delta', 'status']);
      document.querySelector('#developer-result-table').hidden = !result.comparison.length;
      document.querySelector('#developer-event-type').textContent = event.event_type;
      const time = document.querySelector('#developer-event-time');
      time.dateTime = event.timestamp_utc;
      time.textContent = event.timestamp_utc.replace('T', ' ').replace('Z', ' UTC');
      document.querySelector('#developer-event-id').textContent = event.event_id;
      document.querySelector('#developer-event-hash').textContent = event.dataset_hash;
      document.querySelector('#developer-event-link').href = '#audit-' + event.event_id;
      resultPanel.hidden = false;
      eventPanel.hidden = false;
      status.textContent = 'Ajo valmis. Palvelimen tulos ja tallennettu tapahtuma näkyvät alla.';
    } catch (error) {
      status.textContent = 'Suoritusta ei voitu vahvistaa: ' + error.message + ' Tarkista audit-loki ennen uutta yritystä.';
    } finally {
      await loadHistory();
      setBusy(false);
    }
  }

  panel.addEventListener('toggle', () => { if (panel.open) loadScenarios(); });
  document.querySelector('nav a[href="#developer"]').addEventListener('click', () => { panel.open = true; });
  select.addEventListener('change', showScenario);
  runButton.addEventListener('click', () => execute('audit'));
  approve.addEventListener('click', () => execute('approve'));
})();
