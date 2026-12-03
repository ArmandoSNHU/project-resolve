import React, { useEffect, useRef, useState } from 'react';
import { demoSnapshot, LabClient, type NewTicket, type OrganizationInput, type Snapshot, type Ticket } from './api';

import OrganizationPanel from './OrganizationPanel';
import OnboardingPanel from './OnboardingPanel';
import IntegrationsPanel from './IntegrationsPanel';
import DeliveryPanel from './DeliveryPanel';
import type {Session} from './auth';
import type {Membership,IdentityProfile} from './api';

const sections = ['Overview', 'Tickets', 'Service map', 'Organization', 'Onboarding', 'Integrations', 'Training'] as const;
type Section = typeof sections[number];
const glyphs = ['\u25eb', '\u25a4', '\u2318', '\u2699', '\u2713', '\u21c4', '\u25c7'];
const initial = (): Section => sections.find(s => s.toLowerCase().replace(' ', '-') === location.hash.slice(1)) || 'Overview';

function Topology({data, demo}: {data: Snapshot | null; demo: boolean}) {
  return <div className="topology" aria-label="Service topology">
    <div className="topology-grid" aria-hidden="true" />
    <div className="node browser"><span className="node-icon">▣</span><div>Customer portal<small>React · TypeScript</small></div><span className="node-dot" /></div>
    <div className="wire vertical"/><div className="wire-label">LOCALHOST / HTTPS</div>
    <div className="node gateway"><span className="node-icon">⇄</span><div>Edge gateway<small>NGINX · :{!demo && location.origin === 'https://localhost:9443' ? '9443' : '8443'}</small></div><span className="node-dot" /></div>
    <div className="wire vertical"/>
    <div className="node api"><span className="node-icon">⌁</span><div>Resolve API<small>FastAPI · tenant scoped</small></div><span className={`node-dot ${data?.services.find(s => s.name === 'API')?.status === 'healthy' ? 'healthy' : ''}`} /></div>
    <div className="branch-wire"/><div className="data-nodes">{['PostgreSQL', 'Redis'].map((name, i) => <div className="node" key={name}><span className="node-icon">{i ? 'ϟ' : '▱'}</span><div>{name}<small>{i ? 'Readiness probe' : 'Tickets + row security'}</small></div><span className={`node-dot ${data?.services.find(s => s.name === name)?.status === 'healthy' ? 'healthy' : ''}`} /></div>)}</div>
    <p className="map-caption">{demo ? 'Architecture preview · status is illustrative' : 'API + data services checked via the lab API'}<span>PRIVATE DATA NETWORK</span></p>
  </div>;
}

export default function App({identity=null}: {identity?:Session|null}) {
  const [section, setSection] = useState<Section>(initial);
  const [mode, setMode] = useState<'demo' | 'live'>('demo');
  const [data, setData] = useState<Snapshot | null>(demoSnapshot);
  const [query, setQuery] = useState('');
  const [selected, setSelected] = useState<Ticket | null>(null);
  const [modal, setModal] = useState<'ticket' | 'connect' | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const client = useRef<LabClient | null>(null);
  const [memberships,setMemberships]=useState<Membership[]>([]);
  const [chosen,setChosen]=useState('');
  const [supportReason,setSupportReason]=useState('');
  const initialized=useRef(false);
  const epoch=useRef(0);
  useEffect(()=>{
    if(!identity?.authenticated || initialized.current)return;
    initialized.current=true;const generation=epoch.current;setMode('live');setData(null);
    const c=new LabClient('',()=>identity.token());
    c.request<IdentityProfile>('/api/v1/me').then(me=>{
      if(generation!==epoch.current)return;
      const members=me.memberships||[];setMemberships(members);
      if(!members.length){setError('No active customer membership is assigned.');return;}
      setChosen(members[0].tenant_id);
      if(members.length===1 && members[0].role!=='support_engineer'){
        client.current=new LabClient('',()=>identity.token(),members[0].tenant_id);
        void refresh();
      }
    }).catch(()=>{if(generation===epoch.current)setError('Sign in again or check identity readiness.');});
  },[identity]);
  async function openWorkspace(event:React.FormEvent){
    event.preventDefault();if(!identity)return;
    epoch.current++;
    client.current=new LabClient('',()=>identity.token(),chosen,supportReason);
    setData(null);setSelected(null);setNotice('');setMode('live');await refresh();
  }
  useEffect(() => {
    const changed = () => setSection(initial());
    window.addEventListener('hashchange', changed);
    return () => window.removeEventListener('hashchange', changed);
  }, []);
  useEffect(() => {
    if (!modal && !selected) return;
    const previous = document.activeElement as HTMLElement | null;
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]');
    dialog?.querySelector<HTMLElement>('input, select, button')?.focus();
    const keydown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { setModal(null); setSelected(null); }
      if (event.key === 'Tab') {
        const controls = Array.from(dialog?.querySelectorAll<HTMLElement>('button:not(:disabled),input,textarea,select:not(:disabled)') || []);
        const first = controls[0], last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
      }
    };
    document.addEventListener('keydown', keydown);
    return () => { document.removeEventListener('keydown', keydown); previous?.focus(); };
  }, [modal, selected?.id]);
  const demo = mode === 'demo';
  const canCreate=demo || !identity || ['customer_member','customer_admin'].includes(data?.role||'');
  const canUpdate=demo || !identity || ['customer_admin','support_engineer'].includes(data?.role||'');
  const canConfigure=demo || !identity || data?.role==='customer_admin';
  const tickets = data?.tickets || [];
  const filtered = tickets.filter(t => `${t.id} ${t.title} ${t.severity} ${t.status}`.toLowerCase().includes(query.toLowerCase()));
  function navigate(next: Section) { setSection(next); location.hash = next.toLowerCase().replace(' ', '-'); }
  async function refresh() {
    const active=client.current;const generation=epoch.current;
    if(!active)return;
    setBusy(true);setError('');
    try {const next=await active.snapshot();if(generation===epoch.current && active===client.current)setData(next);}
    catch(e){if(generation===epoch.current){setData(null);setSelected(null);setError((e as Error).message);}}
    finally{if(generation===epoch.current)setBusy(false);}
  }
  async function connect(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); const fields = new FormData(event.currentTarget);
    setNotice('');
    try { client.current = new LabClient(String(fields.get('url') || ''), String(fields.get('token'))); }
    catch (e) { setModal(null); setError((e as Error).message); return; }
    event.currentTarget.reset(); setMode('live'); setData(null); setSelected(null); setModal(null);
    await refresh();
  }
  async function create(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); const fields = new FormData(event.currentTarget);
    const input: NewTicket = {title: String(fields.get('title')).trim(), description: String(fields.get('description')), severity: String(fields.get('severity')) as Ticket['severity']};
    if (!input.title) return;
    setBusy(true); setError('');
    try {
      if (demo) {
        const now = new Date().toISOString();
        const ticket: Ticket = {...input, id: `DEMO-${crypto.randomUUID().slice(0,8)}`, tenant_id: 'northstar', status: 'open', created_at: now, updated_at: now};
        setData(d => d && {...d, tickets: [ticket, ...d.tickets]});
      } else {
        const saved = await client.current!.create(input);
        setNotice(`Ticket created: ${saved.id}.`);
        setModal(null);
        try { setData(await client.current!.snapshot()); }
        catch (e) { setData(null); setSelected(null); setError(`Ticket was saved, but refresh failed: ${(e as Error).message}`); }
      }
      setModal(null); navigate('Tickets'); setQuery('');
    } catch (e) { if (!demo) {setData(null); setSelected(null);} setError((e as Error).message); } finally { setBusy(false); }
  }
  async function changeStatus(status: Ticket['status']) {
    if (!selected) return;
    setBusy(true); setError('');
    try {
      const updated = demo ? {...selected, status} : await client.current!.update(selected.id, status);
      setData(d => d && {...d, tickets: d.tickets.map(t => t.id === updated.id ? updated : t)}); setSelected(updated);
    } catch (e) { if (!demo) {setData(null); setSelected(null);} setError((e as Error).message); } finally { setBusy(false); }
  }
  async function saveOrganization(input: OrganizationInput) {
    if (!data) throw new Error('Refresh the workspace before saving.');
    setBusy(true); setNotice('');
    try {
      const saved = demo ? {...data.profile,...input,version:data.profile.version+1} : await client.current!.saveOrganization(input);
      setData(current => current && {...current,profile:saved,organization:saved.display_name});
      setNotice(demo ? 'Demo configuration saved for this session.' : 'Configuration saved to the local lab.');
    } finally { setBusy(false); }
  }
  const ticketTable = <>
    <div className="panel-header"><div><span className="eyebrow">CUSTOMER OPERATIONS</span><h2>Support queue <span className="count">{tickets.length}</span></h2></div><label className="search"><span aria-hidden="true">⌕</span><input aria-label="Search tickets" placeholder="Search tickets…" value={query} onChange={e => setQuery(e.target.value)} /></label></div>
    <div className="table-wrap"><table><thead><tr><th>Ticket / customer request</th><th>Priority</th><th>Status</th><th>Workspace</th><th><span className="sr-only">Open ticket</span></th></tr></thead><tbody>{filtered.map(t => <tr key={t.id}><td><button className="ticket-link" onClick={() => setSelected(t)}>{t.title}</button><small className="ticket-id">{t.id.slice(0, 13)}</small></td><td><span className={`severity ${t.severity.toLowerCase()}`}>{t.severity}<span>{t.severity === 'S1' ? 'Critical' : t.severity === 'S2' ? 'High' : 'Normal'}</span></span></td><td><span className={`status ${t.status}`}>{t.status.replace('_', ' ')}</span></td><td className="muted">{data?.organization}</td><td><button className="row-arrow" aria-label={`Open ${t.title}`} onClick={() => setSelected(t)}>↗</button></td></tr>)}</tbody></table>{!filtered.length && <p className="empty">{query ? 'No tickets match your search.' : 'No tickets in this workspace. Create a ticket to begin.'}</p>}</div>
    <div className="panel-foot"><span>{demo ? 'Synthetic fixtures · changes last for this session' : 'Tenant-isolated records · latest 200 tickets'}</span><span>POSTGRESQL / RLS</span></div>
  </>;
  return <div className="app-shell">
    <a className="skip-link" href="#main">Skip to workspace</a>
    <aside className="sidebar"><a className="brand" href="#overview" onClick={() => navigate('Overview')}><span className="brand-mark">R<span>_</span></span><div>RESOLVE<small>ENGINEERING WORKSPACE</small></div></a>
      <div className="workspace-chip"><span className="workspace-icon">N</span><div>{data?.organization || 'Local lab'}<small>Synthetic organization</small></div></div>
      <span className="nav-label">WORKSPACE</span><nav aria-label="Main navigation">{sections.map((s,i) => <button key={s} className={section === s ? 'nav-item active' : 'nav-item'} onClick={() => navigate(s)} aria-current={section === s ? 'page' : undefined}><span aria-hidden="true">{glyphs[i]}</span>{s}{s === 'Tickets' && <b>{tickets.length}</b>}</button>)}</nav>
      <div className="nav-divider"/><span className="nav-label">BUILD ROADMAP</span><div className="planned-nav"><span>◎ Integrations</span><small>PHASE 03</small></div><div className="planned-nav"><span>⌁ Diagnostics</span><small>PHASE 04</small></div><div className="planned-nav"><span>◷ Observability</span><small>PHASE 05</small></div>
      <div className="sidebar-bottom"><div className="lab-mark"><span className="pulse-dot"/>LOCAL-FIRST LAB</div><p>Real systems.<br/>Evidence-led engineering.</p><div className="profile"><span>MG</span><div>Mando Gomez<small>Lab operator workspace</small></div></div></div>
    </aside>
    <div className="main-shell"><header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <strong>{section}</strong></div><div className="topbar-right"><span className={`mode-pill ${demo ? 'demo' : ''}`}><i/>{demo ? 'Demo workspace' : 'Live lab'}</span><span className="version">v0.1 / CORE</span></div></header>
      <main id="main"><div className="page-heading"><div><div className="eyebrow"><span className="tiny-line"/> OPERATIONS CONTROL</div><h1>{section === 'Overview' ? 'Every signal. One workspace.' : section === 'Tickets' ? 'Follow the evidence.' : section === 'Service map' ? 'Know the path.' : section === 'Organization' ? 'Configure with confidence.' : section === 'Onboarding' ? 'Ready for your customer.' : section === 'Integrations' ? 'Connect with confidence.' : 'Build skills. Prove the work.'}</h1><p className="subtitle">{section === 'Overview' ? 'Your systems, customer issues, and next investigation — connected.' : 'Project Resolve · Enterprise support engineering lab'}</p></div><button className="primary" onClick={() => setModal('ticket')} disabled={!data || busy || !canCreate}><span aria-hidden="true">＋</span> New ticket</button></div>
      <div className="context-bar"><span className="context-icon">{demo ? '◈' : '⌁'}</span><p><strong>{demo ? 'Explore the workspace.' : data ? 'Connected to your local lab.' : 'Local lab disconnected.'}</strong> {demo ? 'Synthetic demo data. No live service metrics or completed exercises.' : identity ? `OIDC access · ${data?.role || 'select an assigned workspace'}` : 'Bootstrap access · private services · refresh to check current state.'}</p><button onClick={() => demo ? (identity ? void identity.login() : setModal('connect')) : refresh()} disabled={busy}>{demo ? (identity ? 'Sign in with Keycloak' : 'Connect local lab') : busy ? 'Checking…' : 'Refresh signals'} <span aria-hidden="true">↗</span></button>{!demo && <button disabled={busy} onClick={() => {epoch.current++;client.current = null; setMode('demo'); setData(demoSnapshot()); setError(''); setNotice(''); setSelected(null);if(identity)void identity.logout().catch(()=>setError('Signed out locally. Identity-server logout was unavailable.'));}}>{identity ? 'Sign out' : 'Disconnect'}</button>}</div>
      {identity && !demo && memberships.length>0 && <form className="context-bar" onSubmit={openWorkspace}>
        <label>Workspace<select disabled={busy} value={chosen} onChange={e=>{epoch.current++;setChosen(e.target.value);setData(null);setSelected(null);client.current=null;}}>{memberships.map(m=><option key={m.tenant_id} value={m.tenant_id}>{m.tenant_id} · {m.role}</option>)}</select></label>
        {memberships.find(m=>m.tenant_id===chosen)?.role==='support_engineer' && <label>Support reason<input value={supportReason} onChange={e=>setSupportReason(e.target.value)} minLength={10} maxLength={240} required/></label>}
        <button disabled={busy}>Open workspace</button>
      </form>}
      {identity && !demo && !data && <button onClick={()=>void identity.login()}>Sign in again</button>}
      {notice && <div className="context-bar" role="status">{notice}</div>}
      {error && <div className="error" role="alert">{error} No fallback data is shown in live mode.</div>}
      <div className="stats-grid"><div className="stat"><div><span>OPEN TICKETS</span><span className="stat-icon">▤</span></div><strong>{data ? tickets.filter(t => t.status !== 'resolved').length.toString().padStart(2,'0') : '—'}</strong><small>{demo ? 'In this demo workspace' : 'Among latest 200 tenant records'}</small></div><div className="stat"><div><span>INVESTIGATING</span><span className="stat-icon">⌕</span></div><strong>{data ? tickets.filter(t => t.status === 'investigating').length.toString().padStart(2,'0') : '—'}</strong><small>Active ticket investigations</small></div><div className="stat"><div><span>SERVICE CHECKS</span><span className="stat-icon">⌁</span></div><strong className="text-stat">{demo ? 'Preview' : data ? `${data.services.filter(s => s.status === 'healthy').length}/${data.services.length}` : 'Offline'}</strong><small>{demo ? 'Connect lab for real health checks' : data?.checked_at ? `Checked ${new Date(data.checked_at).toLocaleTimeString()}` : 'No current readings available'}</small></div><div className="stat"><div><span>VERIFIED EXERCISES</span><span className="stat-icon">◇</span></div><strong>00 <em>/ 20 planned</em></strong><small>No verified runs yet</small></div></div>
      {(section === 'Overview' || section === 'Service map') && <div className="overview-grid"><section className="panel map-panel"><div className="panel-header"><div><span className="eyebrow">SYSTEM ARCHITECTURE</span><h2>Follow the request</h2></div><span className="subtle-tag">CORE STACK</span></div><Topology data={data} demo={demo}/></section><section className="panel investigation"><div className="panel-header"><div><span className="eyebrow">ENGINEER'S WORKBENCH</span><h2>From signal to resolution</h2></div><span className="accent-symbol">↗</span></div><p className="workbench-intro">A repeatable investigation starts with a clear question.</p>{[['01','Establish the impact','Identify the customer, workflow and scope.'],['02','Gather the evidence','Follow request IDs, logs and dependency checks.'],['03','Validate the repair','Prove recovery before closing the ticket.']].map(([n,title,copy]) => <div className="workflow-step" key={n}><span>{n}</span><div><h3>{title}</h3><p>{copy}</p></div></div>)}<div className="evidence-note"><span>◇</span><p>Evidence before claims.<small>Exercise validation arrives in Phase 6.</small></p></div></section></div>}
      {(section === 'Overview' || section === 'Tickets') && <section className="panel tickets-panel">{ticketTable}</section>}
      {section === 'Organization' && (data?.profile ? <OrganizationPanel profile={data.profile} demo={demo} busy={busy} readOnly={!canConfigure} onSave={saveOrganization}/> : <section className="panel"><p className="empty">Refresh signals to load organization configuration.</p></section>)}
      {section === 'Onboarding' && <OnboardingPanel key={`${mode}:${chosen}:${data?.role || ''}`} client={!demo && identity && data?.role==='customer_admin' ? client.current : null} revision={data?.profile?.version || 0} onConfirmed={()=>{void refresh();}}/>}
      {section === 'Integrations' && <IntegrationsPanel key={`${mode}:${chosen}:${data?.role || ''}`} client={!demo && identity && data?.role==='customer_admin' ? client.current : null}/>}
      {section === 'Integrations' && <DeliveryPanel key={`delivery:${mode}:${chosen}:${data?.role || ''}`} client={!demo && identity && data?.role==='customer_admin' ? client.current : null}/>}
      {section === 'Training' && <section className="panel training"><span className="eyebrow">LEARNING PATHS / PLANNED</span><h2>Twenty investigations. Real engineering skills.</h2><p>Exercise definitions are written. Fault injection and assessed runs are not implemented yet.</p><div className="training-grid">{[['Network support','DNS · TCP · TLS · gateway failures','R01—R10'],['Enterprise identity','OIDC · audience validation · permissions','R11—R13'],['Application support','Cache · queues · webhooks · database locks','R14—R18'],['Evidence & escalation','Telemetry · API contract reproduction','R19—R20']].map(([title,copy,id]) => <article key={id}><span>{id}</span><h3>{title}</h3><p>{copy}</p><small>Planned · no completed runs</small></article>)}</div></section>}
      <footer className="footer"><span><i/> PROJECT RESOLVE <b>/</b> SYNTHETIC CUSTOMER ENVIRONMENT</span><span>{demo ? 'Demo mode · local session only' : 'Live mode · private lab'} <b>·</b> Built for investigation</span></footer>
      </main>
    </div>
    {modal && <div className="modal-backdrop"><section className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title"><button className="close" aria-label="Close dialog" onClick={() => setModal(null)}>×</button><span className="eyebrow">{modal === 'ticket' ? 'CUSTOMER OPERATIONS' : 'PRIVATE LAB CONNECTION'}</span><h2 id="modal-title">{modal === 'ticket' ? 'Open an investigation' : 'Connect your local lab'}</h2>{modal === 'ticket' ? <form onSubmit={create}><label>Ticket title<input name="title" required maxLength={160}/></label><label>Description<textarea name="description" maxLength={4000} rows={4}/></label><label>Severity<select name="severity" defaultValue={data?.profile?.default_severity || 'S3'}><option value="S1">S1 · Critical</option><option value="S2">S2 · High</option><option value="S3">S3 · Normal</option></select></label><p>{demo ? 'This creates a demo ticket in this browser session.' : 'This writes a tenant-scoped ticket to PostgreSQL.'}</p><button className="primary" disabled={busy}>Create ticket</button></form> : <form onSubmit={connect}><p>Phase 1 uses tenant-bound bootstrap tokens. Keep them local. Enterprise sign-in is planned.</p><label>API base URL<input name="url" placeholder="Empty = same origin" defaultValue={import.meta.env.VITE_API_BASE_URL || ''}/></label><label>Bootstrap token<input name="token" type="password" autoComplete="off" required minLength={32}/></label><p>Token stays in memory until disconnect or reload. A public Pages site cannot reach another person's localhost.</p><button className="primary">Connect</button></form>}</section></div>}
    {selected && <div className="modal-backdrop"><section className="modal" role="dialog" aria-modal="true" aria-labelledby="ticket-title"><button className="close" aria-label="Close ticket" onClick={() => setSelected(null)}>×</button><span className="eyebrow">{selected.id}</span><h2 id="ticket-title">{selected.title}</h2><p className="description">{selected.description || 'No description supplied.'}</p><label>Status<select value={selected.status} onChange={e => changeStatus(e.target.value as Ticket['status'])} disabled={busy || !canUpdate}><option value="open">Open</option><option value="investigating">Investigating</option><option value="resolved">Resolved</option></select></label><p className="modal-note">Ticket resolution is separate from verified exercise completion.</p></section></div>}
  </div>;
}
