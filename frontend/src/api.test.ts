import { expect, test, vi } from 'vitest';
import { LabClient } from './api';

test('bootstrap tokens cannot be sent to external origins', () => {
  expect(() => new LabClient('https://untrusted.example', 'secret')).toThrow(/same-origin/);
});

test('reject credential-bearing or ambiguous API URLs', () => {
  expect(() => new LabClient('http://user:password@localhost', 'secret')).toThrow();
  expect(() => new LabClient('/api?token=bad', 'secret')).toThrow();
});

test('Pages demo cannot send a bootstrap token to its hosting origin', () => {
  vi.stubGlobal('location', {origin: 'https://armandosnhu.github.io'});
  try { expect(() => new LabClient('', 'secret')).toThrow(/local dashboard/); }
  finally { vi.unstubAllGlobals(); }
});
