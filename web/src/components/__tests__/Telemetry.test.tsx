import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import mockResponses from '../../../../contracts/mock_responses.json';
import { ConvertControls } from '../ConvertControls';
import { PixelStage } from '../PixelStage';
import { RegistrationReceipt } from '../RegistrationReceipt';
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
    ['v1_deterministic', 'Renderer: Deterministic'],
    ['v2_neural', 'Renderer: Neural'],
    ['v1_fallback', 'Renderer: Deterministic (fallback)'],
  ])('renders engine_mode %s cleanly in PixelStage', (mode, expectedLabel) => {
    render(
      <PixelStage
        copy={COPY}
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
        screen.getByText(COPY.engineFallbackNote),
      ).toBeInTheDocument();
    } else {
      expect(
        screen.queryByText(COPY.engineFallbackNote),
      ).not.toBeInTheDocument();
    }
  });

  it('shows live health capability chips in StudioHeader', () => {
    render(
      <StudioHeader
        copy={COPY}
        apiMode="live"
        onApiModeChange={vi.fn()}
        health={{ yunet: true, cutout: false, nafnet_student_v2: true }}
        healthError={null}
        healthLoading={false}
        onRetryHealth={vi.fn()}
      />,
    );

    expect(screen.getByTestId('health-cap-yunet')).toHaveAttribute('data-active', 'true');
    expect(screen.getByTestId('health-cap-yunet')).toHaveTextContent('Face crop: On');
    expect(screen.getByTestId('health-cap-cutout')).toHaveAttribute('data-active', 'false');
    expect(screen.getByTestId('health-cap-v2')).toHaveAttribute('data-active', 'true');
  });

  it('hides inapplicable controls and renders a single palette picker per preset', () => {
    const onPaletteChange = vi.fn();
    const { container, rerender } = render(
      <ConvertControls
        copy={COPY}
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

    expect(container.querySelector('#palette-select')).toBeNull();
    expect(container.querySelector('#dither-range')).toBeNull();
    expect(container.querySelector('#face-crop-switch')).not.toBeNull();
    expect(container.querySelector('#remove-bg-switch')).not.toBeNull();
    expect(container.querySelector('#sel-out-switch')).not.toBeNull();
    expect(screen.queryByText(/Endesga|DawnBringer|Sweetie/i)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: '32×32 Mini' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '48×48 Standard' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect(screen.getByRole('button', { name: '64×64 Detailed' })).toBeInTheDocument();
    expect(screen.getByTestId('palette-option-adaptive')).toHaveAttribute('aria-pressed', 'true');
    screen.getByTestId('palette-option-duokhata').click();
    expect(onPaletteChange).toHaveBeenCalledWith('DuoKhata-32');
    expect(screen.getByText(/Face crop: On/i)).toBeInTheDocument();
    expect(screen.getByText(/Cutout: On/i)).toBeInTheDocument();

    rerender(
      <ConvertControls
        copy={COPY}
        params={createDefaultParams('icon')}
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
    expect(container.querySelector('#face-crop-switch')).toBeNull();
    expect(container.querySelector('#sel-out-switch')).toBeNull();
    expect(container.querySelector('#dither-range')).toBeNull();
    expect(container.querySelector('#remove-bg-switch')).not.toBeNull();
    expect(screen.getByText('Studio 32')).toBeInTheDocument();
    expect(screen.getByText('#0E1326')).toBeInTheDocument();

    rerender(
      <ConvertControls
        copy={COPY}
        params={createDefaultParams('scene')}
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
    expect(container.querySelector('#face-crop-switch')).toBeNull();
    expect(container.querySelector('#remove-bg-switch')).toBeNull();
    expect(container.querySelector('#sel-out-switch')).toBeNull();
    expect(container.querySelector('#dither-range')).not.toBeNull();
  });

  it('uses solid backdrop on opaque scenes and shows crop hint when aspect differs from 16:9', () => {
    const scene = mockResponses.convertScene as unknown as ConversionResponse;
    render(
      <PixelStage
        copy={COPY}
        apiMode="live"
        originalUrl="blob:source"
        fileDimensions={{ width: 768, height: 768 }}
        result={{ conversion: scene, source: 'live', mockSampleDiffers: false }}
        invalidated={false}
        isConverting={false}
        error={null}
        zoom="fit"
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

    expect(screen.getByTestId('pixel-output-viewport')).toHaveAttribute('data-backdrop', 'solid');
    expect(screen.getByText(/Center-cropped to 16:9 from 768×768/i)).toBeInTheDocument();
  });

  it.each<['32x32' | '48x48' | '64x64', string]>([
    ['32x32', '64px'],
    ['48x48', '48px'],
    ['64x64', '64px'],
  ])('fits %s receipt avatar inside its 96px circle without clipping', (grid, expectedPx) => {
    render(
      <RegistrationReceipt
        copy={COPY}
        payload={{
          kind: 'predefined',
          avatar_id: 'lantern',
          name: 'Dhaba Lantern',
          grid_size: grid,
          palette: 'DuoKhata-32',
          asset_url: '/assets/predefined-avatars/lantern.png',
          badge: 'parchment',
        }}
        onReset={vi.fn()}
      />,
    );

    const img = screen.getByAltText('Dhaba Lantern');
    expect(img).toHaveStyle({ width: expectedPx, height: expectedPx });
  });
});
