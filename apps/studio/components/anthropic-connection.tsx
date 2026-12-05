'use client';

import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import Link from 'next/link';
import { ArrowRight, LoaderCircle, ShieldCheck } from 'lucide-react';

type Connection = {enabled:boolean;connected:boolean;expires_at:string|null;model:string;validation:'not_tested'|'authentication_checked';message:string};

// Never surface response bodies here: connection errors must not echo submitted secrets.
async function connectionRequest(method='GET', csrf?:string, body?:string):Promise<Connection> {
  const response=await fetch('/api/connections/anthropic', {
    method,credentials:'same-origin',cache:'no-store',
    headers:{...(csrf?{'X-CSRF-Token':csrf}:{}),...(body?{'Content-Type':'application/json'}:{})},
    ...(body?{body}:{}),
  });
  if(!response.ok)throw new Error('Connection request failed.');
  return response.json();
}

export default function AnthropicConnection({csrf,onChange}:{csrf:string;onChange:()=>Promise<void>}) {
  const [connection,setConnection]=useState<Connection|null>(null);
  const [loading,setLoading]=useState(true);
  const [busy,setBusy]=useState(false);
  const [consent,setConsent]=useState(false);
  const [message,setMessage]=useState('');
  const [failure,setFailure]=useState('');
  const keyInput=useRef<HTMLInputElement>(null);
  const refresh=useCallback(async()=>{
    setLoading(true);setFailure('');
    try {setConnection(await connectionRequest());}
    catch {setFailure('Could not load the connection. Refresh this page or contact the demo owner.');}
    finally {setLoading(false);}
  },[]);
  useEffect(()=>{if(csrf)void refresh();},[csrf,refresh]);
  useEffect(()=>{
    if(!connection?.connected)return;
    const timer=setInterval(()=>{void refresh();void onChange().catch(()=>{});},60000);
    return()=>clearInterval(timer);
  },[connection?.connected,refresh,onChange]);

  async function save(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if(!csrf||busy||!consent||!keyInput.current)return;
    const apiKey=keyInput.current.value.trim();
    keyInput.current.value='';
    setConsent(false);setFailure('');setMessage('');
    if(!apiKey){setFailure('Enter an Anthropic API key and accept the billing notice.');keyInput.current.focus();return;}
    setBusy(true);
    try {
      const result=await connectionRequest('PUT',csrf,JSON.stringify({api_key:apiKey,consent:true}));
      setConnection(result);
      setMessage('Key saved for this browser session. No AI review has run. Live validation and provider credit remain unverified. Please circle back with Mo before the first live test.');
      try {await onChange();}catch {setMessage('Key saved, but review profiles could not refresh. Reload this page before starting a review. No AI review has run.');}
    } catch {setFailure('The key could not be saved. Check its format and that session connections are enabled, then enter it again. No AI review was started.');}
    finally {setBusy(false);}
  }
  async function disconnect() {
    if(!csrf||busy)return;
    setBusy(true);setFailure('');setMessage('');
    if(keyInput.current)keyInput.current.value='';
    setConsent(false);
    try {
      setConnection(await connectionRequest('DELETE',csrf));
      setMessage('Connection removed from this session. A provider request already sent may still finish and incur a charge.');
      try {await onChange();}catch {setMessage('Connection removed. Reload this page to refresh available review profiles.');}
    }catch {setFailure('Could not confirm disconnection. Refresh the connection status and try again.');}
    finally {setBusy(false);}
  }

  return <section className="settings-card anthropic-connection" id="anthropic-connection" aria-labelledby="anthropic-title">
    <div className="connection-heading"><div><h2 id="anthropic-title">Your Anthropic connection</h2><p>Bring your Claude API key for sampled-frame and transcript reviews. This profile does not perform direct audio or lip-sync analysis.</p></div><span className={`connection-state ${connection?.connected?'available':''}`}>{loading&&!connection?'Loading…':connection?.connected?'Saved · live test pending':'Not connected'}</span></div>
    <p>Saving a key does not run an AI review, confirm account credit, or validate the complete analysis. A funded key and a live review are still needed to check the provider integration.</p>
    {connection?.connected&&<div className="connection-saved"><p><strong>Model:</strong> {connection.model}{connection.expires_at?` · Session key expires ${new Date(connection.expires_at).toLocaleString()}`:''}</p>{connection.validation==='authentication_checked'&&<p>Authentication was checked. Generation, funding and review quality remain unverified.</p>}<button type="button" className="button secondary small" disabled={busy} onClick={disconnect}>Disconnect key</button><Link href="/new" className="text-button">Back to new review <ArrowRight size={14}/></Link></div>}
    {connection?.enabled&&<form onSubmit={save} autoComplete="off" className="connection-form">
      <label className="field-label" htmlFor="anthropic-api-key">{connection.connected?'Replace Anthropic API key':'Anthropic API key'}</label>
      <input id="anthropic-api-key" ref={keyInput} type="password" autoComplete="off" autoCapitalize="none" autoCorrect="off" spellCheck={false} required maxLength={256} placeholder="sk-ant-…" disabled={busy} aria-describedby="key-retention key-consent"/>
      <p id="key-retention">Sent securely to this server and held only in server memory for up to 8 hours, until you disconnect, or until the service restarts. Private to this browser session; never saved in browser storage. The field clears when you submit.</p>
      <label className="connection-consent" id="key-consent"><input type="checkbox" checked={consent} onChange={event=>setConsent(event.target.checked)} disabled={busy}/><span>I authorize my Anthropic account to be billed when I explicitly start an AI review. Selected video frames and any available transcript will be sent to Anthropic. Fravli’s review limit is a safety cap, not provider credit.</span></label>
      <button type="submit" className="button primary small" disabled={!csrf||busy||!consent}>{busy?<LoaderCircle className="spin" size={15}/>:<ShieldCheck size={15}/>} {busy?'Saving…':'Save session key'}</button>
    </form>}
    {connection&&!connection.enabled&&<p>Session key connections are disabled on this server. Contact the demo owner to enable them.</p>}
    {message&&<p className="connection-feedback" role="status">{message}</p>}
    {failure&&<div className="connection-failure" role="alert"><p>{failure}</p>{!busy&&<button type="button" className="text-button" onClick={()=>void refresh()}>Refresh connection status</button>}</div>}
  </section>;
}
