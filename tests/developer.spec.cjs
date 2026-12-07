const {test, expect} = require('@playwright/test');

async function openDeveloper(page, port = 8001) {
  await page.goto('http://127.0.0.1:' + port);
  await page.locator('#developer-toggle').click();
  await expect(page.getByLabel('Testiskenaario')).toBeEnabled();
}

async function run(page, action = 'audit') {
  await page.getByRole('button', {name: action === 'audit' ? 'Aja tarkistus' : 'Kokeile palvelinhyväksyntää', exact: true}).click();
  await expect(page.locator('#developer-event')).toBeVisible();
}

test('seeded failure and direct server rejection are visible on the fixed demo', async ({page}) => {
  await openDeveloper(page);
  await expect(page.locator('#developer-expected')).toContainText('1000');
  await run(page);
  await expect(page.locator('#developer-result')).toContainText('FAILED');
  await expect(page.locator('#developer-result-rows')).toContainText('200');
  await run(page, 'approve');
  await expect(page.locator('#developer-result')).toContainText('REJECTED');
  const eventId = await page.locator('#developer-event-id').textContent();
  await expect(page.locator('.audit-event[data-event-id="' + eventId + '"]')).toContainText('REJECTED');
  await expect(page.locator('#summary')).toHaveText('0 poikkeamaa / 3 metsäkuviota');
});

test('corrected scenario approves independently of the seeded main view', async ({page}) => {
  await openDeveloper(page, 8000);
  await page.getByLabel('Testiskenaario').selectOption('fixed');
  await run(page, 'approve');
  await expect(page.locator('#developer-result')).toContainText('APPROVED');
  await expect(page.locator('#summary')).toHaveText('2 poikkeamaa / 3 metsäkuviota');
});

for (const [scenario, finding] of [['missing-id', 'Missing ID'], ['duplicate-id', 'Duplicate ID'], ['nan', 'Non-finite numeric value']]) {
  test(scenario + ' shows validation and persists the rejected decision', async ({page}) => {
    await openDeveloper(page);
    await page.getByLabel('Testiskenaario').selectOption(scenario);
    await run(page);
    await expect(page.locator('#developer-result')).toContainText(finding);
    await expect(page.locator('#developer-result')).toContainText('422');
    await run(page, 'approve');
    await expect(page.locator('#developer-result')).toContainText('REJECTED');
    await expect(page.locator('#developer-result')).toContainText('409');
  });
}

test('Decimal example exposes independent expectation and exact actual result', async ({page}) => {
  await openDeveloper(page);
  await page.getByLabel('Testiskenaario').selectOption('decimal');
  await expect(page.locator('#developer-expected')).toContainText('0.6');
  await run(page);
  await expect(page.locator('#developer-result-rows')).toContainText('0.6');
  await expect(page.locator('#developer-result')).toContainText('PASSED');
});

test('scenario change clears stale results and mobile layout stays within the viewport', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await openDeveloper(page);
  await run(page);
  await page.getByLabel('Testiskenaario').selectOption('nan');
  await expect(page.locator('#developer-result')).toBeHidden();
  await expect(page.locator('#developer-inputs')).toContainText('NaN (float)');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('storage error clears stale event and does not report successful approval', async ({page}) => {
  await openDeveloper(page);
  await run(page);
  await page.route('**/api/developer/seeded/approve', route => route.fulfill({
    status: 503, contentType: 'application/json', body: JSON.stringify({approved: false, error: 'Audit storage unavailable'})
  }));
  await page.getByRole('button', {name: 'Kokeile palvelinhyväksyntää', exact: true}).click();
  await expect(page.locator('#developer-status')).toContainText('Audit storage unavailable');
  await expect(page.locator('#developer-event')).toBeHidden();
  await expect(page.locator('#developer-result')).not.toContainText('APPROVED');
});


test('both wrong shows ERP agreement beside independent failure and rejection', async ({page}) => {
  await openDeveloper(page);
  await page.getByLabel('Testiskenaario').selectOption('both-wrong');
  await run(page);
  await expect(page.locator('#developer-erp-status')).toHaveText('PASS');
  await expect(page.locator('#developer-oracle-status')).toHaveText('FAIL');
  await expect(page.locator('#developer-oracle-rows')).toContainText('1000');
  await expect(page.locator('#developer-oracle-rows')).toContainText('1200');
  await expect(page.locator('#developer-result')).toContainText('FAILED');
  await run(page, 'approve');
  await expect(page.locator('#developer-result')).toContainText('REJECTED');
  const id = await page.locator('#developer-event-id').textContent();
  await expect(page.locator('.audit-event[data-event-id="' + id + '"]')).toContainText('Independent verification failed');
});

test('main approval stays disabled when independent verification is not executed', async ({page}) => {
  await page.route('**/api/verification', async route => {
    const response = await route.fetch();
    const result = await response.json();
    result.verification = {status: 'NOT_RUN', rows: [], findings: [], version: 'test'};
    result.approval_allowed = false;
    result.status = 'FAILED';
    await route.fulfill({response, json: result});
  });
  await page.goto('http://127.0.0.1:8001');
  await expect(page.locator('#summary')).toHaveText('0 poikkeamaa / 3 metsäkuviota');
  await expect(page.locator('#oracle-status')).toHaveText('NOT_RUN');
  await expect(page.locator('#approve')).toBeDisabled();
});
