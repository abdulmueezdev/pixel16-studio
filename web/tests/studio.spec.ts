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

test('mock mode converts all presets, exercises v2 controls, and downloads exports', async ({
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
  await page.getByTestId('theme-option-medieval').click();
  await expect(page.getByTestId('theme-option-medieval')).toHaveAttribute('aria-pressed', 'true');
  await page.getByTestId('scale-option-3').click();
  await expect(page.getByTestId('scale-option-3')).toHaveAttribute('aria-pressed', 'true');

  await page.getByTestId('custom-grid-width').fill('513');
  await expect(page.getByTestId('custom-grid-error')).toBeVisible();
  await expect(page.getByRole('button', { name: /Convert to 16-Bit/i })).toBeDisabled();
  await page.getByRole('button', { name: '48×48 Standard' }).click();
  await expect(page.getByTestId('custom-grid-error')).toHaveCount(0);

  await page.getByRole('button', { name: /Convert to 16-Bit/i }).click();

  await expect(page.getByText('Zero-Mixel PASS')).toBeVisible();
  await expect(page.getByText('Binary Alpha PASS')).toBeVisible();
  await expect(page.getByText('Colors 15/16')).toBeVisible();
  await expect(page.getByTestId('telemetry-subject')).toHaveText('Subject: Unknown');

  const sprite = page.getByAltText('Converted avatar sprite 48x48');
  await expect(sprite).toHaveCSS('image-rendering', /pixelated|crisp-edges/);

  let box = await sprite.boundingBox();
  expect(box?.width).toBe(192);
  expect(box?.height).toBe(192);

  const zoomGroup = page.getByRole('group', { name: 'Integer zoom' });
  await zoomGroup.getByRole('button', { name: '2x', exact: true }).click();
  box = await sprite.boundingBox();
  expect(box?.width).toBe(96);
  expect(box?.height).toBe(96);

  await zoomGroup.getByRole('button', { name: '8x', exact: true }).click();
  box = await sprite.boundingBox();
  expect(box?.width).toBe(384);
  expect(box?.height).toBe(384);

  const [dl1x] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: '1x PNG' }).click(),
  ]);
  expect(dl1x.suggestedFilename()).toContain('1x.png');

  const [dlNx] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: '4x Scaled PNG' }).click(),
  ]);
  expect(dlNx.suggestedFilename()).toContain('4x.png');

  const [dlHex] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Palette (.hex)' }).click(),
  ]);
  expect(dlHex.suggestedFilename()).toMatch(/\.hex$/);
  const hexPath = await dlHex.path();
  const hexContent = fs.readFileSync(hexPath!, 'utf8');
  expect(hexContent).toMatch(/^([0-9A-F]{6}\n)+$/);

  const [dlManifest] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Metadata (.json)' }).click(),
  ]);
  expect(dlManifest.suggestedFilename()).toMatch(/manifest\.json$/);

  await page.getByRole('button', { name: 'UI Icon' }).click();
  await expect(page.locator('#dither-range')).toHaveCount(0);
  await expect(page.locator('#face-crop-switch')).toHaveCount(0);
  await expect(page.locator('#sel-out-switch')).toHaveCount(0);
  await expect(page.getByTestId('framing-option-contain')).toHaveCount(0);
  await page.getByRole('button', { name: /Convert to 16-Bit/i }).click();
  await expect(page.getByAltText('Converted icon sprite 16x16')).toBeVisible();

  await page.getByRole('button', { name: 'Avatar', exact: true }).click();
  await expect(page.getByTestId('palette-option-adaptive')).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByTestId('palette-option-pixel16')).toHaveAttribute('aria-pressed', 'false');
  await expect(page.getByTestId('palette-option-medieval')).toHaveAttribute('aria-pressed', 'false');
  await expect(page.getByTestId('palette-option-darkfantasy')).toHaveAttribute('aria-pressed', 'false');

  await page.getByRole('button', { name: 'Scene Banner' }).click();
  await expect(page.locator('#dither-range')).toBeVisible();
  await expect(page.locator('#face-crop-switch')).toHaveCount(0);
  await expect(page.locator('#remove-bg-switch')).toHaveCount(0);
  await expect(page.locator('#sel-out-switch')).toHaveCount(0);
  await expect(page.getByTestId('framing-option-contain')).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByTestId('palette-option-pixel16')).toHaveAttribute('aria-pressed', 'true');
  await page.getByRole('button', { name: /Convert to 16-Bit/i }).click();
  const sceneImg = page.getByAltText('Converted scene sprite 256x144');
  await expect(sceneImg).toBeVisible();

  await zoomGroup.getByRole('button', { name: '8x', exact: true }).click();
  const clipCheck = await sceneImg.evaluate((el) => {
    const box = el.parentElement!;
    const boxRect = box.getBoundingClientRect();
    const imgRect = el.getBoundingClientRect();
    return Math.round(boxRect.left - imgRect.left);
  });
  expect(clipCheck).toBeLessThanOrEqual(2);

  expect(consoleErrors).toEqual([]);
  expect(pageErrors).toEqual([]);
});

test('gallery selects de-branded avatar by keyboard without calling convert', async ({ page }) => {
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
    const img = page.locator(`label[for="avatar-radio-${avatar.id}"] img`);
    await expect(img).toBeVisible();
    await expect(img).toHaveAttribute('alt', '');
    const complete = await img.evaluate(
      (el) => (el as HTMLImageElement).complete && (el as HTMLImageElement).naturalWidth > 0,
    );
    expect(complete).toBe(true);
  }

  await expect(page.getByRole('radio')).toHaveCount(6);
  const teapotRadio = page.getByRole('radio', { name: 'Copper Teapot', exact: true });
  await expect(teapotRadio).toBeVisible();
  await expect(
    page.locator('label[for="avatar-radio-copper-teapot"]'),
  ).toContainText('Pixel16-32');
  await expect(
    page.locator('label[for="avatar-radio-ledger-book"]'),
  ).toContainText('Ledger Book');

  const firstRadio = page.getByRole('radio', { name: 'Chai Cup', exact: true });
  await firstRadio.focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('radio', { name: 'Lantern', exact: true })).toBeChecked();

  await page.getByRole('button', { name: /Use as Avatar/i }).click();
  await expect(page.getByText(/ID: lantern/)).toBeVisible();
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
  await expect(page.getByText(/Live conversion service is offline/i)).toBeVisible();

  await page.locator('#photo-upload').setInputFiles(TEST_PNG_PATH);
  await page.getByRole('button', { name: /Convert to 16-Bit/i }).click();

  await expect(page.getByText('Use zero dithering for avatars.')).toBeVisible();
  await expect(page.getByText(/field: dither_strength/i)).toHaveCount(0);

  await page.getByRole('alert').getByRole('button', { name: 'Switch to Mock Mode' }).first().click();
  await expect(page.getByText('MOCK MODE', { exact: true })).toBeVisible();
});

test('EN layout across 320px, 640px, 768px, and 1280px has no overflow and >=44px targets', async ({
  browser,
}) => {
  const ctx = await browser.newContext({
    viewport: { width: 320, height: 640 },
    reducedMotion: 'reduce',
  });
  const page = await ctx.newPage();
  await page.goto('/?mode=mock');

  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.getByRole('group', { name: 'Language' })).toHaveCount(0);

  const smallButtons = await page.evaluate(() => {
    const els = Array.from(document.querySelectorAll('button, [role="tab"], label[for="photo-upload"]'));
    return els
      .map((el) => {
        const r = el.getBoundingClientRect();
        return { text: el.textContent?.trim(), w: r.width, h: r.height };
      })
      .filter((b) => b.w > 0 && b.h > 0 && (b.w < 43 || b.h < 43));
  });
  expect(smallButtons).toEqual([]);

  const dropzoneButtons = await page.locator('[aria-label="Source image upload"] button, [aria-label="Source image upload"] input[type="file"]').count();
  expect(dropzoneButtons).toBe(1);

  const touchingGroups = await page.evaluate(() => {
    const groups = Array.from(document.querySelectorAll('[role="group"], [role="tablist"]'));
    const bad: string[] = [];
    for (const g of groups) {
      const items = Array.from(g.querySelectorAll('button, [role="tab"]')).filter(
        (el) => el.getBoundingClientRect().width > 0,
      );
      for (let i = 1; i < items.length; i += 1) {
        const prev = items[i - 1].getBoundingClientRect();
        const curr = items[i].getBoundingClientRect();
        if (Math.abs(prev.top - curr.top) < 8 && curr.left - prev.right < 4) {
          bad.push(g.getAttribute('aria-label') || 'group');
        }
      }
    }
    return bad;
  });
  expect(touchingGroups).toEqual([]);

  for (const vp of [
    { width: 320, height: 640 },
    { width: 640, height: 400 },
    { width: 768, height: 900 },
    { width: 1280, height: 900 },
  ]) {
    await page.setViewportSize(vp);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    expect(overflow, `overflow at ${vp.width}x${vp.height}`).toBe(false);
  }

  await ctx.close();
});
