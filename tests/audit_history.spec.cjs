const {test, expect} = require('@playwright/test');

test('audit history shows persisted comparison events', async ({page}) => {
  await page.goto('http://127.0.0.1:8000');
  const history = page.getByRole('region', {name: 'Audit history'});
  await expect(history).toBeVisible();
  const comparison = history.locator('.audit-event').filter({hasText: 'Audit comparison'}).first();
  await expect(comparison).toContainText('REQ-01');
  await expect(comparison).toContainText('FAILED');
  await expect(comparison).toContainText('UTC');
  await expect(comparison).toContainText('F-001');
  const eventId = await comparison.getAttribute('data-event-id');
  await page.reload();
  await expect(history.locator('[data-event-id="' + eventId + '"]')).toBeVisible();
});

test('server approval appears in the audit history', async ({page}) => {
  await page.goto('http://127.0.0.1:8001');
  await page.getByRole('button', {name: 'Hyväksy vertailu'}).click();
  await expect(page.locator('#confirmation')).toContainText('Vertailu hyväksytty');
  const approval = page.getByRole('region', {name: 'Audit history'})
    .locator('.audit-event').filter({hasText: 'Approval requested'}).first();
  await expect(approval).toContainText('APPROVED');
  await expect(approval).toContainText('REQ-02');
});

test('direct rejected approval is visible in history', async ({request, page}) => {
  const result = await request.post('http://127.0.0.1:8000/api/approve');
  expect(result.status()).toBe(409);
  await page.goto('http://127.0.0.1:8000');
  await expect(page.locator('.audit-event').filter({hasText: 'Approval requested'}).first())
    .toContainText('REJECTED');
});

test('forest design remains usable on a narrow screen', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.goto('http://127.0.0.1:8000');
  const forest = page.locator('.hero-image');
  await expect(forest).toBeVisible();
  await expect.poll(() => forest.evaluate(image => image.complete && image.naturalWidth > 0)).toBe(true);
  await page.getByRole('navigation', {name: 'Päänavigaatio'}).getByRole('link', {name: 'Vertailu', exact: true}).click();
  await expect(page.locator('#comparison')).toBeInViewport();
  await expect(page.locator('#approve')).toBeDisabled();
  await page.getByRole('navigation', {name: 'Päänavigaatio'}).getByRole('link', {name: 'Audit history', exact: true}).click();
  await expect(page.getByRole('heading', {name: 'Audit history', exact: true})).toBeInViewport();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
