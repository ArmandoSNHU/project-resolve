import React from 'react';
import {afterEach,expect,test,vi} from 'vitest';
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import IntegrationsPanel from './IntegrationsPanel';
import {LabClient} from './api';
afterEach(cleanup);
const fixture={id:'fixture-id',name:'Partner connector',scopes:['tickets:read'],created_at:'2026-12-02T12:00:00Z',expires_at:'2027-01-01T12:00:00Z',revoked_at:null};
test('demo does not offer real key creation',()=>{
 render(<IntegrationsPanel client={null}/>);
 expect(screen.queryByRole('button',{name:'Create API key'})).toBeNull();
 expect(screen.getByText(/Sign in as an assigned customer administrator/)).toBeTruthy();
});
test('create shows credential once and revoke refreshes metadata',async()=>{
 let created=false,revoked=false;
 const request=vi.fn(async(_path:string,options?:RequestInit)=>{
  if(options?.method==='POST'){created=true;return {...fixture,key:'synthetic-once-only-value'};}
  if(options?.method==='DELETE'){revoked=true;return undefined;}
  return created?[{...fixture,revoked_at:revoked?'2026-12-02T13:00:00Z':null}]:[];
 });
 render(<IntegrationsPanel client={{request} as unknown as LabClient}/>);
 await screen.findByText('No API keys in this workspace.');
 fireEvent.change(screen.getByLabelText('Key name'),{target:{value:'Partner connector'}});
 fireEvent.click(screen.getByRole('button',{name:'Create API key'}));
 const secret=await screen.findByLabelText('New API key');expect((secret as HTMLInputElement).value).toBe('synthetic-once-only-value');
 expect(localStorage.length).toBe(0);expect(sessionStorage.length).toBe(0);
 fireEvent.click(screen.getByRole('button',{name:'Dismiss credential'}));
 expect(screen.queryByLabelText('New API key')).toBeNull();
 fireEvent.click(await screen.findByRole('button',{name:'Revoke Partner connector'}));
 expect(await screen.findByText('Revoked')).toBeTruthy();
});
test('failed creation does not claim success or expose server errors',async()=>{
 const request=vi.fn(async(_path:string,options?:RequestInit)=>{if(options?.method)throw Error('untrusted response');return [];});
 render(<IntegrationsPanel client={{request} as unknown as LabClient}/>);
 await screen.findByText('No API keys in this workspace.');
 fireEvent.change(screen.getByLabelText('Key name'),{target:{value:'Partner'}});
 fireEvent.click(screen.getByRole('button',{name:'Create API key'}));
 expect(await screen.findByRole('alert')).toBeTruthy();
 expect(screen.queryByLabelText('New API key')).toBeNull();expect(screen.queryByText('untrusted response')).toBeNull();
});
test('late secret from previous workspace is discarded',async()=>{
 let finish!:(value:unknown)=>void;
 const request=vi.fn((_path:string,options?:RequestInit)=>options?.method==='POST'?new Promise(resolve=>{finish=resolve;}):Promise.resolve([]));
 const {rerender}=render(<IntegrationsPanel client={{request} as unknown as LabClient}/>);
 await screen.findByText('No API keys in this workspace.');
 fireEvent.change(screen.getByLabelText('Key name'),{target:{value:'Partner'}});
 fireEvent.click(screen.getByRole('button',{name:'Create API key'}));
 rerender(<IntegrationsPanel client={null}/>);
 finish({...fixture,key:'stale-secret'});
 await waitFor(()=>expect(screen.queryByLabelText('New API key')).toBeNull());
});
