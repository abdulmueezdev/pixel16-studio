import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { App } from '../App';

describe('Pixel16 Studio App', () => {
  it('converts a photo in mock mode and confirms custom registration avatar', async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    const { container } = render(<App initialMode="mock" onConfirmAvatar={onConfirm} />);

    expect(screen.getByText('MOCK MODE')).toBeInTheDocument();

    const input = container.querySelector('#photo-upload') as HTMLInputElement;
    const file = new File([new Uint8Array([137, 80, 78, 71])], 'portrait.png', {
      type: 'image/png',
    });
    await user.upload(input, file);

    await user.click(screen.getByRole('button', { name: /Convert to 16-Bit/i }));

    await waitFor(() => {
      expect(screen.getByText('Zero-Mixel PASS')).toBeInTheDocument();
    });
    expect(screen.getByText('Binary Alpha PASS')).toBeInTheDocument();
    expect(screen.getByText('Colors 15/16')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Use as Registration Avatar/i }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    expect(onConfirm.mock.calls[0][0]).toMatchObject({
      kind: 'custom',
      preset: 'avatar',
      grid_size: '48x48',
    });
    expect(screen.getByText('Registration avatar confirmed')).toBeInTheDocument();
  });

  it('switches to gallery tab and confirms a predefined avatar without calling fetch', async () => {
    const spy = vi.spyOn(globalThis, 'fetch');
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    render(<App initialMode="mock" onConfirmAvatar={onConfirm} />);

    await user.click(screen.getByRole('tab', { name: 'Choose an avatar' }));

    await waitFor(() => {
      expect(screen.getByRole('radio', { name: /Chai Kulhad/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole('radio', { name: /Dhaba Lantern/i }));
    await user.click(screen.getByRole('button', { name: /Use as Registration Avatar/i }));

    expect(onConfirm).toHaveBeenCalledWith(
      expect.objectContaining({
        kind: 'predefined',
        avatar_id: 'lantern',
      }),
    );
    expect(spy).not.toHaveBeenCalled();
    spy.mockRestore();
  });

  it('toggles Urdu RTL direction cleanly', async () => {
    const user = userEvent.setup();
    render(<App initialMode="mock" />);

    await user.click(screen.getByRole('button', { name: 'اردو' }));
    expect(document.documentElement.dir).toBe('rtl');
    expect(document.documentElement.lang).toBe('ur');
  });
});
