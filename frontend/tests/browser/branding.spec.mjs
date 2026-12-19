import { createHash } from 'node:crypto';
import { expect, test } from '@playwright/test';

const digest = 'c308d3153ba88339aa36c541ef217341d24d43345283ae138b98e89482e5373b';
const themes = ['system', 'light', 'dark', 'sepia'];

async function readBrand(page) {
  const image = page.locator('.brand img');
  await expect(image).toBeVisible();
  await expect.poll(() => image.evaluate((img) => img.complete && img.naturalWidth === 657)).toBe(true);
  const geometry = await image.evaluate((img) => {
    const style = getComputedStyle(img);
    const box = img.getBoundingClientRect();
    const link = img.closest('a').getBoundingClientRect();
    const controls = [...document.querySelectorAll('.brand, .header-call, .theme-menu__trigger')].map((control) => {
      const bounds = control.getBoundingClientRect();
      const hit = document.elementFromPoint(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
      return { name: control.className, left: bounds.left, right: bounds.right,
        receivesPointer: control === hit || control.contains(hit) };
    });
    return { src: img.currentSrc, naturalWidth: img.naturalWidth, naturalHeight: img.naturalHeight,
      x: box.x, y: box.y, width: box.width, height: box.height, targetHeight: link.height,
      filter: style.filter, blend: style.mixBlendMode, opacity: style.opacity,
      clip: style.clipPath, transform: style.transform, fit: style.objectFit,
      controls, scrollWidth: document.scrollingElement.scrollWidth, viewport: document.documentElement.clientWidth };
  });
  expect(new URL(geometry.src).pathname).toMatch(/^\/assets\/lidersea-logo-[A-Za-z0-9_-]{8,}\.png$/);
  expect(geometry.naturalHeight).toBe(73);
  expect(geometry.width / geometry.height).toBeCloseTo(657 / 73, 2);
  expect(geometry.width).toBeGreaterThanOrEqual(160);
  expect(geometry.targetHeight).toBeGreaterThanOrEqual(44);
  expect(geometry.scrollWidth).toBeLessThanOrEqual(geometry.viewport);
  for (const [index, control] of geometry.controls.entries()) {
    expect(control.left, `${control.name} starts outside the viewport`).toBeGreaterThanOrEqual(0);
    expect(control.right, `${control.name} ends outside the viewport`).toBeLessThanOrEqual(geometry.viewport);
    expect(control.receivesPointer, `${control.name} is covered by another control`).toBe(true);
    if (index > 0) expect(control.left, `${control.name} overlaps its previous control`)
      .toBeGreaterThanOrEqual(geometry.controls[index - 1].right);
  }
  expect([geometry.filter, geometry.blend, geometry.opacity, geometry.clip, geometry.transform, geometry.fit])
    .toEqual(['none', 'normal', '1', 'none', 'none', 'fill']);
  return geometry;
}

test('the official logo retains its bytes, proportions and appearance in every theme and phone width', async ({ page, context, baseURL }) => {
  let source;
  for (const width of [320, 390]) {
    let baseline;
    await page.setViewportSize({ width, height: 720 });
    for (const theme of themes) {
      await context.addCookies([{ name: 'lidersea_theme', value: theme, url: baseURL }]);
      await page.goto('/');
      await expect(page.locator('.theme-menu__trigger')).toBeVisible();
      const logo = await readBrand(page);
      source ??= logo.src;
      baseline ??= logo;
      expect(logo.src).toBe(source);
      for (const key of ['x', 'y', 'width', 'height', 'targetHeight']) expect(logo[key]).toBeCloseTo(baseline[key], 1);
      await expect(page.locator('.header-call')).toHaveText('410-982-4033Call');
      await expect(page.locator('.header-call .phone-label')).toBeVisible();
      await expect(page.locator('.header-call .phone-number')).toBeHidden();
      await expect(page.locator('.header-call')).toHaveAccessibleName('Call LIDER SEA at 410-982-4033');
    }
  }
  const response = await page.request.get(source);
  expect(response.status()).toBe(200);
  expect(createHash('sha256').update(await response.body()).digest('hex')).toBe(digest);
});

test('media-disabled branding has identical geometry before hydration and with JavaScript unavailable', async ({ browser, baseURL }) => {
  for (const width of [320, 390]) {
    const geometry = [];
    for (const javaScriptEnabled of [false, true]) {
      const context = await browser.newContext({ javaScriptEnabled, viewport: { width, height: 720 } });
      const page = await context.newPage();
      // Go tests establish the real disabled configuration. Change only the
      // stamp here to exercise that UI state against the same shipped binary.
      await page.route(`${baseURL}/`, async (route) => {
        const response = await route.fetch();
        const body = (await response.text()).replace('data-portfolio-media="enabled"', 'data-portfolio-media="disabled"');
        expect(body).toContain('data-portfolio-media="disabled"');
        await route.fulfill({ response, body });
      });
      const media = [];
      page.on('request', (request) => { if (request.url().includes('/media/immutable/')) media.push(request.url()); });
      await page.goto(baseURL);
      if (javaScriptEnabled) await expect(page.locator('.theme-menu__trigger')).toBeVisible();
      else await expect(page.locator('[data-static-fallback]')).toBeVisible();
      geometry.push(await readBrand(page));
      expect(media).toEqual([]);
      await expect(page.locator('.header-call')).toHaveAttribute('href', 'tel:+14109824033');
      await context.close();
    }
    for (const key of ['x', 'y', 'width', 'height', 'targetHeight']) {
      expect(geometry[0][key], `static/hydrated ${key} at ${width}px`).toBeCloseTo(geometry[1][key], 1);
    }
    expect(geometry[0].src).toBe(geometry[1].src);
  }
});
