import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { App } from '../App';

describe('Pixel16 Studio App', () => {
  it('converts a photo in mock mode and dispatches pixel16:avatar-selected', async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    const eventListener = vi.fn();
    window.addEventListener('pixel16:avatar-selected', eventListener);
    const { container } = render(<App initialMode="mock" onConfirmAvatar={onConfirm} />);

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

    await user.click(screen.getByRole('button', { name: /Use as Avatar/i }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    expect(eventListener).toHaveBeenCalledTimes(1);
    expect(onConfirm.mock.calls[0][0]).toMatchObject({
      kind: 'custom',
      preset: 'avatar',
      grid_size: '48x48',
    });
    expect(screen.getByText('Avatar selected')).toBeInTheDocument();
    window.removeEventListener('pixel16:avatar-selected', eventListener);
  });

  it('switches to gallery tab and confirms a de-branded avatar without calling fetch', async () => {
    const spy = vi.spyOn(globalThis, 'fetch');
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    render(<App initialMode="mock" onConfirmAvatar={onConfirm} />);

    await user.click(screen.getByRole('tab', { name: 'Choose an avatar' }));

    await waitFor(() => {
      expect(screen.getAllByRole('radio')).toHaveLength(6);
    });
    expect(screen.getByRole('radio', { name: 'Chai Cup' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Ledger Book' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Copper Teapot' })).toBeInTheDocument();

    await user.click(screen.getByRole('radio', { name: 'Ledger Book' }));
    await user.click(screen.getByRole('button', { name: /Use as Avatar/i }));

    expect(onConfirm).toHaveBeenCalledWith(
      expect.objectContaining({
        kind: 'predefined',
        avatar_id: 'ledger-book',
        palette: 'Pixel16-32',
      }),
    );
    expect(spy).not.toHaveBeenCalled();
    spy.mockRestore();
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

  it('renders English-only UI without brand or dev-facing copy', async () => {
    const { container } = render(<App initialMode="mock" />);

    expect(await screen.findByText('MOCK MODE')).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: 'Language' })).not.toBeInTheDocument();
    expect(document.documentElement.dir).not.toBe('rtl');
    expect(container.textContent).not.toMatch(/DuoKhata|\/api\/v1\/|127\.0\.0\.1|FastAPI/i);
  });
});
