import { describe, expect, it } from 'vitest';
import {
  buildConvertFormData,
  clampMaxColorsForPalette,
  computeFitIntegerZoom,
  createDefaultParams,
  isRestrictedPalette,
  MAX_IMAGE_BYTES,
  normalizeParamsForPreset,
  validateImageFile,
} from '../presets';
import { formatPaletteHexFile } from '../validation';

describe('presets and OpenAPI rules', () => {
  it('enforces Avatar defaults and bounds', () => {
    const p = createDefaultParams('avatar');
    expect(p.grid_size).toBe('48x48');
    expect(p.palette_id).toBe('Adaptive Oklab K-Means');
    expect(p.max_colors).toBe(16);
    expect(p.dither_strength).toBe(0);
    expect(p.face_crop).toBe(true);
    expect(p.remove_bg).toBe(true);
    expect(p.outline_mode).toBe('sel-out');
    expect(clampMaxColorsForPalette('avatar', 'Adaptive Oklab K-Means', 24)).toBe(24);
    expect(clampMaxColorsForPalette('avatar', 'Adaptive Oklab K-Means', 30)).toBe(24);
  });

  it('locks Icon to DuoKhata-32, sel-out, remove_bg true, face_crop false, dither 0', () => {
    const next = normalizeParamsForPreset('icon', {
      preset: 'scene',
      grid_size: '256x144',
      palette_id: 'Endesga 32',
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
      palette_id: 'DuoKhata-32',
      max_colors: 12,
      dither_strength: 0,
      remove_bg: true,
      face_crop: false,
      outline_mode: 'sel-out',
      scale_factor: 4,
    });
  });

  it('disables restricted palettes across presets and widens Adaptive K range to 64 on Scene', () => {
    for (const restricted of ['Endesga 32', 'DawnBringer 32', 'Sweetie 16'] as const) {
      expect(isRestrictedPalette(restricted)).toBe(true);
      expect(
        normalizeParamsForPreset('avatar', {
          ...createDefaultParams('avatar'),
          palette_id: restricted,
        }).palette_id,
      ).toBe('Adaptive Oklab K-Means');
      expect(
        normalizeParamsForPreset('scene', {
          ...createDefaultParams('scene'),
          palette_id: restricted,
          max_colors: 16,
        }).palette_id,
      ).toBe('DuoKhata-32');
    }
    expect(isRestrictedPalette('DuoKhata-32')).toBe(false);
    expect(isRestrictedPalette('Adaptive Oklab K-Means')).toBe(false);

    const next = normalizeParamsForPreset('scene', {
      ...createDefaultParams('avatar'),
      palette_id: 'Sweetie 16',
      max_colors: 16,
    });
    expect(next.palette_id).toBe('DuoKhata-32');
    expect(next.max_colors).toBe(32);
    expect(next.grid_size).toBe('256x144');
    expect(next.remove_bg).toBe(false);
    expect(next.face_crop).toBe(false);
    expect(next.outline_mode).toBe('none');
    expect(next.scale_factor).toBe(4);
    expect(clampMaxColorsForPalette('scene', 'Adaptive Oklab K-Means', 64)).toBe(64);
    expect(clampMaxColorsForPalette('scene', 'DuoKhata-32', 64)).toBe(32);
  });

  it('resets to spec defaults across avatar -> scene -> avatar round-trip with zero carryover', () => {
    const customAvatar = {
      ...createDefaultParams('avatar'),
      grid_size: '64x64' as const,
      palette_id: 'DuoKhata-32' as const,
      max_colors: 22,
      scale_factor: 8 as const,
    };
    const scene = normalizeParamsForPreset('scene', customAvatar);
    expect(scene).toEqual(createDefaultParams('scene'));
    expect(scene.max_colors).toBe(32);
    expect(scene.palette_id).toBe('DuoKhata-32');
    expect(scene.scale_factor).toBe(4);

    const customScene = {
      ...scene,
      grid_size: '320x180' as const,
      palette_id: 'Adaptive Oklab K-Means' as const,
      max_colors: 48,
      dither_strength: 0.25,
      scale_factor: 8 as const,
    };
    const avatarAgain = normalizeParamsForPreset('avatar', customScene);
    expect(avatarAgain).toEqual(createDefaultParams('avatar'));
    expect(avatarAgain.max_colors).toBe(16);
    expect(avatarAgain.palette_id).toBe('Adaptive Oklab K-Means');
    expect(avatarAgain.scale_factor).toBe(4);
  });

  it('builds exact multipart FormData keys and scalar encoding', () => {
    const file = new File([new Uint8Array([1, 2, 3])], 'sample.png', { type: 'image/png' });
    const form = buildConvertFormData(file, createDefaultParams('avatar'));
    const keys = Array.from(form.keys()).sort();
    expect(keys).toEqual([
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
    ]);
    expect(form.get('face_crop')).toBe('true');
    expect(form.get('remove_bg')).toBe('true');
    expect(form.get('outline_mode')).toBe('sel-out');
    expect(form.get('grid_size')).toBe('48x48');
    expect(form.get('dither_strength')).toBe('0');
    expect(form.get('max_colors')).toBe('16');
    expect(form.get('scale_factor')).toBe('4');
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
