import React, {useEffect, useState} from 'react';
import type {Organization, OrganizationInput} from './api';

export default function OrganizationPanel({profile, demo, busy, onSave}: {
  profile: Organization; demo: boolean; busy: boolean; onSave: (data: OrganizationInput) => Promise<void>;
}) {
  const [name,setName]=useState(profile.display_name);
  const [timezone,setTimezone]=useState(profile.timezone);
  const [severity,setSeverity]=useState(profile.default_severity);
  const [error,setError]=useState('');
  useEffect(() => {setName(profile.display_name);setTimezone(profile.timezone);setSeverity(profile.default_severity);setError('');},[profile]);
  async function submit(event: React.FormEvent) {
    event.preventDefault(); setError('');
    if (!name.trim()) {setError('Enter a nonblank organization name.');return;}
    try {await onSave({display_name:name.trim(),timezone,default_severity:severity,version:profile.version});}
    catch(e) {setError((e as Error).message);}
  }
  return <section className="panel organization-panel">
    <div className="panel-header"><div><span className="eyebrow">CUSTOMER CONFIGURATION</span><h2>Organization workspace</h2></div><span className="subtle-tag">Version {profile.version}</span></div>
    <div className="organization-body"><div className="organization-intro"><span className="eyebrow">{profile.tenant_id.toUpperCase()}</span><h3>Make the workspace yours.</h3><p>{demo ? 'Demo settings stay in this browser session. They do not change the local lab.' : 'Settings are stored for your authenticated organization. Each save is audited.'}</p><p>The default severity applies to new tickets. Reporting timezone is stored for future reports; current dashboard timestamps use your browser timezone.</p><div className="evidence-note">Enterprise sign-in and user onboarding arrive in Phase 2.</div></div>
    <form onSubmit={submit}><label>Organization name<input value={name} onChange={e=>setName(e.target.value)} required maxLength={120} disabled={busy}/></label>
    <label>Reporting timezone<select value={timezone} onChange={e=>setTimezone(e.target.value as Organization['timezone'])} disabled={busy}><option value="UTC">UTC</option><option value="America/Chicago">America/Chicago</option><option value="Europe/London">Europe/London</option></select></label>
    <label>Default ticket severity<select value={severity} onChange={e=>setSeverity(e.target.value as Organization['default_severity'])} disabled={busy}><option value="S1">S1 · Critical</option><option value="S2">S2 · High</option><option value="S3">S3 · Normal</option></select></label>
    {error && <p className="error" role="alert">{error}</p>}<button className="primary" disabled={busy}>{busy ? 'Saving…' : 'Save configuration'}</button></form></div>
  </section>;
}
