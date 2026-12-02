import React, {useEffect, useRef, useState} from 'react';
import {LabClient, type Organization, type OrganizationInput} from './api';
import OrganizationPanel from './OrganizationPanel';

type Progress = {organization:Organization; confirmed_version:number|null; accepted_version:number|null; accepted:boolean; checks:Record<string,boolean>|null; checked_at:string|null};
type Handoff = {tenant_id:string; organization:Organization; accepted_version:number; checked_at:string; checks:Record<string,boolean>; exercise_credit:false};

export default function OnboardingPanel({client,revision,onConfirmed}: {client:LabClient|null;revision:number;onConfirmed?:()=>void}) {
  const [state,setState]=useState<Progress|null>(null);
  const [handoff,setHandoff]=useState<Handoff|null>(null);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [reload,setReload]=useState(0);
  const generation=useRef(0);
  useEffect(()=>{
    const current=++generation.current;
    setState(null);setHandoff(null);setError('');setBusy(!!client);
    if(client)client.request<Progress>('/api/v1/onboarding').then(value=>{
      if(current===generation.current)setState(value);
    }).catch(()=>{if(current===generation.current)setError('Onboarding could not be loaded. Check your administrator access and service readiness.');})
      .finally(()=>{if(current===generation.current)setBusy(false);});
    return ()=>{generation.current++;};
  },[client,revision,reload]);
  if(!client)return <section className="panel training"><span className="eyebrow">CUSTOMER ONBOARDING</span><h2>From configuration to acceptance.</h2><p>Sign in as an assigned customer administrator to confirm settings, run real checks and receive a saved handoff. Demo mode does not record acceptance or exercise completion.</p></section>;
  async function update(path:string,body:unknown) {
    if(!client)return;
    const current=generation.current;setBusy(true);setError('');setHandoff(null);
    setState(previous=>previous && {...previous,accepted:false});
    try {
      const next=await client.request<Progress>(path,{method:path.endsWith('/profile')?'PUT':'POST',body:JSON.stringify(body)});
      if(current===generation.current){setState(next);if(path.endsWith('/profile'))onConfirmed?.();}
    } catch {
      if(current===generation.current)setError('The operation was not confirmed. Reload onboarding and review the current settings before retrying.');
    } finally {if(current===generation.current)setBusy(false);}
  }
  async function showHandoff() {
    if(!client)return;
    const current=generation.current;setBusy(true);setError('');setHandoff(null);
    try {
      const value=await client.request<Handoff>('/api/v1/onboarding/handoff');
      if(current===generation.current)setHandoff(value);
    } catch {
      if(current===generation.current){setState(previous=>previous && {...previous,accepted:false});setError('Acceptance is no longer current. Reload onboarding and run the checks again.');}
    } finally {if(current===generation.current)setBusy(false);}
  }
  const confirmed=!!state && state.confirmed_version===state.organization.version;
  return <div className="onboarding-workspace">
    <section className="panel onboarding-summary"><div className="panel-header"><div><span className="eyebrow">IMPLEMENTATION / CUSTOMER ACCEPTANCE</span><h2>Bring your workspace online.</h2></div><button disabled={busy} onClick={()=>setReload(value=>value+1)}>Reload onboarding</button></div>
      <ol className="onboarding-steps"><li><span>01</span><strong>{confirmed?'Settings confirmed':'Confirm settings'}</strong><small>Review the customer profile</small></li><li><span>02</span><strong>{busy?'Waiting for server':state?.accepted?'Acceptance passed':state?.checks?'Acceptance needs attention':'Run measured checks'}</strong><small>Identity, data and dependencies</small></li><li><span>03</span><strong>Customer handoff</strong><small>Evidence for the accepted version</small></li></ol>
      {error && <p className="error" role="alert">{error}</p>}
      {!state && <p className="empty">{busy?'Loading onboarding…':'No onboarding state loaded.'}</p>}
    </section>
    {state && <><OrganizationPanel profile={state.organization} demo={false} busy={busy} purpose="onboarding" onSave={(data:OrganizationInput)=>update('/api/v1/onboarding/profile',data)}/>
    <section className="panel onboarding-summary"><div className="panel-header"><div><span className="eyebrow">MEASURED ACCEPTANCE</span><h2>Verify before handoff.</h2></div><button className="primary" disabled={busy || !confirmed} onClick={()=>update('/api/v1/onboarding/accept',{version:state.organization.version})}>{busy?'Checking…':'Run acceptance checks'}</button></div>
      <p>Checks are saved with the organization version and timestamp. Changing settings requires new confirmation and acceptance.</p>
      {state.checks && <ul className="onboarding-checks">{Object.entries(state.checks).map(([name,passed])=><li key={name}><span>{({IdentityAuthenticated:'Signed-in identity',TenantAssigned:'Assigned workspace',ProfileConfirmed:'Confirmed settings'} as Record<string,string>)[name] || name}</span><strong className={passed?'check-passed':'check-failed'}>{passed?'Passed':'Failed'}</strong></li>)}</ul>}
      {state.checked_at && <p className="modal-note">Last measured: {new Date(state.checked_at).toLocaleString()} · configuration {state.accepted_version}. This is recorded evidence, not a continuous health guarantee.</p>}
      {state.accepted && <button disabled={busy} onClick={showHandoff}>View handoff</button>}
    </section></>}
    {handoff && <section className="panel onboarding-summary" aria-label="Accepted customer handoff"><span className="eyebrow">ACCEPTED CONFIGURATION</span><h2>Customer handoff</h2><dl><dt>Organization</dt><dd>{handoff.organization.display_name}</dd><dt>Workspace</dt><dd>{handoff.tenant_id}</dd><dt>Version</dt><dd>{handoff.accepted_version}</dd><dt>Timezone</dt><dd>{handoff.organization.timezone}</dd><dt>Default severity</dt><dd>{handoff.organization.default_severity}</dd><dt>Verified</dt><dd>{new Date(handoff.checked_at).toLocaleString()}</dd></dl><p>Keep this configuration version and the recorded checks with the customer handoff. Onboarding acceptance does not award exercise credit.</p></section>}
  </div>;
}
