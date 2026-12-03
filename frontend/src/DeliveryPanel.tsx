import React,{useEffect,useRef,useState} from 'react';
import {LabClient} from './api';
type State='pending'|'inflight'|'delivered'|'dead';
type Delivery={event_id:string;status:State;attempts:number;last_result:string|null;updated_at:string};
type Snapshot={enabled:boolean;checked_at:string;counts:Record<State,number>;deliveries:Delivery[]};
const labels:Record<State,string>={pending:'Waiting',inflight:'In progress',delivered:'Acknowledged',dead:'Needs recovery'};
export default function DeliveryPanel({client}:{client:LabClient|null}){
 const [data,setData]=useState<Snapshot|null>(null);const [busy,setBusy]=useState(false);const [error,setError]=useState('');const [reload,setReload]=useState(0);const generation=useRef(0);
 useEffect(()=>{
  const current=++generation.current;setData(null);setError('');setBusy(!!client);
  if(client)client.request<Snapshot>('/api/v1/integration').then(value=>{
   if(current===generation.current)setData(value);
  }).catch(()=>{if(current===generation.current)setError('Delivery status could not be loaded. Check administrator access and service readiness.');})
   .finally(()=>{if(current===generation.current)setBusy(false);});
  return ()=>{generation.current++;};
 },[client,reload]);
 if(!client)return null;
 return <section className="panel onboarding-summary delivery-panel"><div className="panel-header"><div><span className="eyebrow">SIGNED WEBHOOKS / MEASURED STATUS</span><h2>Follow each delivery.</h2></div><button disabled={busy} onClick={()=>setReload(n=>n+1)}>Refresh deliveries</button></div>
  {error&&<p className="error" role="alert">{error}</p>}
  {!data&&<p className="empty">{busy?'Loading delivery status…':'No delivery status loaded.'}</p>}
  {data&&<><div className="delivery-subscription"><span>Workspace subscription</span><strong className={data.enabled?'check-passed':'muted'}>{data.enabled?'Enabled':'Disabled'}</strong></div>
   <dl className="delivery-counts">{(Object.keys(labels) as State[]).map(state=><div key={state}><dt>{state==='delivered'?'Delivered':labels[state]}</dt><dd>{data.counts[state]}</dd></div>)}</dl>
   {data.deliveries.length?<ul className="delivery-register">{data.deliveries.map(row=><li key={row.event_id}><div><code>{row.event_id.slice(0,13)}</code><small>{new Date(row.updated_at).toLocaleString()} · {row.attempts} {row.attempts===1?'attempt':'attempts'}</small></div><strong className={row.status==='dead'?'check-failed':row.status==='delivered'?'check-passed':'muted'}>{labels[row.status]}</strong></li>)}</ul>:<p className="empty">No delivery attempts recorded for this workspace.</p>}
   <p className="modal-note">Checked {new Date(data.checked_at).toLocaleString()}. Latest 50 deliveries shown. Acknowledged means the receiver accepted the event; it is not a continuous availability check. Ask your lab operator to investigate failed deliveries or change the subscription.</p>
  </>}
 </section>;
}
