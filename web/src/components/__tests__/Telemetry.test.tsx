import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import mockResponses from '../../../../contracts/mock_responses.json';
import { ConvertControls } from '../ConvertControls';
import { PixelStage } from '../PixelStage';
import { StudioHeader } from '../StudioHeader';
import { getBundledPalettes } from '../../lib/api';
import { COPY } from '../../lib/i18n';
import { createDefaultParams } from '../../lib/presets';
import type { ConversionResponse, EngineMode } from '../../lib/types';

function makeConvertResult(mode: EngineMode) {
  const base = mockResponses.convert as unknown as ConversionResponse;
  return {
    conversion: {
      ...base,
      telemetry: { ...base.telemetry, engine_mode: mode },
    },
    source: 'live' as const,
    mockSampleDiffers: false,
  };
}

describe('M7 telemetry and palette gating', () => {
  it.each<[EngineMode, string]>([
    ['v1_deterministic', 'Engine: v1 deterministic'],
    ['v2_neural', 'Engine: v2 neural'],
    ['v1_fallback', 'Engine: v1 fallback'],
  ])('renders engine_mode %s cleanly in PixelStage', (mode, expectedLabel) => {
    render(
      <PixelStage
        copy={COPY.en}
        apiMode="live"
        originalUrl={null}
        result={makeConvertResult(mode)}
        invalidated={false}
        isConverting={false}
        error={null}
        zoom={4}
        matte="cream"
        badge="parchment"
        onZoomChange={vi.fn()}
        onMatteChange={vi.fn()}
        onBadgeChange={vi.fn()}
        onRetry={vi.fn()}
        onOpenGallery={vi.fn()}
        onSwitchToMock={vi.fn()}
        onConfirmCustom={vi.fn()}
      />,
    );

    const badge = screen.getByTestId('telemetry-engine-mode');
    expect(badge).toHaveTextContent(expectedLabel);
    expect(badge).toHaveAttribute('data-engine-mode', mode);
    if (mode === 'v1_fallback') {
      expect(
        screen.getByText(COPY.en.engineFallbackNote),
      ).toBeInTheDocument();
    } else {
      expect(
        screen.queryByText(COPY.en.engineFallbackNote),
      ).not.toBeInTheDocument();
    }
  });

  it('shows live health capability chips in StudioHeader', () => {
    render(
      <StudioHeader
        copy={COPY.en}
        locale="en"
        onLocaleChange={vi.fn()}
        apiMode="live"
        onApiModeChange={vi.fn()}
        health={{ yunet: true, cutout: false, nafnet_student_v2: true }}
        healthError={null}
        healthLoading={false}
        onRetryHealth={vi.fn()}
      />,
    );

    expect(screen.getByTestId('health-cap-yunet')).toHaveAttribute('data-active', 'true');
    expect(screen.getByTestId('health-cap-yunet')).toHaveTextContent('YuNet face-crop: Active');
    expect(screen.getByTestId('health-cap-cutout')).toHaveAttribute('data-active', 'false');
    expect(screen.getByTestId('health-cap-v2')).toHaveAttribute('data-active', 'true');
  });

  it('disables restricted reference palettes and shows avatar grid presets in ConvertControls', () => {
    const onPaletteChange = vi.fn();
    render(
      <ConvertControls
        copy={COPY.en}
        params={createDefaultParams('avatar')}
        palettes={getBundledPalettes().palettes}
        health={{ yunet: true, cutout: true, nafnet_student_v2: false }}
        apiMode="live"
        hasFile={true}
        isConverting={false}
        onPresetChange={vi.fn()}
        onParamsChange={vi.fn()}
        onPaletteChange={onPaletteChange}
        onConvert={vi.fn()}
      />,
    );

    const select = screen.getByLabelText('Palette') as HTMLSelectElement;
    const option = (val: string) =>
      select.querySelector(`option[value="${val}"]`) as HTMLOptionElement;

    expect(option('DuoKhata-32').disabled).toBe(false);
    expect(option('Adaptive Oklab K-Means').disabled).toBe(false);
    expect(option('Endesga 32').disabled).toBe(true);
    expect(option('DawnBringer 32').disabled).toBe(true);
    expect(option('Sweetie 16').disabled).toBe(true);
    expect(screen.getByRole('button', { name: '32×32 (Mini)' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '48×48 (Avatar — Default)' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect(screen.getByRole('button', { name: '64×64 (Detailed Portrait)' })).toBeInTheDocument();
    expect(screen.getByTestId('palette-quick-adaptive')).toHaveAttribute('aria-pressed', 'true');
    screen.getByTestId('palette-quick-duokhata').click();
    expect(onPaletteChange).toHaveBeenCalledWith('DuoKhata-32');
    expect(screen.getByText(/YuNet face-crop: Active/i)).toBeInTheDocument();
    expect(screen.getByText(/Cutout: Active/i)).toBeInTheDocument();
  });
});
