const approveButton = document.querySelector('#approve');
const confirmation = document.querySelector('#confirmation');
let comparisonPassed = false;

async function loadHistory() {
  const status = document.querySelector('#history-status');
  const refresh = document.querySelector('#refresh-history');
  refresh.disabled = true;
  try {
    const response = await fetch('/api/audit-history', {cache: 'no-store'});
    if (!response.ok) throw Error('History unavailable');
    const events = await response.json();
    const list = document.querySelector('#audit-events');
    list.replaceChildren();
    for (const event of events) {
      const row = document.createElement('li');
      row.className = 'audit-event';
      row.dataset.eventId = event.event_id;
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
    const response = await fetch('/api/approve', {method: 'POST'});
    const result = await response.json();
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
    const response = await fetch('/api/audit', {cache: 'no-store'});
    if (!response.ok) throw Error('API error');
    const data = await response.json();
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
    comparisonPassed = count === 0 && data.length > 0;
    approveButton.disabled = !comparisonPassed;
  } catch (error) {
    document.querySelector('#summary').textContent = 'Vertailu epäonnistui';
  } finally {
    await loadHistory();
  }
})();
