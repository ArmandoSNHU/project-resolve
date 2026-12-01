import React from 'react';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import App from './App';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
beforeEach(() => { location.hash = ''; });

test('dialog closes with escape and returns focus', () => {
  render(<App />);
  const opener = screen.getByRole('button', { name: 'New ticket' });
  opener.focus();
  fireEvent.click(opener);
  fireEvent.keyDown(document, { key: 'Escape' });
  expect(screen.queryByRole('dialog')).toBeNull();
  expect(document.activeElement).toBe(opener);
});

test('demo is explicit and never claims completed exercises', () => {
  render(<App />);
  expect(screen.getAllByText(/Demo workspace/i).length).toBeGreaterThan(0);
  expect(screen.getByText('No verified runs yet')).toBeTruthy();
});

test('ticket search and creation work in demo', async () => {
  render(<App />);
  fireEvent.click(screen.getByRole('button', { name: 'New ticket' }));
  fireEvent.change(screen.getByLabelText('Ticket title'), { target: { value: 'Check the order receiver' } });
  fireEvent.click(screen.getByRole('button', { name: 'Create ticket' }));
  expect(await screen.findByText('Check the order receiver')).toBeTruthy();
  fireEvent.change(screen.getByLabelText('Search tickets'), { target: { value: 'nothing-matches' } });
  expect(screen.getByText('No tickets match your search.')).toBeTruthy();
});

test('live errors do not silently become demo data', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Unavailable')));
  render(<App />);
  fireEvent.click(screen.getByRole('button', { name: 'Connect local lab' }));
  fireEvent.change(screen.getByLabelText('Bootstrap token'), { target: { value: 'a'.repeat(40) } });
  fireEvent.click(screen.getByRole('button', { name: 'Connect' }));
  await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('Unavailable'));
  expect(screen.queryByText('Partner delivery needs investigation')).toBeNull();
});

test('successful creation is acknowledged even if the following refresh fails', async () => {
  let created = false;
  vi.stubGlobal('fetch', vi.fn(async (url: string, options: RequestInit) => {
    if (options.method === 'POST') { created = true; return {ok: true, json: async () => ({id: 'saved-ticket', title: 'Saved once'})}; }
    if (created) throw new Error('Refresh unavailable');
    return {ok: true, json: async () => url.endsWith('/me') ? {organization: 'Northstar Parts', tenant_id: 'northstar'} : url.endsWith('/services') ? {checked_at: new Date().toISOString(), services: [{name: 'API', status: 'healthy'}]} : []};
  }));
  render(<App />);
  fireEvent.click(screen.getByRole('button', {name: 'Connect local lab'}));
  fireEvent.change(screen.getByLabelText('Bootstrap token'), {target: {value: 'a'.repeat(40)}});
  fireEvent.click(screen.getByRole('button', {name: 'Connect'}));
  await screen.findByText('Connected to your local lab.');
  fireEvent.click(screen.getByRole('button', {name: 'New ticket'}));
  fireEvent.change(screen.getByLabelText('Ticket title'), {target: {value: 'Saved once'}});
  fireEvent.click(screen.getByRole('button', {name: 'Create ticket'}));
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
  expect(screen.getByRole('status').textContent).toContain('Ticket created');
  expect(screen.getByText('No current readings available')).toBeTruthy();
});
