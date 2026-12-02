import React from 'react';
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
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

test('organization demo save updates workspace and default ticket severity', async () => {
  render(<App />);
  fireEvent.click(screen.getByRole('button', {name: 'Organization'}));
  fireEvent.change(screen.getByLabelText('Organization name'), {target: {value: 'Northstar Demo Operations'}});
  fireEvent.change(screen.getByLabelText('Default ticket severity'), {target: {value: 'S2'}});
  fireEvent.click(screen.getByRole('button', {name: 'Save configuration'}));
  expect(await screen.findByText('Demo configuration saved for this session.')).toBeTruthy();
  expect(screen.getAllByText('Northstar Demo Operations').length).toBeGreaterThan(0);
  fireEvent.click(screen.getByRole('button', {name: 'New ticket'}));
  expect((screen.getByLabelText('Severity') as HTMLSelectElement).value).toBe('S2');
});

test('live organization conflict keeps draft and does not claim saved', async () => {
  const profile = {id:'organization-1',tenant_id:'northstar',display_name:'Northstar Parts',timezone:'UTC',default_severity:'S3',version:1};
  vi.stubGlobal('fetch', vi.fn(async (url: string, options: RequestInit) => {
    if (options.method === 'PUT') return {ok:false,status:409};
    return {ok:true,json:async () => url.endsWith('/organization') ? profile : url.endsWith('/me') ? {organization:'Northstar Parts',tenant_id:'northstar'} : url.endsWith('/services') ? {services:[],checked_at:null} : []};
  }));
  render(<App />);
  fireEvent.click(screen.getByRole('button', {name:'Connect local lab'}));
  fireEvent.change(screen.getByLabelText('Bootstrap token'),{target:{value:'a'.repeat(40)}});
  fireEvent.click(screen.getByRole('button',{name:'Connect'}));
  await screen.findByText('Connected to your local lab.');
  fireEvent.click(screen.getByRole('button',{name:'Organization'}));
  fireEvent.change(screen.getByLabelText('Organization name'),{target:{value:'Retain this draft'}});
  fireEvent.click(screen.getByRole('button',{name:'Save configuration'}));
  await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('changed'));
  expect((screen.getByLabelText('Organization name') as HTMLInputElement).value).toBe('Retain this draft');
  expect(screen.queryByText('Configuration saved to the local lab.')).toBeNull();
});

test('live organization save uses server version and updates workspace', async () => {
  const profile = {id:'organization-1',tenant_id:'northstar',display_name:'Northstar Parts',timezone:'UTC',default_severity:'S3',version:7};
  const fetcher = vi.fn(async (url: string, options: RequestInit) => {
    if (options.method === 'PUT') {
      const body=JSON.parse(String(options.body));
      expect(body.version).toBe(7); expect(body.tenant_id).toBeUndefined();
      return {ok:true,json:async () => ({...profile,...body,version:8})};
    }
    return {ok:true,json:async () => url.endsWith('/organization') ? profile : url.endsWith('/me') ? {organization:'Northstar Parts',tenant_id:'northstar'} : url.endsWith('/services') ? {services:[],checked_at:null} : []};
  });
  vi.stubGlobal('fetch',fetcher); render(<App />);
  fireEvent.click(screen.getByRole('button',{name:'Connect local lab'}));
  fireEvent.change(screen.getByLabelText('Bootstrap token'),{target:{value:'a'.repeat(40)}});
  fireEvent.click(screen.getByRole('button',{name:'Connect'}));
  await screen.findByText('Connected to your local lab.');
  fireEvent.click(screen.getByRole('button',{name:'Organization'}));
  fireEvent.change(screen.getByLabelText('Organization name'),{target:{value:'Northstar Live Operations'}});
  fireEvent.click(screen.getByRole('button',{name:'Save configuration'}));
  expect(await screen.findByText('Configuration saved to the local lab.')).toBeTruthy();
  expect(screen.getAllByText('Northstar Live Operations').length).toBeGreaterThan(0);
  expect(screen.getByText('Version 8')).toBeTruthy();
  fireEvent.click(screen.getByRole('button',{name:'Disconnect'}));
  expect(screen.queryByText('Configuration saved to the local lab.')).toBeNull();
});

test('connecting live clears demo configuration success', async () => {
  vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new Error('Unavailable')));
  render(<App />);
  fireEvent.click(screen.getByRole('button',{name:'Organization'}));
  fireEvent.click(screen.getByRole('button',{name:'Save configuration'}));
  await screen.findByText('Demo configuration saved for this session.');
  fireEvent.click(screen.getByRole('button',{name:'Connect local lab'}));
  fireEvent.change(screen.getByLabelText('Bootstrap token'),{target:{value:'a'.repeat(40)}});
  fireEvent.click(screen.getByRole('button',{name:'Connect'}));
  await screen.findByRole('alert');
  expect(screen.queryByText('Demo configuration saved for this session.')).toBeNull();
});

test('identity member sees tenant data but cannot change status or organization',async()=>{
 const profile={id:'org',tenant_id:'northstar',display_name:'Northstar Parts',timezone:'UTC',default_severity:'S3',version:1};
 const session={authenticated:true,token:async()=>'test-token',login:vi.fn(),logout:vi.fn()};
 vi.stubGlobal('fetch',vi.fn(async(url:string)=>({ok:true,json:async()=>url.endsWith('/me')?{auth_mode:'oidc',memberships:[{tenant_id:'northstar',role:'customer_member'}]}:url.endsWith('/tickets')?[]:url.endsWith('/organization')?profile:{services:[],checked_at:null}})));
 render(<App identity={session as never}/>);
 await screen.findByText(/OIDC access/);
 fireEvent.click(screen.getByRole('button',{name:'Organization'}));
 await screen.findByText('Organization workspace');
 expect((screen.getByRole('button',{name:'Save configuration'}) as HTMLButtonElement).disabled).toBe(true);
 expect(screen.queryByRole('button',{name:'Connect local lab'})).toBeNull();
});

test('late membership discovery cannot reconnect after signout',async()=>{
 let finish!:(value:unknown)=>void;
 const pending=new Promise(resolve=>{finish=resolve;});
 const fetch=vi.fn().mockReturnValueOnce(pending).mockImplementation(async(url:string)=>({ok:true,json:async()=>url.endsWith('/tickets')?[]:url.endsWith('/services')?{services:[],checked_at:null}:url.endsWith('/organization')?{tenant_id:'northstar',display_name:'Northstar Parts'}:{memberships:[]}}));vi.stubGlobal('fetch',fetch);
 const session={authenticated:true,token:async()=>'test-token',login:vi.fn(),logout:vi.fn().mockResolvedValue(undefined)};
 render(<App identity={session as never}/>);
 await waitFor(()=>expect(fetch).toHaveBeenCalledTimes(1));
 fireEvent.click(screen.getByRole('button',{name:'Sign out'}));
 await act(async()=>{finish({ok:true,json:async()=>({auth_mode:'oidc',memberships:[{tenant_id:'northstar',role:'customer_admin'}]})});await new Promise(resolve=>setTimeout(resolve,30));});
 expect(fetch).toHaveBeenCalledTimes(1);
});


test('topology shows the canonical TLS lab ingress', () => {
  render(<App />);
  expect(screen.getByText('LOCALHOST / HTTPS')).toBeTruthy();
  expect(screen.getByText('NGINX · :8443')).toBeTruthy();
  expect(screen.queryByText('NGINX · :8088')).toBeNull();
});


test('Kubernetes live topology identifies its9443 external gateway',async()=>{
 vi.stubGlobal('location',{origin:'https://localhost:9443',hash:''});
 const profile={id:'org',tenant_id:'northstar',display_name:'Northstar Parts',timezone:'UTC',default_severity:'S3',version:1};
 const session={authenticated:true,token:async()=>'test-token',login:vi.fn(),logout:vi.fn()};
 vi.stubGlobal('fetch',vi.fn(async(url:string)=>({ok:true,json:async()=>url.endsWith('/me')?{auth_mode:'oidc',memberships:[{tenant_id:'northstar',role:'customer_admin'}]}:url.endsWith('/tickets')?[]:url.endsWith('/organization')?profile:{services:[],checked_at:null}})));
 render(<App identity={session as never}/>);
 expect(await screen.findByText('NGINX · :9443')).toBeTruthy();
 expect(screen.queryByText('NGINX · :8443')).toBeNull();
});
