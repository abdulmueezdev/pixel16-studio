import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import mockResponses from '../../../../contracts/mock_responses.json';
import { ConvertControls } from '../ConvertControls';
import { PixelStage } from '../PixelStage';
import { StudioHeader } from '../StudioHeader';
import { getBundledPalettes } from '../../lib/api';
import { COPY } from '../../lib/i18n';
import { createDefaultParams } from '../../lib/presets';
import type { ConversionResponse, EngineMode, SubjectKind } from '../../lib/types';

function makeConvertResult(mode: EngineMode, subject: SubjectKind = 'unknown') {
  const base = mockResponses.convert as unknown as ConversionResponse;
  return {
    conversion: {
      ...base,
      telemetry: { ...base.telemetry, engine_mode: mode, subject },
    },
    source: 'live' as const,
    mockSampleDiffers: false,
  };
}

describe('Wave 3 controls, preview, and telemetry', () => {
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
        framing="contain"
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
        onSwitchToMock={vi.fn()}
      />,
    );

    const badge = screen.getByTestId('telemetry-engine-mode');
    expect(badge).toHaveTextContent(expectedLabel);
    expect(badge).toHaveAttribute('data-engine-mode', mode);
    if (mode === 'v1_fallback') {
      expect(screen.getByText(COPY.engineFallbackNote)).toBeInTheDocument();
    } else {
      expect(screen.queryByText(COPY.engineFallbackNote)).not.toBeInTheDocument();
    }
  });

  it.each<[SubjectKind, string]>([
    ['human', 'Subject: Human'],
    ['character', 'Subject: Character'],
    ['unknown', 'Subject: Unknown'],
  ])('renders subject chip %s with aria-live polite', (subject, label) => {
    render(
      <PixelStage
        copy={COPY}
        apiMode="live"
        originalUrl={null}
        framing="contain"
        result={makeConvertResult('v1_deterministic', subject)}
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
        onSwitchToMock={vi.fn()}
      />,
    );

    const chip = screen.getByTestId('telemetry-subject');
    expect(chip).toHaveTextContent(label);
    expect(chip).toHaveAttribute('aria-live', 'polite');
    expect(chip).toHaveAttribute('data-subject', subject);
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

  it('renders 4 v2 palettes, theme picker, scale 2/3/4/8, and scene-only framing toggle', () => {
    const onPaletteChange = vi.fn();
    const onParamsChange = vi.fn();
    const { container, rerender } = render(
      <ConvertControls
        copy={COPY}
        params={createDefaultParams('avatar')}
        palettes={getBundledPalettes().palettes}
        health={{ yunet: true, cutout: true, nafnet_student_v2: false }}
        apiMode="live"
        hasFile={true}
        gridError={null}
        isConverting={false}
        onPresetChange={vi.fn()}
        onParamsChange={onParamsChange}
        onPaletteChange={onPaletteChange}
        onGridErrorChange={vi.fn()}
        onConvert={vi.fn()}
      />,
    );

    expect(container.querySelector('#dither-range')).toBeNull();
    expect(screen.queryByTestId('framing-option-contain')).toBeNull();
    expect(screen.getByTestId('theme-option-none')).toHaveAttribute('aria-pressed', 'true');
    screen.getByTestId('theme-option-medieval').click();
    expect(onParamsChange).toHaveBeenCalledWith({ theme_id: 'medieval' });

    expect(screen.getByTestId('palette-option-pixel16')).toBeInTheDocument();
    expect(screen.getByTestId('palette-option-medieval')).toBeInTheDocument();
    expect(screen.getByTestId('palette-option-darkfantasy')).toBeInTheDocument();
    expect(screen.getByTestId('palette-option-adaptive')).toHaveAttribute('aria-pressed', 'true');
    screen.getByTestId('palette-option-pixel16').click();
    expect(onPaletteChange).toHaveBeenCalledWith('Pixel16-32');

    expect(screen.getByTestId('scale-option-2')).toBeInTheDocument();
    expect(screen.getByTestId('scale-option-3')).toBeInTheDocument();
    expect(screen.getByTestId('scale-option-4')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByTestId('scale-option-8')).toBeInTheDocument();

    rerender(
      <ConvertControls
        copy={COPY}
        params={createDefaultParams('icon')}
        palettes={getBundledPalettes().palettes}
        health={{ yunet: true, cutout: true, nafnet_student_v2: false }}
        apiMode="live"
        hasFile={true}
        gridError={null}
        isConverting={false}
        onPresetChange={vi.fn()}
        onParamsChange={onParamsChange}
        onPaletteChange={onPaletteChange}
        onGridErrorChange={vi.fn()}
        onConvert={vi.fn()}
      />,
    );
    expect(container.querySelector('#face-crop-switch')).toBeNull();
    expect(container.querySelector('#sel-out-switch')).toBeNull();
    expect(screen.queryByTestId('framing-option-contain')).toBeNull();
    expect(screen.getByTestId('palette-option-pixel16')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText('#0E1326')).toBeInTheDocument();

    rerender(
      <ConvertControls
        copy={COPY}
        params={createDefaultParams('scene')}
        palettes={getBundledPalettes().palettes}
        health={{ yunet: true, cutout: true, nafnet_student_v2: false }}
        apiMode="live"
        hasFile={true}
        gridError={null}
        isConverting={false}
        onPresetChange={vi.fn()}
        onParamsChange={onParamsChange}
        onPaletteChange={onPaletteChange}
        onGridErrorChange={vi.fn()}
        onConvert={vi.fn()}
      />,
    );
    expect(container.querySelector('#face-crop-switch')).toBeNull();
    expect(container.querySelector('#remove-bg-switch')).toBeNull();
    expect(container.querySelector('#sel-out-switch')).toBeNull();
    expect(container.querySelector('#dither-range')).not.toBeNull();
    expect(screen.getByTestId('framing-option-contain')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByTestId('framing-option-cover')).toHaveAttribute('aria-pressed', 'false');
  });

  it('shows Fit vs Fill aspect hint on opaque scenes', () => {
    const scene = mockResponses.convertScene as unknown as ConversionResponse;
    const { rerender } = render(
      <PixelStage
        copy={COPY}
        apiMode="live"
        originalUrl="blob:source"
        fileDimensions={{ width: 768, height: 768 }}
        framing="contain"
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
        onSwitchToMock={vi.fn()}
      />,
    );

    expect(screen.getByTestId('pixel-output-viewport')).toHaveAttribute('data-backdrop', 'solid');
    expect(screen.getByText(/Whole image preserved inside 256×144 from 768×768/i)).toBeInTheDocument();

    rerender(
      <PixelStage
        copy={COPY}
        apiMode="live"
        originalUrl="blob:source"
        fileDimensions={{ width: 768, height: 768 }}
        framing="cover"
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
        onSwitchToMock={vi.fn()}
      />,
    );
    expect(screen.getByText(/Center-cropped to 256×144 from 768×768/i)).toBeInTheDocument();
  });

  it.each(['32x32', '48x48', '64x64', '96x64'])(
    'scales %s circle preview sprite to 92%% object-contain inside circle',
    (grid) => {
      const base = mockResponses.convert as unknown as ConversionResponse;
      render(
        <PixelStage
          copy={COPY}
          apiMode="live"
          originalUrl="blob:source"
          framing="contain"
          result={{
            conversion: {
              ...base,
              manifest: { ...base.manifest, grid_size: grid },
            },
            source: 'live',
            mockSampleDiffers: false,
          }}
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
          onSwitchToMock={vi.fn()}
        />,
      );

      const circle = screen.getByTestId('avatar-circle-preview');
      expect(circle).toHaveClass('size-32');
      const img = screen.getByAltText('Circular avatar preview');
      expect(img).toHaveClass('size-[92%]', 'object-contain', 'pixel-art');
    },
  );
});
