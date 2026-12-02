import React from 'react';
import {afterEach, expect, test, vi} from 'vitest';
import {cleanup, fireEvent, render, screen} from '@testing-library/react';
import OnboardingPanel from './OnboardingPanel';
import {LabClient} from './api';

afterEach(cleanup);
const organization={id:'org',tenant_id:'northstar',display_name:'Northstar Parts',timezone:'UTC',default_severity:'S3',version:1};
const state={organization,confirmed_version:null,accepted_version:null,accepted:false,checks:null,checked_at:null};

test('demo never offers real acceptance controls',()=>{
 render(<OnboardingPanel client={null} revision={1}/>);
 expect(screen.getByText(/Sign in as an assigned customer administrator/)).toBeTruthy();
 expect(screen.queryByRole('button',{name:'Run acceptance checks'})).toBeNull();
});

test('confirmation precedes measured acceptance and handoff',async()=>{
 const request=vi.fn(async(path:string,options?:RequestInit)=>{
  if(path.endsWith('/profile'))return {...state,organization:{...organization,version:2},confirmed_version:2};
  if(path.endsWith('/accept'))return {...state,organization:{...organization,version:2},confirmed_version:2,accepted_version:2,accepted:true,checks:{API:true,Redis:true},checked_at:'2026-12-02T12:00:00Z'};
  if(path.endsWith('/handoff'))return {organization,tenant_id:'northstar',accepted_version:2,checks:{API:true},checked_at:'2026-12-02T12:00:00Z',exercise_credit:false};
  return state;
 });
 render(<OnboardingPanel client={{request} as unknown as LabClient} revision={1}/>);
 const accept=await screen.findByRole('button',{name:'Run acceptance checks'});
 expect((accept as HTMLButtonElement).disabled).toBe(true);
 fireEvent.click(screen.getByRole('button',{name:'Confirm settings'}));
 await screen.findByText('Settings confirmed');
 fireEvent.click(screen.getByRole('button',{name:'Run acceptance checks'}));
 await screen.findByText('Acceptance passed');
 fireEvent.click(screen.getByRole('button',{name:'View handoff'}));
 expect(await screen.findByRole('region',{name:'Accepted customer handoff'})).toBeTruthy();
 expect(request.mock.calls.find(([path])=>path.endsWith('/accept'))?.[1]?.body).toBe('{"version":2}');
});

test('failed measured checks never offer a handoff',async()=>{
 const confirmed={...state,confirmed_version:1};
 const request=vi.fn(async(path:string)=>path.endsWith('/accept')?{...confirmed,checks:{Redis:false},checked_at:'2026-12-02T12:00:00Z'}:confirmed);
 render(<OnboardingPanel client={{request} as unknown as LabClient} revision={1}/>);
 fireEvent.click(await screen.findByRole('button',{name:'Run acceptance checks'}));
 expect(await screen.findByText('Acceptance needs attention')).toBeTruthy();
 expect(screen.queryByRole('button',{name:'View handoff'})).toBeNull();
});


test('loading does not claim confirmed settings',()=>{
 const request=vi.fn(()=>new Promise(()=>{}));
 render(<OnboardingPanel client={{request} as unknown as LabClient} revision={1}/>);
 expect(screen.queryByText('Settings confirmed')).toBeNull();
});

test('late response from prior workspace cannot replace current state',async()=>{
 let finish!:(value:unknown)=>void;
 const old={request:vi.fn(()=>new Promise(resolve=>{finish=resolve;}))} as unknown as LabClient;
 const current={request:vi.fn(async()=>({...state,organization:{...organization,tenant_id:'cedar',display_name:'Cedar Services'}}))} as unknown as LabClient;
 const {rerender}=render(<OnboardingPanel client={old} revision={1}/>);
 rerender(<OnboardingPanel client={current} revision={1}/>);
 await screen.findByDisplayValue('Cedar Services');
 finish(state);
 await new Promise(resolve=>setTimeout(resolve,0));
 expect(screen.queryByDisplayValue('Northstar Parts')).toBeNull();
});


test('pending acceptance does not claim a measured failure',async()=>{
 const confirmed={...state,confirmed_version:1,accepted:true,checks:{Redis:true},checked_at:'2026-12-02T12:00:00Z'};
 const request=vi.fn((path:string)=>path.endsWith('/accept')?new Promise(()=>{}):Promise.resolve(confirmed));
 render(<OnboardingPanel client={{request} as unknown as LabClient} revision={1}/>);
 fireEvent.click(await screen.findByRole('button',{name:'Run acceptance checks'}));
 expect(screen.queryByText('Acceptance needs attention')).toBeNull();
 expect(screen.getByText('Waiting for server')).toBeTruthy();
});
