import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { App } from '../App';

describe('Pixel16 Studio App', () => {
  it('renders single converter view without tabs, gallery, or registration UI', async () => {
    render(<App initialMode="mock" />);

    expect(await screen.findByText('MOCK MODE')).toBeInTheDocument();
    expect(screen.queryByRole('tab')).not.toBeInTheDocument();
    expect(screen.queryByRole('tablist')).not.toBeInTheDocument();
    expect(screen.queryByText(/Choose an avatar/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Use as Avatar/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Avatar selected/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Built-in pixel avatars/i)).not.toBeInTheDocument();
  });

  it('converts a photo in mock mode and displays telemetry and circle preview', async () => {
    const user = userEvent.setup();
    const { container } = render(<App initialMode="mock" />);

    expect(screen.getByText('MOCK MODE')).toBeInTheDocument();

    const input = container.querySelector('#photo-upload') as HTMLInputElement;
    const file = new File([new Uint8Array([137, 80, 78, 71])], 'portrait.png', {
      type: 'image/png',
    });
    await user.upload(input, file);
    expect(screen.getByText(/Image ready\./i)).toBeInTheDocument();
    expect(screen.queryByText(/Settings changed\./i)).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Convert to 16-Bit/i }));

    await waitFor(() => {
      expect(screen.getByText('Zero-Mixel PASS')).toBeInTheDocument();
    });
    expect(screen.getByText('Binary Alpha PASS')).toBeInTheDocument();
    expect(screen.getByText('Colors 15/16')).toBeInTheDocument();
    expect(screen.getByTestId('telemetry-subject')).toHaveTextContent('Subject: Unknown');
    expect(screen.getByTestId('avatar-circle-preview')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Use as Avatar/i })).not.toBeInTheDocument();
  });

  it('blocks conversion when custom grid exceeds 512px', async () => {
    const user = userEvent.setup();
    const { container } = render(<App initialMode="mock" />);

    const input = container.querySelector('#photo-upload') as HTMLInputElement;
    const file = new File([new Uint8Array([137, 80, 78, 71])], 'portrait.png', {
      type: 'image/png',
    });
    await user.upload(input, file);

    const widthInput = screen.getByTestId('custom-grid-width');
    await user.clear(widthInput);
    await user.type(widthInput, '513');

    expect(screen.getByTestId('custom-grid-error')).toHaveTextContent(/8 and 512/);
    expect(screen.getByRole('button', { name: /Convert to 16-Bit/i })).toBeDisabled();
  });

  it('renders English-only converter copy without brand, registration, or dev-facing strings', async () => {
    const { container } = render(<App initialMode="mock" />);

    expect(await screen.findByText('MOCK MODE')).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: 'Language' })).not.toBeInTheDocument();
    expect(document.documentElement.dir).not.toBe('rtl');
    expect(container.textContent).not.toMatch(
      /DuoKhata|registration|Use as Avatar|Choose an avatar|server gallery|\/api\/v1\/|127\.0\.0\.1|FastAPI/i,
    );
  });
});
