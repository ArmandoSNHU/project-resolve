import { expect, test, vi } from 'vitest';
import { LabClient } from './api';

test('successful revocation accepts an empty204 response',async()=>{
 const json=vi.fn().mockRejectedValue(new Error('Empty body'));
 vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:true,status:204,json}));
 try {expect(await new LabClient('','synthetic').request('/api/v1/api-keys/fixture',{method:'DELETE'})).toBeUndefined();expect(json).not.toHaveBeenCalled();}
 finally {vi.unstubAllGlobals();}
});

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

test('identity request refreshes token and sends assigned tenant and support reason',async()=>{
 const token=vi.fn().mockResolvedValue('transient-test-token');
 const fetch=vi.fn().mockResolvedValue({ok:true,json:async()=>({})});vi.stubGlobal('fetch',fetch);
 try {
  const c=new LabClient('',token,'northstar','Synthetic investigation');
  await c.request('/api/v1/organization');
  expect(token).toHaveBeenCalled();
  expect(fetch.mock.calls[0][1].headers).toMatchObject({'Authorization':'Bearer transient-test-token','X-Resolve-Tenant':'northstar','X-Resolve-Support-Reason':'Synthetic investigation'});
 }finally{vi.unstubAllGlobals();}
});
