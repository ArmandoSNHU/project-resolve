import React,{useEffect,useRef,useState} from 'react';
import {LabClient} from './api';

type KeyRecord={id:string;name:string;scopes:string[];created_at:string;expires_at:string;revoked_at:string|null};
type Issued=KeyRecord & {key:string};

export default function IntegrationsPanel({client}:{client:LabClient|null}) {
 const [keys,setKeys]=useState<KeyRecord[]|null>(null);
 const [secret,setSecret]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const [reload,setReload]=useState(0);
 const generation=useRef(0);
 useEffect(()=>{
  const current=++generation.current;
  setKeys(null);setSecret('');setError('');setBusy(!!client);
  if(client)client.request<KeyRecord[]>('/api/v1/api-keys').then(rows=>{if(current===generation.current)setKeys(rows);})
   .catch(()=>{if(current===generation.current)setError('Keys could not be loaded. Check administrator access and service readiness.');})
   .finally(()=>{if(current===generation.current)setBusy(false);});
  return ()=>{generation.current++;};
 },[client,reload]);
 if(!client)return <section className="panel training"><span className="eyebrow">INTEGRATIONS / API ACCESS</span><h2>Connect a customer workflow.</h2><p>Sign in as an assigned customer administrator to create scoped API keys and review access. Demo mode does not generate credentials or send webhooks.</p></section>;
 async function create(event:React.FormEvent<HTMLFormElement>) {
  event.preventDefault();if(!client)return;
  const form=event.currentTarget;const values=new FormData(form);const current=generation.current;
  const scopes=values.get('scope')==='write'?['tickets:read','tickets:write']:['tickets:read'];
  setBusy(true);setError('');setSecret('');
  try {
   const key=await client.request<Issued>('/api/v1/api-keys',{method:'POST',body:JSON.stringify({name:String(values.get('name')).trim(),scopes,ttl_seconds:Number(values.get('ttl'))})});
   if(current!==generation.current)return;
   setSecret(key.key);const {key:discard,...metadata}=key;setKeys(rows=>[metadata,...(rows||[])]);form.reset();
  }catch{if(current===generation.current)setError('Key creation was not confirmed. Reload the list before retrying; revoke an unused key if the active limit is reached.');}
  finally{if(current===generation.current)setBusy(false);}
 }
 async function revoke(id:string){
  if(!client)return;const current=generation.current;setBusy(true);setError('');setSecret('');
  try{
   await client.request<void>('/api/v1/api-keys/'+id,{method:'DELETE'});
   const rows=await client.request<KeyRecord[]>('/api/v1/api-keys');
   if(current===generation.current)setKeys(rows);
  }catch{if(current===generation.current){setKeys(null);setError('Revocation status could not be confirmed. Reload the list before using this credential again.');}}
  finally{if(current===generation.current)setBusy(false);}
 }
 return <div className="onboarding-workspace">
  <section className="panel integration-panel"><div className="panel-header"><div><span className="eyebrow">CUSTOMER CONNECTIONS / API KEYS</span><h2>Give each workflow its own access.</h2></div><button disabled={busy} onClick={()=>setReload(n=>n+1)}>Reload keys</button></div>
   <div className="organization-body"><div className="organization-intro"><span className="subtle-tag">TENANT BOUND</span><h3>Small scopes. Clear ownership.</h3><p>Start with read access. Enable ticket creation only for workflows that need it. Keys expire automatically and can be revoked at any time.</p><p>Up to 20 active keys. Ticket creation requires an Idempotency-Key to make retries safe.</p></div>
   <form onSubmit={create}><label>Key name<input name="name" required maxLength={64} placeholder="Partner ticket connector"/></label><label>Permissions<select name="scope" defaultValue="read"><option value="read">Read tickets</option><option value="write">Read and create tickets</option></select></label><label>Expires after<select name="ttl" defaultValue="2592000"><option value="3600">1 hour</option><option value="86400">1 day</option><option value="2592000">30 days</option><option value="7776000">90 days</option></select></label><button className="primary" disabled={busy||keys===null||!!secret}>Create API key</button></form></div>
   {error&&<p className="error integration-message" role="alert">{error}</p>}
   {secret&&<div className="credential-once" role="region" aria-label="One-time credential"><span className="eyebrow">SAVE PRIVATELY / SHOWN ONCE</span><h3>Your new API key</h3><p>Copy this credential into your local secret store. Dismissing it or leaving this screen removes it from view.</p><label>New API key<input readOnly type="password" value={secret} autoComplete="off" spellCheck={false} onFocus={e=>e.currentTarget.select()}/></label><button onClick={()=>setSecret('')}>Dismiss credential</button></div>}
  </section>
  <section className="panel integration-panel"><div className="panel-header"><div><span className="eyebrow">ACCESS REGISTER</span><h2>Keys for this workspace</h2></div><span className="subtle-tag">LATEST 100</span></div>
   {keys?.length?<ul className="key-register">{keys.map(key=>{const status=key.revoked_at?'Revoked':Date.parse(key.expires_at)<=Date.now()?'Expired':'Active';return <li key={key.id}><div><strong>{key.name}</strong><small>{key.scopes.join(' · ')}</small><small>Expires {new Date(key.expires_at).toLocaleString()}</small></div><span className={status==='Active'?'check-passed':'muted'}>{status}</span>{status==='Active'&&<button disabled={busy} aria-label={'Revoke '+key.name} onClick={()=>revoke(key.id)}>Revoke</button>}</li>;})}</ul>:<p className="empty">{busy?'Loading keys…':keys?'No API keys in this workspace.':'No key metadata loaded.'}</p>}
  </section>
  <section className="panel onboarding-summary"><span className="eyebrow">SIGNED LOCAL DELIVERY</span><h2>Coordinate delivery with your lab operator.</h2><p>Your lab operator can enable subscriptions, inspect delivery attempts and retry dead letters. Ask them to review the receiver receipts when verifying your integration.</p></section>
 </div>;
}
