import { describe, expect, it } from 'vitest';
import {
  ALL_PALETTE_IDS,
  buildConvertFormData,
  clampMaxColorsForPalette,
  computeFitIntegerZoom,
  createDefaultParams,
  isValidGridSize,
  MAX_IMAGE_BYTES,
  normalizeParamsForPreset,
  SCALE_FACTORS,
  validateGridDimensions,
  validateImageFile,
} from '../presets';
import { formatPaletteHexFile } from '../validation';

describe('presets and OpenAPI v2.0.0 rules', () => {
  it('enforces Avatar defaults and v2 bounds', () => {
    const p = createDefaultParams('avatar');
    expect(p.grid_size).toBe('48x48');
    expect(p.palette_id).toBe('Adaptive Oklab K-Means');
    expect(p.theme_id).toBe('none');
    expect(p.max_colors).toBe(16);
    expect(p.dither_strength).toBe(0);
    expect(p.face_crop).toBe(true);
    expect(p.remove_bg).toBe(true);
    expect(p.outline_mode).toBe('sel-out');
    expect(clampMaxColorsForPalette('avatar', 'Adaptive Oklab K-Means', 64)).toBe(64);
    expect(clampMaxColorsForPalette('avatar', 'Adaptive Oklab K-Means', 70)).toBe(64);
    expect(clampMaxColorsForPalette('avatar', 'Pixel16-Medieval-32', 40)).toBe(32);
  });

  it('allows all 4 v2 palettes on every preset and supports scale 2, 3, 4, 8', () => {
    expect(ALL_PALETTE_IDS).toEqual([
      'Pixel16-32',
      'Pixel16-Medieval-32',
      'Pixel16-DarkFantasy-32',
      'Adaptive Oklab K-Means',
    ]);
    expect(SCALE_FACTORS).toEqual([2, 3, 4, 8]);
    expect(clampMaxColorsForPalette('icon', 'Adaptive Oklab K-Means', 64)).toBe(64);
    expect(clampMaxColorsForPalette('icon', 'Pixel16-32', 40)).toBe(32);
    expect(clampMaxColorsForPalette('scene', 'Adaptive Oklab K-Means', 64)).toBe(64);
    expect(clampMaxColorsForPalette('scene', 'Pixel16-DarkFantasy-32', 64)).toBe(32);
  });

  it('resets Icon defaults on preset switch and omits framing', () => {
    const next = normalizeParamsForPreset('icon', {
      preset: 'scene',
      grid_size: '256x144',
      palette_id: 'Pixel16-DarkFantasy-32',
      theme_id: 'darkfantasy',
      framing: 'cover',
      max_colors: 32,
      dither_strength: 0.25,
      remove_bg: false,
      face_crop: true,
      outline_mode: 'none',
      scale_factor: 8,
    });
    expect(next).toEqual({
      preset: 'icon',
      grid_size: '16x16',
      palette_id: 'Pixel16-32',
      theme_id: 'none',
      framing: 'contain',
      max_colors: 12,
      dither_strength: 0,
      remove_bg: true,
      face_crop: false,
      outline_mode: 'sel-out',
      scale_factor: 4,
    });
  });

  it('resets to spec defaults across avatar -> scene -> avatar round-trip with zero carryover', () => {
    const customAvatar = {
      ...createDefaultParams('avatar'),
      grid_size: '64x64',
      palette_id: 'Pixel16-Medieval-32' as const,
      theme_id: 'medieval' as const,
      max_colors: 22,
      scale_factor: 8 as const,
    };
    const scene = normalizeParamsForPreset('scene', customAvatar);
    expect(scene).toEqual(createDefaultParams('scene'));
    expect(scene.max_colors).toBe(32);
    expect(scene.palette_id).toBe('Pixel16-32');
    expect(scene.theme_id).toBe('none');
    expect(scene.framing).toBe('contain');
    expect(scene.scale_factor).toBe(4);

    const customScene = {
      ...scene,
      grid_size: '320x180',
      palette_id: 'Adaptive Oklab K-Means' as const,
      theme_id: 'darkfantasy' as const,
      framing: 'cover' as const,
      max_colors: 48,
      dither_strength: 0.25,
      scale_factor: 3 as const,
    };
    const avatarAgain = normalizeParamsForPreset('avatar', customScene);
    expect(avatarAgain).toEqual(createDefaultParams('avatar'));
    expect(avatarAgain.max_colors).toBe(16);
    expect(avatarAgain.palette_id).toBe('Adaptive Oklab K-Means');
    expect(avatarAgain.theme_id).toBe('none');
    expect(avatarAgain.scale_factor).toBe(4);
  });

  it('validates custom grid axes (8-512) and area cap (262144)', () => {
    expect(isValidGridSize('8x8')).toBe(true);
    expect(isValidGridSize('96x64')).toBe(true);
    expect(isValidGridSize('512x512')).toBe(true);
    expect(isValidGridSize('7x64')).toBe(false);
    expect(isValidGridSize('513x64')).toBe(false);
    expect(isValidGridSize('64x513')).toBe(false);
    expect(isValidGridSize('08x08')).toBe(false);
    expect(validateGridDimensions(96, 64).ok).toBe(true);
    expect(validateGridDimensions(513, 64).ok).toBe(false);
    expect(validateGridDimensions(513, 64).message).toMatch(/8 and 512/);
  });

  it('builds exact v2 FormData: omits framing for avatar/icon, includes framing for scene', () => {
    const file = new File([new Uint8Array([1, 2, 3])], 'sample.png', { type: 'image/png' });

    const avatarForm = buildConvertFormData(file, {
      ...createDefaultParams('avatar'),
      theme_id: 'medieval',
      scale_factor: 3,
    });
    expect(Array.from(avatarForm.keys()).sort()).toEqual([
      'dither_strength',
      'face_crop',
      'grid_size',
      'image',
      'max_colors',
      'outline_mode',
      'palette_id',
      'preset',
      'remove_bg',
      'scale_factor',
      'theme_id',
    ]);
    expect(avatarForm.has('framing')).toBe(false);
    expect(avatarForm.get('theme_id')).toBe('medieval');
    expect(avatarForm.get('scale_factor')).toBe('3');

    const iconForm = buildConvertFormData(file, createDefaultParams('icon'));
    expect(iconForm.has('framing')).toBe(false);

    const sceneForm = buildConvertFormData(file, {
      ...createDefaultParams('scene'),
      framing: 'cover',
    });
    expect(sceneForm.get('framing')).toBe('cover');
    expect(sceneForm.get('theme_id')).toBe('none');
  });

  it('validates image MIME type and byte cap', () => {
    const ok = new File([new Uint8Array([1])], 'a.png', { type: 'image/png' });
    expect(validateImageFile(ok)).toEqual({ ok: true });

    const gif = new File([new Uint8Array([1])], 'a.gif', { type: 'image/gif' });
    expect(validateImageFile(gif)).toEqual({ ok: false, code: 'unsupported_media' });

    const empty = new File([], 'empty.png', { type: 'image/png' });
    expect(validateImageFile(empty)).toEqual({ ok: false, code: 'invalid_image' });

    const big = new File([new Uint8Array(1)], 'big.png', { type: 'image/png' });
    Object.defineProperty(big, 'size', { value: MAX_IMAGE_BYTES + 1 });
    expect(validateImageFile(big)).toEqual({ ok: false, code: 'too_large' });
  });

  it('formats .hex palette export with uppercase RRGGBB and trailing LF', () => {
    expect(formatPaletteHexFile(['#0E1326', '#f7bf45'])).toBe('0E1326\nF7BF45\n');
  });

  it('picks the largest integer zoom fitting available width', () => {
    expect(computeFitIntegerZoom(48, 300, 4)).toBe(4);
    expect(computeFitIntegerZoom(48, 120, 4)).toBe(2);
    expect(computeFitIntegerZoom(256, 600, 2)).toBe(2);
    expect(computeFitIntegerZoom(256, 300, 2)).toBe(1);
    expect(computeFitIntegerZoom(256, 200, 2)).toBe(1);
  });
});
