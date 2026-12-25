import fs from 'node:fs';
import path from 'node:path';
import { expect, test } from '@playwright/test';

const TEST_PNG_PATH = path.resolve(
  import.meta.dirname,
  '../../assets/predefined-avatars/chai.png',
);
const CATALOG_PATH = path.resolve(
  import.meta.dirname,
  '../../assets/predefined-avatars/catalog.json',
);

test('mock mode converts all presets, enforces integer zoom, and downloads exports', async ({
  page,
}) => {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(err.message));

  await page.goto('/?mode=mock');
  await expect(page.getByText('MOCK MODE', { exact: true })).toBeVisible();

  await page.locator('#photo-upload').setInputFiles(TEST_PNG_PATH);
  await page.getByRole('button', { name: /Convert to 16-Bit/i }).click();

  await expect(page.getByText('Zero-Mixel PASS')).toBeVisible();
  await expect(page.getByText('Binary Alpha PASS')).toBeVisible();
  await expect(page.getByText('Colors 16/16')).toBeVisible();

  const sprite = page.getByAltText('Converted avatar sprite 32x32');
  await expect(sprite).toHaveCSS('image-rendering', /pixelated|crisp-edges/);

  let box = await sprite.boundingBox();
  expect(box?.width).toBe(128);
  expect(box?.height).toBe(128);

  const zoomGroup = page.getByRole('group', { name: 'Integer zoom' });
  await zoomGroup.getByRole('button', { name: '2x', exact: true }).click();
  box = await sprite.boundingBox();
  expect(box?.width).toBe(64);
  expect(box?.height).toBe(64);

  await zoomGroup.getByRole('button', { name: '8x', exact: true }).click();
  box = await sprite.boundingBox();
  expect(box?.width).toBe(256);
  expect(box?.height).toBe(256);

  const [dl1x] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: '1x Native PNG' }).click(),
  ]);
  expect(dl1x.suggestedFilename()).toContain('1x.png');

  const [dlNx] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: '4x Crisp PNG' }).click(),
  ]);
  expect(dlNx.suggestedFilename()).toContain('4x.png');

  const [dlHex] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: '.hex Palette' }).click(),
  ]);
  expect(dlHex.suggestedFilename()).toMatch(/\.hex$/);
  const hexPath = await dlHex.path();
  const hexContent = fs.readFileSync(hexPath!, 'utf8');
  expect(hexContent).toMatch(/^([0-9A-F]{6}\n)+$/);

  const [dlManifest] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Manifest JSON' }).click(),
  ]);
  expect(dlManifest.suggestedFilename()).toMatch(/manifest\.json$/);

  await page.getByRole('button', { name: 'UI Icon' }).click();
  await expect(page.locator('#dither-range')).toBeDisabled();
  const faceCropSwitch = page.getByRole('switch', { name: 'Smart face crop' });
  await expect(faceCropSwitch).toHaveAttribute('aria-disabled', 'true');
  await expect(faceCropSwitch).toHaveAttribute('aria-checked', 'false');
  await page.getByRole('button', { name: /Convert to 16-Bit/i }).click();
  await expect(page.getByAltText('Converted icon sprite 16x16')).toBeVisible();

  await page.getByRole('button', { name: 'Avatar', exact: true }).click();
  for (const restricted of ['Endesga 32', 'DawnBringer 32', 'Sweetie 16']) {
    expect(
      await page.locator(`#palette-select option[value="${restricted}"]`).isDisabled(),
    ).toBe(true);
  }
  expect(
    await page.locator('#palette-select option[value="DuoKhata-32"]').isDisabled(),
  ).toBe(false);
  expect(
    await page.locator('#palette-select option[value="Adaptive Oklab K-Means"]').isDisabled(),
  ).toBe(false);

  await page.getByRole('button', { name: 'Scene Banner' }).click();
  for (const restricted of ['Endesga 32', 'DawnBringer 32', 'Sweetie 16']) {
    expect(
      await page.locator(`#palette-select option[value="${restricted}"]`).isDisabled(),
    ).toBe(true);
  }
  await page.getByRole('button', { name: /Convert to 16-Bit/i }).click();
  await expect(page.getByAltText('Converted scene sprite 256x144')).toBeVisible();

  expect(consoleErrors).toEqual([]);
  expect(pageErrors).toEqual([]);
});

test('gallery selects predefined avatar by keyboard without calling convert', async ({ page }) => {
  const catalog = JSON.parse(fs.readFileSync(CATALOG_PATH, 'utf8')) as {
    avatars: { id: string; name: string }[];
  };
  let convertCalls = 0;
  await page.route('**/api/v1/convert', (route) => {
    convertCalls += 1;
    route.abort();
  });

  await page.goto('/?mode=mock');
  await page.getByRole('tab', { name: 'Choose an avatar' }).click();

  for (const avatar of catalog.avatars) {
    const img = page.getByAltText(avatar.name, { exact: true });
    await expect(img).toBeVisible();
    const complete = await img.evaluate(
      (el) => (el as HTMLImageElement).complete && (el as HTMLImageElement).naturalWidth > 0,
    );
    expect(complete).toBe(true);
  }

  await expect(
    page.getByRole('radio', { name: /Copper Teapot/i }),
  ).toContainText('DuoKhata-32');

  const firstRadio = page.getByRole('radio', { name: /Chai Kulhad/i });
  await firstRadio.focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('radio', { name: /Dhaba Lantern/i })).toBeChecked();

  await page.getByRole('button', { name: /Use as Registration Avatar/i }).click();
  await expect(page.getByText(/Avatar ID: lantern/)).toBeVisible();
  expect(convertCalls).toBe(0);
});

test('live failure stays visible and supports explicit switch to mock mode', async ({ page }) => {
  await page.route('**/api/v1/health', (route) =>
    route.fulfill({ status: 503, contentType: 'application/json', body: '{}' }),
  );
  await page.route('**/api/v1/palettes', (route) =>
    route.fulfill({ status: 503, contentType: 'application/json', body: '{}' }),
  );
  await page.route('**/api/v1/avatars/predefined', (route) =>
    route.fulfill({ status: 503, contentType: 'application/json', body: '{}' }),
  );
  await page.route('**/api/v1/convert', (route) =>
    route.fulfill({
      status: 422,
      contentType: 'application/json',
      body: JSON.stringify({
        error: {
          code: 'invalid_request',
          field: 'dither_strength',
          message: 'Use zero dithering for avatars.',
        },
      }),
    }),
  );

  await page.goto('/?mode=live');
  await expect(page.getByText(/FastAPI is offline/i)).toBeVisible();

  await page.locator('#photo-upload').setInputFiles(TEST_PNG_PATH);
  await page.getByRole('button', { name: /Convert to 16-Bit/i }).click();

  await expect(page.getByText('Use zero dithering for avatars.')).toBeVisible();
  await expect(page.getByText(/field: dither_strength/)).toBeVisible();

  await page.getByRole('alert').getByRole('button', { name: 'Switch to Mock Mode' }).first().click();
  await expect(page.getByText('MOCK MODE', { exact: true })).toBeVisible();
});

test('mobile 320px, RTL Urdu, tap targets, and reduced motion have no overflow', async ({
  browser,
}) => {
  const ctx = await browser.newContext({
    viewport: { width: 320, height: 640 },
    reducedMotion: 'reduce',
  });
  const page = await ctx.newPage();
  await page.goto('/?mode=mock');

  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(overflow).toBe(false);

  const smallButtons = await page.evaluate(() => {
    const els = Array.from(document.querySelectorAll('button, [role="tab"]'));
    return els
      .map((el) => {
        const r = el.getBoundingClientRect();
        return { text: el.textContent?.trim(), w: r.width, h: r.height };
      })
      .filter((b) => b.w > 0 && b.h > 0 && (b.w < 43 || b.h < 43));
  });
  expect(smallButtons).toEqual([]);

  await page.getByRole('button', { name: 'اردو' }).click();
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  const shadowX = await page.evaluate(() =>
    getComputedStyle(document.querySelector('[dir="rtl"]')!).getPropertyValue('--pixel-shadow-x').trim(),
  );
  expect(shadowX).toBe('-4px');

  const rtlOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(rtlOverflow).toBe(false);

  // Check 200% zoom equivalent width and desktop width
  await page.getByRole('button', { name: 'EN' }).click();
  await page.setViewportSize({ width: 640, height: 400 });
  const zoomOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(zoomOverflow).toBe(false);

  await ctx.close();
});
