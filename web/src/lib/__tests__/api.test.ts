import { afterEach, describe, expect, it, vi } from 'vitest';
import mockResponses from '../../../../contracts/mock_responses.json';
import {
  ApiClientError,
  convertImage,
  fetchHealth,
  fetchPalettes,
  fetchPredefinedAvatars,
} from '../api';
import { createDefaultParams } from '../presets';
import { validateConversionResponse } from '../validation';

describe('API client mock and live behavior', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('returns validated v2 fixtures in mock mode without calling fetch', async () => {
    const spy = vi.spyOn(globalThis, 'fetch');
    const health = await fetchHealth('mock');
    expect(health).toEqual(mockResponses.health);

    const palettes = await fetchPalettes('mock');
    expect(palettes.palettes).toHaveLength(4);
    expect(palettes.palettes.map((p) => p.id)).toEqual([
      'Pixel16-32',
      'Pixel16-Medieval-32',
      'Pixel16-DarkFantasy-32',
      'Adaptive Oklab K-Means',
    ]);
    expect(palettes.palettes[3].colors).toEqual([]);

    const gallery = await fetchPredefinedAvatars('mock');
    expect(gallery.avatars.length).toBeGreaterThanOrEqual(2);
    expect(gallery.avatars.some((a) => a.id === 'ledger-book')).toBe(true);
    expect(gallery.avatars.some((a) => a.id === 'copper-teapot')).toBe(true);

    const file = new File([new Uint8Array([1, 2, 3])], 'a.png', { type: 'image/png' });
    const avatarRes = await convertImage('mock', file, createDefaultParams('avatar'));
    expect(avatarRes.conversion.manifest.preset).toBe('avatar');
    expect(avatarRes.mockSampleDiffers).toBe(false);

    const modified = await convertImage('mock', file, {
      ...createDefaultParams('avatar'),
      theme_id: 'medieval',
    });
    expect(modified.mockSampleDiffers).toBe(true);

    const iconRes = await convertImage('mock', file, createDefaultParams('icon'));
    expect(iconRes.conversion.manifest.preset).toBe('icon');

    const sceneRes = await convertImage('mock', file, createDefaultParams('scene'));
    expect(sceneRes.conversion.manifest.preset).toBe('scene');
    expect(sceneRes.mockSampleDiffers).toBe(false);

    const sceneCover = await convertImage('mock', file, {
      ...createDefaultParams('scene'),
      framing: 'cover',
    });
    expect(sceneCover.mockSampleDiffers).toBe(true);

    expect(spy).not.toHaveBeenCalled();
  });

  it('surfaces live API errors without falling back to mocks', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify(mockResponses.errors['422']), {
        status: 422,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const file = new File([new Uint8Array([1])], 'a.png', { type: 'image/png' });
    await expect(convertImage('live', file, createDefaultParams('avatar'))).rejects.toMatchObject({
      name: 'ApiClientError',
      code: 'invalid_request',
      field: 'dither_strength',
      status: 422,
    });
  });

  it('surfaces network errors as ApiClientError', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(new TypeError('Failed to fetch'));
    await expect(fetchHealth('live')).rejects.toBeInstanceOf(ApiClientError);
  });

  it('rejects conversion payloads that break v2 invariant checks', () => {
    const broken = structuredClone(mockResponses.convert);
    broken.telemetry.zero_mixel_pass = false;
    expect(() => validateConversionResponse(broken)).toThrow(/Zero-Mixel/);

    const mismatch = structuredClone(mockResponses.convert);
    mismatch.telemetry.unique_colors = 3;
    expect(() => validateConversionResponse(mismatch)).toThrow(/Unique color count/);

    const badPng = structuredClone(mockResponses.convert);
    badPng.native_1x_png = 'not-base64';
    expect(() => validateConversionResponse(badPng)).toThrow(/native 1x PNG/);

    const badSubject = structuredClone(mockResponses.convert);
    badSubject.telemetry.subject = 'robot';
    expect(() => validateConversionResponse(badSubject)).toThrow(/subject/i);
  });
});
