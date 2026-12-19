import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';

// The shipped binary serves tiny synthetic media via smoke-server.mjs. These
// are interaction/geometry tests, not photographic or source-integrity proof.
const catalog = JSON.parse(readFileSync(new URL('../../src/portfolio.json', import.meta.url), 'utf8'));
// Native close hides the accessible role before its queued close event unmounts.
// Observe the actual component node so teardown assertions await DOM removal.
const gallery = (page) => page.locator('dialog.gallery-dialog');

test('every work type filters the actual grouped cards and more work stays reachable', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('.project-card')).toHaveCount(9);
  await page.getByRole('button', { name: 'View more work', exact: true }).click();
  await expect(page.locator('.project-card')).toHaveCount(catalog.projects.length);
  await page.getByRole('button', { name: 'Show less work', exact: true }).click();
  await expect(page.locator('.project-card')).toHaveCount(9);
  for (const category of catalog.filters.slice(1)) {
    await page.getByRole('button', { name: category, exact: true }).click();
    await expect(page.getByRole('button', { name: category, exact: true })).toHaveAttribute('aria-pressed', 'true');
    const expected = catalog.projects.filter((project) => project.category === category);
    await expect(page.locator('.project-card')).toHaveCount(Math.min(9, expected.length));
    expect(await page.locator('.project-card').evaluateAll((cards) => cards.map((card) => card.dataset.project)))
      .toEqual(expected.slice(0, 9).map((project) => project.id));
  }
});

test('a gallery shows full photos, contains keyboard focus and returns to its clicked tile', async ({ page }) => {
  await page.goto('/');
  const project = catalog.projects[0];
  const tile = page.locator(`[data-project="${project.id}"]`);
  await tile.click();
  await expect(gallery(page)).toBeVisible();
  await expect(gallery(page).getByRole('heading')).toHaveText(project.title);
  await expect(page.locator('.gallery-stage img')).toHaveAttribute('src', project.cover.src);
  await expect(gallery(page).getByRole('button', { name: 'Close', exact: true })).toBeFocused();
  await page.keyboard.press('Shift+Tab');
  expect(await page.evaluate(() => document.querySelector('dialog').contains(document.activeElement))).toBe(true);
  await page.getByRole('button', { name: 'Next', exact: true }).click();
  await expect(page.locator('.gallery-stage img')).not.toHaveAttribute('src', project.cover.src);
  await page.keyboard.press('Escape');
  await expect(gallery(page)).toHaveCount(0);
  await expect(tile).toBeFocused();
});

test('videos are selectable before the photo strip and stop on native dialog close', async ({ page }) => {
  await page.goto('/');
  const project = catalog.projects.find((item) => item.videos.length);
  await page.locator(`[data-project="${project.id}"]`).click();
  const switcher = gallery(page).getByRole('button', { name: 'Video 1', exact: true });
  await switcher.click();
  const player = page.locator('.gallery-stage video');
  await expect(player).toHaveAttribute('src', project.videos[0].src);
  await expect(player).not.toHaveAttribute('autoplay');
  await expect(player).toHaveAttribute('playsinline');
  await expect(gallery(page).getByText('Worksite video. Captions are not available.')).toBeVisible();
  const oldPlayer = await player.elementHandle();
  await player.evaluate(async (video) => { video.muted = true; await video.play(); });
  await expect.poll(() => oldPlayer.evaluate((video) => video.paused)).toBe(false);
  await gallery(page).getByRole('button', { name: 'Close', exact: true }).click();
  await expect(gallery(page)).toHaveCount(0);
  expect(await oldPlayer.evaluate((video) => ({ paused: video.paused, connected: video.isConnected })))
    .toEqual({ paused: true, connected: false });
  await expect(page.locator(`[data-project="${project.id}"]`)).toBeFocused();
});

test('gallery context reaches a validated email handoff without storing or sending visitor details', async ({ page }) => {
  await page.goto('/');
  const requests = [];
  page.on('request', (request) => requests.push({ method: request.method(), url: request.url(), body: request.postData() }));
  const project = catalog.projects[0];
  await page.locator(`[data-project="${project.id}"]`).click();
  await gallery(page).getByRole('button', { name: 'Ask about similar work' }).click();
  await expect(gallery(page)).toHaveCount(0);
  await expect(page.getByLabel('Your name', { exact: true })).toBeFocused();
  await expect(page.locator('.quote-reference')).toContainText(project.title);
  await page.getByRole('button', { name: 'Prepare email', exact: true }).click();
  await expect(page.getByRole('link', { name: 'Open email app', exact: true })).toHaveCount(0);
  await page.getByLabel('Your name', { exact: true }).fill('Fixture visitor');
  await page.getByLabel('Email', { exact: true }).fill('visitor@example.test');
  await page.getByLabel('Project location', { exact: true }).fill('Fixture marina');
  await page.getByRole('combobox', { name: 'Type of work', exact: true }).selectOption('Fiberglass repair');
  await page.getByLabel('Tell us about the job', { exact: true }).fill('Fixture deck repair & refinishing.');
  await page.getByRole('button', { name: 'Prepare email', exact: true }).click();
  const link = page.getByRole('link', { name: 'Open email app', exact: true });
  await expect(link).toBeVisible();
  const email = new URL(await link.getAttribute('href'));
  expect(email.protocol).toBe('mailto:');
  expect(email.pathname).toBe('Lidersea@gmail.com');
  expect(email.searchParams.get('body')).toContain(`Reference gallery: ${project.title}`);
  expect(email.searchParams.get('body')).toContain('visitor@example.test');
  await expect(page.getByText('Your email draft is ready. Nothing has been sent.')).toBeVisible();
  await expect(page.getByLabel('Prepared message', { exact: true })).toHaveValue(email.searchParams.get('body'));
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async () => { throw new Error('Fixture clipboard refusal'); } } }));
  await page.getByRole('button', { name: 'Copy message', exact: true }).click();
  await expect(page.getByText('Automatic copy is unavailable. Select the prepared message below and copy it.')).toBeVisible();
  expect(requests.every((request) => ['GET', 'HEAD'].includes(request.method))).toBe(true);
  expect(JSON.stringify(requests)).not.toContain('visitor@example.test');
  expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
  await page.getByLabel('Project location', { exact: true }).fill('Changed marina');
  await expect(link).toHaveCount(0);
});

test('gallery controls fit a 320px screen and have usable touch and text sizes', async ({ page }) => {
  await page.goto('/');
  await page.setViewportSize({ width: 320, height: 720 });
  await page.locator('.project-card').first().click();
  const bounds = await gallery(page).evaluate((dialog) => {
    const box = dialog.getBoundingClientRect();
    return { left: box.left, right: box.right, scroll: dialog.scrollWidth, client: dialog.clientWidth,
      controls: [...dialog.querySelectorAll('button')].map((button) => ({ height: button.getBoundingClientRect().height, font: Number.parseFloat(getComputedStyle(button).fontSize) })) };
  });
  expect(bounds.left).toBeGreaterThanOrEqual(0);
  expect(bounds.right).toBeLessThanOrEqual(320);
  expect(bounds.scroll).toBeLessThanOrEqual(bounds.client);
  for (const control of bounds.controls) { expect(control.height).toBeGreaterThanOrEqual(44); expect(control.font).toBeGreaterThanOrEqual(16); }
});

// Each capability case starts with Playwright's fresh blank page. Register the
// response override and capture before the first navigation, so lazy requests
// from an earlier enabled document cannot contaminate the zero-request proof.
for (const capability of ['disabled', 'unknown']) {
  test(`${capability} server capability keeps contact usable without requesting media`, async ({ page, baseURL }) => {
    // The Go suite proves the actual disabled stamp; this route changes only
    // its value to exercise the frontend's fail-closed handling of both values.
    await page.route(`${baseURL}/`, async (route) => {
      const response = await route.fetch();
      const body = (await response.text()).replace('data-portfolio-media="enabled"', `data-portfolio-media="${capability}"`);
      expect(body).toContain(`data-portfolio-media="${capability}"`);
      await route.fulfill({ response, body });
    });
    const media = [];
    page.on('request', (request) => { if (request.url().includes('/media/immutable/')) media.push(request.url()); });
    await page.goto('/');
    await expect(page.locator('.media-unavailable')).toBeVisible();
    await expect(page.locator('.project-card')).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'Prepare email', exact: true })).toBeVisible();
    expect(await page.locator('a[href="tel:+14109824033"]').count()).toBeGreaterThan(0);
    expect(await page.locator('a[href="tel:+15618762198"]').count()).toBeGreaterThan(0);
    expect(media).toEqual([]);
  });
}
