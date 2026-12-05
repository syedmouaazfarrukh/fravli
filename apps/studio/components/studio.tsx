'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import AnthropicConnection from './anthropic-connection';
import { useRouter } from 'next/navigation';
import { ArrowDownToLine, ArrowLeft, ArrowRight, Check, CheckCircle2, ChevronDown, ChevronRight, CircleHelp, Clock3, Film, FolderOpen, Frame, Info, LoaderCircle, Menu, Monitor, Moon, PanelLeftClose, Play, Plus, ScanEye, Settings2, ShieldCheck, SlidersHorizontal, Sparkles, Sun, Trash2, Upload, X, XCircle } from 'lucide-react';

type ReviewTab = 'findings' | 'transcript' | 'coverage';
const reviewTabs:ReviewTab[] = ['findings','transcript','coverage'];
type View = 'new' | 'review' | 'library' | 'settings';
type Profile = {id:string;name:string;description:string;available:boolean;mode:string;minimum_allowance_usd?:string;reason?:string;coverage?:unknown};
type Budget = {limit_usd:string;allocated_usd:string;held_usd:string;remaining_usd:string;per_review_limit_usd:string;status:'available'|'exhausted'|'expired'|'unavailable';expires_at?:string|null};
const dollars=(amount:string)=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2}).format(Math.floor(Number(amount)*100+1e-8)/100);
function allowanceBlock(profile:Profile|undefined,budget:Budget|null):string {
  if(!profile?.minimum_allowance_usd)return '';
  if(!budget||budget.status==='unavailable')return 'Demo allowance is unavailable. AI reviews are paused. The free fixture is still available.';
  if(budget.status==='expired'||(budget.expires_at&&Date.parse(budget.expires_at)<=Date.now()))return 'This demo has expired. Contact the demo owner to extend access.';
  const required=Number(profile.minimum_allowance_usd);
  if(!Number.isFinite(required)||required<=0)return 'The AI spending limit needs attention. Contact the demo owner.';
  if(budget.status==='exhausted'||Number(budget.remaining_usd)<required)return 'Not enough demo allowance for this review. Contact the demo owner for more allowance.';
  if(Number(budget.per_review_limit_usd)<required)return 'This review exceeds the per-review allowance. Contact the demo owner.';
  return '';
}
type Assessment = {category:string;status:'assessed'|'not_assessed'|'not_applicable';score:number|null;rationale:string;evidence_ids:string[];limitations:string[];checks:string[]};
type Coverage = {category:string;status:string;reason?:string};
type Issue = {id:string;start_ms:number;end_ms:number;category:string;severity:string;description:string;evidence_ids:string[];reference_ms?:number};
type Review = {id:string;asset_id:string;filename:string;status:string;stage:string;profile_id:string;mode:string;duration_ms?:number;created_at:string;assessments?:Assessment[];rating_rubric_version?:string;coverage?:Coverage[];error?:string|{message?:string};usage?:{cost_usd?:number;estimated_cost_usd?:number;rejected_candidates?:number;sampled_frames?:number;available_frames?:number;episode_review?:boolean;temporal_frames?:number;detail_frames?:number;verification?:{status:string;selected:number;accepted:number;omitted:number;capacity_withheld:number;error_code?:string|null}};media_ready?:boolean;transcript?:{status:string;reason?:string;segments:{id:string;start_ms:number;end_ms:number;text:string}[]}|null;evidence?:{id:string;timestamp_ms:number;end_ms?:number;kind?:string;text?:string}[]};
const availableLiveProfile=(items:Profile[])=>items.find(p=>p.available&&p.id==='openrouter-episode')??items.find(p=>p.available&&p.id==='anthropic-frames')??items.find(p=>p.available&&p.id==='openrouter-frames')??items.find(p=>p.available&&p.mode==='live');
const terminal = new Set(['completed','partial','failed','cancelled']);
const titles:Record<View,string> = {new:'New review',review:'Review studio',library:'Your library',settings:'Settings'};
const humanize = (s:string) => s.replaceAll('_',' ').replace(/\b\w/g, c => c.toUpperCase());
const time = (ms:number) => `${Math.floor(ms / 60000).toString().padStart(2,'0')}:${Math.floor((ms % 60000)/1000).toString().padStart(2,'0')}`;
const isEpisodeReview=(review:Review)=>review.profile_id==='openrouter-episode'||review.usage?.episode_review===true;
function visualSamplingSummary(review:Review):string {
  const usage=review.usage;
  if(!usage||usage.sampled_frames===undefined)return '';
  if(!isEpisodeReview(review))return `Visual scan: ${usage.sampled_frames} of ${usage.available_frames} extracted frames.`;
  const {sampled_frames:total,temporal_frames:dense,detail_frames:detail,available_frames:available}=usage;
  const validCount=(value:unknown):value is number=>typeof value==='number'&&Number.isInteger(value)&&value>=0;
  const breakdown=validCount(dense)&&validCount(detail)&&validCount(total)&&total>=dense+detail
    ?`: ${total-dense-detail} context, ${detail} detail and ${dense} dense-window images.`:'.';
  return `${total} images supplied${breakdown}${validCount(available)?` ${available} regular frames were available for context selection.`:''} Image counts include separate views of the same moments, not continuous video coverage.`;
}


async function request<T>(path:string, options?:RequestInit):Promise<T> {
  let response:Response;
  try {response=await fetch(`/api${path}`, {credentials:'same-origin',cache:'no-store',...options});}
  catch {throw new Error('Connection interrupted. Check your connection and refresh this page. An existing review may still be running.');}
  if (!response.ok) {
    let message = response.status===401?'Your browser session has expired. Refresh the page to reconnect.':'The service could not complete this request. Contact the demo owner if the problem continues.';
    try { const data=await response.json(); message=typeof data.detail==='string'?data.detail:typeof data.detail?.message==='string'?data.detail.message:typeof data.error==='string'?data.error:message; } catch { /* HTTP failure may have no JSON body. */ }
    throw new Error(message);
  }
  if (response.status===204) return undefined as T;
  return response.json();
}

function Mark() { return <svg width="36" height="36" viewBox="0 0 40 40" fill="none" aria-hidden="true"><path d="M7 15V7h8M25 33h8v-8" stroke="var(--mint)" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round"/><path d="M16 29V17c0-6 3-8 8-8h3v5h-3c-2 0-3 1-3 3v1h6v5h-6v6z" fill="currentColor"/></svg>; }
function Status({status}:{status:string}) { return <span className={`status status-${status}`}><span/>{humanize(status)}</span>; }

export default function Studio({view,reviewId}:{view:View;reviewId?:string}) {
  const router=useRouter();
  const [collapsed,setCollapsed]=useState(false);
  const [mobileNav,setMobileNav]=useState(false);
  const [isMobile,setIsMobile]=useState(false);
  const sidebarRef=useRef<HTMLElement>(null);
  const menuButton=useRef<HTMLButtonElement>(null);
  const [theme,setTheme]=useState<'light'|'dark'>('light');
  const [csrf,setCsrf]=useState('');
  const [budget,setBudget]=useState<Budget|null>(null);
  const [profiles,setProfiles]=useState<Profile[]>([]);
  const [profile,setProfile]=useState('fixture');
  const [maxDuration,setMaxDuration]=useState<number|null>(null);
  const [error,setError]=useState('');
  const [loading,setLoading]=useState(true);
  const [file,setFile]=useState<File|null>(null);
  const [dragging,setDragging]=useState(false);
  const [uploading,setUploading]=useState(false);
  const [progress,setProgress]=useState(0);
  const [uploadStage,setUploadStage]=useState('');
  const [review,setReview]=useState<Review|null>(null);
  const [issues,setIssues]=useState<Issue[]>([]);
  const panelBody=useRef<HTMLDivElement>(null);
  const [reviewTab,setReviewTab]=useState<ReviewTab>('findings');
  const [assessmentCategory,setAssessmentCategory]=useState<string|null>(null);
  useEffect(()=>{setReviewTab('findings');setAssessmentCategory(null);},[reviewId]);
  useEffect(()=>{if(panelBody.current)panelBody.current.scrollTop=0;},[reviewTab]);
  function openCoverage(){setReviewTab('coverage');document.getElementById('tab-coverage')?.focus();}
  const [selected,setSelected]=useState<string|null>(null);
  const [currentTime,setCurrentTime]=useState(0);
  const [duration,setDuration]=useState(0);
  const [history,setHistory]=useState<Review[]>([]);
  const [filter,setFilter]=useState('all');
  const [severityFilter,setSeverityFilter]=useState('all');
  const [mediaError,setMediaError]=useState(false);
  const [deleting,setDeleting]=useState(false);
  const [actionBusy,setActionBusy]=useState(false);
  const fileInput=useRef<HTMLInputElement>(null);
  const player=useRef<HTMLVideoElement>(null);
  const uploadRequest=useRef<XMLHttpRequest|null>(null);
  const uploadCancelled=useRef(false);
  const pendingAsset=useRef<string|null>(null);
  const uploadIdentity=useRef<string>('');
  const reviewReadVersion=useRef(0);
  const currentReviewId=useRef(reviewId);
  currentReviewId.current=reviewId;
  const preferred=profiles.find(p=>p.id===profile);
  const liveProfile=availableLiveProfile(profiles);
  const liveBudgetBlock=allowanceBlock(liveProfile,budget);
  const refreshProfiles=useCallback(async()=>{
    const result=await request<{profiles:Profile[]}>('/profiles');
    setProfiles(result.profiles);
    setProfile(current=>result.profiles.some(p=>p.id===current&&p.available)?current:(availableLiveProfile(result.profiles)??result.profiles.find(p=>p.available))?.id??'fixture');
  },[]);
  const budgetBlock=allowanceBlock(preferred,budget);
  const refreshBudget=useCallback(async()=>{
    try {const value=await request<Budget>('/demo-budget');setBudget(value);return value;}
    catch {setBudget(null);return null;}
  },[]);
  useEffect(()=>{
    if(!csrf)return;
    let alive=true;
    const update=async()=>{try {const value=await request<Budget>('/demo-budget');if(alive)setBudget(value);}catch{if(alive)setBudget(null);}};
    void update();const timer=setInterval(update,15000);window.addEventListener('focus',update);
    return()=>{alive=false;clearInterval(timer);window.removeEventListener('focus',update);};
  },[csrf,review?.status]);
  const isFixture=review?review.mode==='fixture'||review.profile_id==='fixture':profile==='fixture';

  useEffect(()=>{
    const saved=localStorage.getItem('fravli-theme');
    const selectedTheme=saved==='dark'?'dark':'light';
    setTheme(selectedTheme);document.documentElement.dataset.theme=selectedTheme;
    setCollapsed(localStorage.getItem('fravli-sidebar')==='collapsed');
  },[]);
  useEffect(()=>{
    const query=window.matchMedia('(max-width: 760px)');
    const changed=()=>{setIsMobile(query.matches);if(!query.matches)setMobileNav(false);};
    changed();query.addEventListener('change',changed);
    return()=>query.removeEventListener('change',changed);
  },[]);
  useEffect(()=>{
    if(!isMobile||!mobileNav)return;
    const previous=document.activeElement as HTMLElement|null;
    const overflow=document.body.style.overflow;
    document.body.style.overflow='hidden';
    sidebarRef.current?.querySelector<HTMLElement>('a,button')?.focus();
    return()=>{document.body.style.overflow=overflow;previous?.focus();};
  },[mobileNav,isMobile]);
  const closeNav=()=>{setMobileNav(false);menuButton.current?.focus();};
  const changeTheme=(value:'light'|'dark')=>{setTheme(value);document.documentElement.dataset.theme=value;localStorage.setItem('fravli-theme',value);};

  useEffect(()=>{
    let alive=true;
    (async()=>{
      try {
        const session=await request<{csrf_token:string}>('/session');
        const result=await request<{profiles:Profile[];limits?:{max_duration_seconds:number}}>('/profiles');
        if(!alive)return;
        setCsrf(session.csrf_token);setProfiles(result.profiles);
        setMaxDuration(result.limits?.max_duration_seconds??null);
        const first=availableLiveProfile(result.profiles)??result.profiles.find(p=>p.available);
        if(first)setProfile(first.id);
        if(view==='library') {const items=await request<{reviews:Review[]}>('/reviews');if(alive)setHistory(items.reviews);}
      } catch(e) {if(alive)setError(e instanceof Error?e.message:'Unable to connect to the review service.');}
      finally {if(alive)setLoading(false);}
    })();
    return()=>{alive=false;uploadRequest.current?.abort();};
  },[view]);

  const refreshReview=useCallback(async()=>{
    if(!reviewId)return;
    const version=++reviewReadVersion.current;
    const stale=()=>currentReviewId.current!==reviewId||reviewReadVersion.current!==version;
    try {
      const r=await request<Review>(`/reviews/${reviewId}`);
      if(stale())return;
      setReview(r);
      if(r.duration_ms)setDuration(r.duration_ms);
      const result=await request<{issues:Issue[]}>(`/reviews/${reviewId}/issues`);
      if(stale())return;
      setIssues(result.issues);
      setSelected(previous=>previous??result.issues[0]?.id??null);
      return r;
    }catch(e){if(!stale())throw e;}
  },[reviewId]);

  useEffect(()=>{
    if(view!=='review'||!reviewId||!csrf)return;
    let stopped=false;
    let timer:ReturnType<typeof setTimeout>;
    async function poll(){
      try {const r=await refreshReview();if(!stopped&&!terminal.has(r?.status??''))timer=setTimeout(poll,2000);}
      catch(e){if(!stopped){setError(e instanceof Error?e.message:'Could not refresh this review.');timer=setTimeout(poll,5000);}}
    }
    poll();return()=>{stopped=true;clearTimeout(timer);};
  },[view,reviewId,csrf,refreshReview]);

  function chooseFile(candidate:File|undefined){
    if(!candidate)return;
    setError('');
    if(!/\.(mp4|mov|webm)$/i.test(candidate.name)){setError('Choose an MP4, MOV or WebM video.');return;}
    if(candidate.size>300*1024*1024){setError('This video is larger than the 300 MB upload limit.');return;}
    if(candidate.size===0){setError('This file is empty. Choose a video with content.');return;}
    pendingAsset.current=null;uploadIdentity.current=crypto.randomUUID();setFile(candidate);
  }

  async function startReview(video:File,profileId=profile){
    if(!csrf||uploading)return;
    setError('');setUploading(true);setProgress(0);setUploadStage('Uploading your video');uploadCancelled.current=false;
    try {
      const chosen=profiles.find(p=>p.id===profileId);
      if(chosen?.minimum_allowance_usd){const latest=await refreshBudget();const blocked=allowanceBlock(chosen,latest);if(blocked)throw new Error(blocked);}
      if(uploadCancelled.current)return;
      let assetId=pendingAsset.current;
      if(!assetId){
        const body=new FormData();body.append('file',video);
        const asset=await new Promise<{id:string}>((resolve,reject)=>{
          const xhr=new XMLHttpRequest();uploadRequest.current=xhr;
          xhr.open('POST','/api/assets');xhr.setRequestHeader('X-CSRF-Token',csrf);xhr.timeout=180000;
          xhr.upload.onprogress=event=>{if(event.lengthComputable)setProgress(Math.round(event.loaded/event.total*100));};
          xhr.onload=()=>{try{const payload=JSON.parse(xhr.responseText);if(xhr.status>=200&&xhr.status<300)resolve(payload);else reject(new Error(typeof payload.detail==='string'?payload.detail:'Upload could not be accepted.'));}catch{reject(new Error('Upload returned an unreadable response.'));}};
          xhr.onerror=()=>reject(new Error('Connection interrupted. Please try your upload again.'));
          xhr.ontimeout=()=>reject(new Error('Upload timed out. Please try a smaller video.'));
          xhr.onabort=()=>reject(new Error('Upload cancelled.'));
          xhr.send(body);
        });
        assetId=asset.id;pendingAsset.current=assetId;
      }
      if(uploadCancelled.current){await request(`/assets/${assetId}`,{method:'DELETE',headers:{'X-CSRF-Token':csrf}});pendingAsset.current=null;return;}
      setUploadStage('Starting your review');
      if(!uploadIdentity.current)uploadIdentity.current=crypto.randomUUID();
      const result=await request<{id:string}>('/reviews',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf,'Idempotency-Key':uploadIdentity.current},body:JSON.stringify({asset_id:assetId,profile_id:profileId})});
      if(uploadCancelled.current){
        await request(`/reviews/${result.id}/cancel`,{method:'POST',headers:{'X-CSRF-Token':csrf}});
        await request(`/assets/${assetId}`,{method:'DELETE',headers:{'X-CSRF-Token':csrf}});
        pendingAsset.current=null;setFile(null);return;
      }
      pendingAsset.current=null;router.push(`/reviews/${result.id}`);
    }catch(e){if(!uploadCancelled.current||!(e instanceof Error)||e.message!=='Upload cancelled.')setError(e instanceof Error?e.message:'Review could not be started.');}
    finally{setUploading(false);uploadRequest.current=null;void refreshBudget();}
  }
  async function sample(){
    if(uploading)return;
    try{setError('');const response=await fetch('/studio/demo.mp4');if(!response.ok)throw new Error('Sample video is unavailable. You can upload your own video.');const video=new File([await response.blob()],'fravli-sample.mp4',{type:'video/mp4'});chooseFile(video);setProfile('fixture');await startReview(video,'fixture');}catch(e){setError(e instanceof Error?e.message:'Sample unavailable.');}
  }
  async function analyzeExistingUpload(){
    if(!review||!liveProfile||!csrf||actionBusy)return;
    const source=review,target=liveProfile;
    setActionBusy(true);setError('');
    try {
      const latest=await refreshBudget();
      const blocked=allowanceBlock(target,latest);
      if(blocked)throw new Error(blocked);
      const result=await request<{id:string}>('/reviews',{method:'POST',headers:{
        'Content-Type':'application/json','X-CSRF-Token':csrf,
        // Repeated submissions identify the same conversion, never another paid job.
        'Idempotency-Key':`fixture-to-ai:${source.id}:${target.id}`,
      },body:JSON.stringify({asset_id:source.asset_id,profile_id:target.id})});
      reviewReadVersion.current+=1;
      setReview(null);setIssues([]);setSelected(null);setDuration(0);
      router.push(`/reviews/${result.id}`);
    }catch(e){setError(e instanceof Error?e.message:'AI review could not be started.');}
    finally{setActionBusy(false);void refreshBudget();}
  }
  function seek(issue:Issue){setReviewTab('findings');setSelected(issue.id);if(player.current){player.current.currentTime=issue.start_ms/1000;setCurrentTime(issue.start_ms);}}
  async function cancelReview(){if(!review)return;setActionBusy(true);try{await request(`/reviews/${review.id}/cancel`,{method:'POST',headers:{'X-CSRF-Token':csrf}});await refreshReview();}catch(e){setError(e instanceof Error?e.message:'Could not cancel.');}finally{setActionBusy(false);}}
  async function deleteAsset(){if(!review)return;setActionBusy(true);try{await request(`/assets/${review.asset_id}`,{method:'DELETE',headers:{'X-CSRF-Token':csrf}});router.push('/library');}catch(e){setError(e instanceof Error?e.message:'Could not delete.');setDeleting(false);setActionBusy(false);}}

  const activeIssue=issues.find(i=>i.id===selected);
  const visibleIssues=issues.filter(i=>(filter==='all'||i.category===filter)&&(severityFilter==='all'||i.severity===severityFilter));
  const running=review&&!terminal.has(review.status);
  const errorText=review?.error?typeof review.error==='string'?review.error:review.error.message:'';
  const canPlay=review&&(review.media_ready!==false)&&(review.stage!=='queued'&&review.status!=='queued');

  return <div className={`studio-shell ${collapsed?'is-collapsed':''}`}>
    <a className="skip-link" href="#main">Skip to content</a>
    {mobileNav&&<button className="nav-scrim" aria-label="Close navigation" onClick={closeNav}/>}
    <aside ref={sidebarRef} className={`sidebar ${mobileNav?'is-open':''}`} inert={isMobile&&!mobileNav} role={isMobile?'dialog':undefined} aria-modal={isMobile&&mobileNav?true:undefined} aria-label="Workspace navigation" onKeyDown={event=>{
      if(!isMobile||!mobileNav)return;
      if(event.key==='Escape'){event.preventDefault();closeNav();}
      if(event.key==='Tab'){
        const items=Array.from(sidebarRef.current?.querySelectorAll<HTMLElement>('a[href],button:not([disabled])')??[]).filter(el=>el.offsetParent!==null);
        const first=items[0],last=items[items.length-1];
        if(event.shiftKey&&document.activeElement===first){event.preventDefault();last?.focus();}
        else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first?.focus();}
      }
    }}>
      {isMobile&&<button className="icon-button drawer-close" aria-label="Close navigation" onClick={closeNav}><X size={20}/></button>}
      <a className="brand" href="/" aria-label="Fravli home"><Mark/><span>fravli<span className="brand-period">.</span></span></a>
      <div className="workspace-caption"><span>YOUR WORKSPACE</span><span className="preview-dot"/></div>
      <Link href="/new" aria-label="New review" title="New review" className={`nav-new ${view==='new'?'current':''}`}><Plus size={19}/><span>New review</span><span className="nav-shortcut">↗</span></Link>
      <nav aria-label="Studio navigation">
        <Link href="/library" aria-label="Library" title="Library" className={view==='library'?'current':''}><FolderOpen size={19}/><span>Library</span></Link>
        <Link href="/settings" aria-label="Settings" title="Settings" className={view==='settings'?'current':''}><Settings2 size={19}/><span>Settings</span></Link>
      </nav>
      <div className="sidebar-bottom">
        <div className="studio-note"><div className="note-icon"><ScanEye size={20}/></div><strong>A second pair of eyes.</strong><p>You tell the story.<br/>We help you look closer.</p><a href="/how-it-works">How Fravli works <ArrowRight size={13}/></a></div>
        <div className="theme-switch" aria-label="Color theme"><button aria-pressed={theme==='light'} onClick={()=>changeTheme('light')} aria-label="Light theme"><Sun size={16}/><span>Light</span></button><button aria-pressed={theme==='dark'} onClick={()=>changeTheme('dark')} aria-label="Dark theme"><Moon size={16}/><span>Dark</span></button></div>
        <div className="session-label"><span className="session-avatar">Y</span><span><strong>Your workspace</strong><small>Private browser session</small></span></div>
        <button className="collapse-button" onClick={()=>{setCollapsed(!collapsed);localStorage.setItem('fravli-sidebar',collapsed?'expanded':'collapsed');}} aria-label={collapsed?'Expand sidebar':'Collapse sidebar'}><PanelLeftClose size={17}/><span>Collapse sidebar</span></button>
      </div>
    </aside>

    <div className="main-shell" inert={isMobile&&mobileNav}>
      <header className="topbar"><div className="breadcrumbs"><button ref={menuButton} className="icon-button mobile-menu" aria-label="Open navigation" onClick={()=>setMobileNav(true)}><Menu size={20}/></button><span>Workspace</span><ChevronRight size={14}/><strong>{titles[view]}</strong></div><div className="topbar-right"><Allowance budget={budget} ready={Boolean(csrf)} connected={Boolean(liveProfile)} refresh={()=>{void refreshBudget();void refreshProfiles().catch(()=>setProfiles(current=>current.map(p=>p.mode==='live'?{...p,available:false}:p)));}}/><a href="/how-it-works" aria-label="How Fravli works" className="icon-button"><CircleHelp size={19}/></a></div></header>
      <main id="main" className={`main-content view-${view}`}>
        {error&&<div className="error-banner" role="alert"><XCircle size={18}/><span>{error}</span><button aria-label="Dismiss error" onClick={()=>setError('')}><X size={17}/></button></div>}



        {view==='new'&&<>
          <div className="page-intro"><div className="eyebrow"><Frame size={14}/> THE REVIEW ROOM</div><h1>Great stories deserve<br/><span>a closer look.</span></h1><p>Bring your video. Find the moments worth another look.<br className="desktop-break"/> Keep your story in focus.</p></div>
          <div className="upload-layout">
            <section className={`upload-card ${dragging?'is-dragging':''}`} aria-label="Upload video" onDragOver={e=>{e.preventDefault();setDragging(true);}} onDragLeave={()=>setDragging(false)} onDrop={e=>{e.preventDefault();setDragging(false);if(!uploading)chooseFile(e.dataTransfer.files[0]);}}>
              <div className="upload-card-heading"><span><Upload size={17}/> Your next review</span><span className="small-label">01 / UPLOAD</span></div>
              {!file&&!uploading?<div className="drop-content"><div className="upload-art" aria-hidden="true"><div className="art-frame back"><Film size={30}/></div><div className="art-frame front"><Play size={30} fill="currentColor"/></div><span className="art-plus">+</span><span className="art-line"/></div><h2>Drop your video here</h2><p>or choose a file from your device</p><button className="button primary" disabled={loading||!csrf} onClick={()=>fileInput.current?.click()}><Plus size={17}/> Choose a video</button><div className="file-hint">MP4, MOV or WebM <span>·</span> Up to 300 MB{maxDuration!==null?` / ${maxDuration} seconds`:''}</div></div>:<div className="drop-content selected-file"><div className="file-glyph"><Film size={34}/></div><h2>{file?.name}</h2><p>{file?`${(file.size/1024/1024).toFixed(1)} MB`:'Preparing video'} <span>·</span> Ready for a closer look</p>{uploading?<div className="upload-progress" aria-live="polite"><div className="progress-label"><span><LoaderCircle className="spin" size={15}/>{uploadStage}</span><span>{progress}% uploaded</span></div><progress value={progress} max="100" aria-label="Upload progress"/><button className="text-button" onClick={()=>{uploadCancelled.current=true;uploadRequest.current?.abort();}}>Cancel upload</button></div>:<><button className="button primary" disabled={!csrf||!preferred?.available||Boolean(budgetBlock)} onClick={()=>file&&startReview(file)}>{isFixture?<Play size={17}/>:<ScanEye size={17}/>} {isFixture?'Start fixture review':'Start review'}<ArrowRight size={17}/></button><button className="text-button" onClick={()=>{setFile(null);pendingAsset.current=null;}}>Choose another video</button></>}</div>}
              <input ref={fileInput} className="sr-only" type="file" accept=".mp4,.mov,.webm" aria-label="Choose video file" onChange={e=>chooseFile(e.target.files?.[0])}/>
              <div className="upload-footer"><ShieldCheck size={16}/><span>Your video belongs to this private browser session.</span></div>
            </section>
            <aside className="setup-card"><div className="section-label"><SlidersHorizontal size={17}/> REVIEW SETUP</div><h2>Choose your lens.</h2><p className="muted">A review profile determines how your video is inspected.</p><label className="field-label" htmlFor="profile">Review profile</label><div className="select-wrapper"><select id="profile" value={profile} disabled={loading||uploading} onChange={e=>{setProfile(e.target.value);uploadIdentity.current=crypto.randomUUID();}}>{loading?<option>Connecting…</option>:profiles.map(p=><option key={p.id} value={p.id} disabled={!p.available}>{p.name}{!p.available?' · Not connected':''}</option>)}</select><ChevronDown size={16}/></div><p className="profile-description">{preferred?.description??'Connecting to the review service.'}</p>
              {preferred?.minimum_allowance_usd&&<p className="profile-description">This review sets aside up to {dollars(preferred.minimum_allowance_usd)} from Fravli’s shared review spending limit. Provider charges are billed separately to the connected account.</p>}
              {budgetBlock&&<p className="allowance-warning" role="status">{budgetBlock} The free fixture does not use allowance.</p>}
              {!loading&&!liveProfile&&<div className="connect-callout"><strong>Use your own Claude API key</strong><p>Connect in Settings to enable frame and transcript reviews. Saving a key does not start a review or verify available provider credit.</p><Link href="/settings#anthropic-connection" className="button secondary small">Connect Anthropic <ArrowRight size={14}/></Link></div>}
              <div className={`mode-note ${isFixture?'fixture-note':''}`}><Info size={17}/><div><strong>{isFixture?'Fixture preview, no AI analysis':'AI-assisted review'}</strong><p>{isFixture?'Try the complete workflow with clearly labelled sample notes. Findings are illustrative, even when you upload your own video.':'Selected video evidence is sent to the configured model. Review coverage and processing details before continuing.'}</p></div></div>
              <div className="setup-detail"><span><Clock3 size={15}/> Length</span><strong>{maxDuration===null?'Operator configured':`Up to ${maxDuration} seconds`}</strong></div><div className="setup-detail"><span><Monitor size={15}/> Format</span><strong>Portrait or landscape</strong></div>
            </aside>
          </div>
          <div className="sample-callout"><div><span className="sample-icon"><Play size={16}/></span><span><strong>Just looking around?</strong> Explore the workflow with our short sample.</span></div><button disabled={loading||uploading||!profiles.some(p=>p.id==='fixture'&&p.available)} onClick={sample}>Try a sample <ArrowRight size={16}/></button></div>
          <div className="process-strip"><div><span>01</span><div><strong>Bring your video</strong><p>No script or cast list needed.</p></div></div><ChevronRight/><div><span>02</span><div><strong>Review the findings</strong><p>Clear notes, honest coverage.</p></div></div><ChevronRight/><div><span>03</span><div><strong>Inspect the moment</strong><p>Every note has a place in time.</p></div></div></div>
        </>}

        {view==='review'&&<>
          <div className="review-heading"><div><Link href="/library" className="back-link"><ArrowLeft size={14}/> Library</Link><h1>{review?.filename??'Opening your review…'}</h1><div className="review-meta"><span><Film size={14}/>{duration?time(duration):'Preparing media'}</span><span>·</span><span>{review?.profile_id?humanize(review.profile_id):'Review'}</span>{review&&<Status status={review.status}/>}</div></div><div className="review-actions">{running&&<button className="button secondary small" disabled={actionBusy} onClick={cancelReview}>Cancel review</button>}<button className="icon-button" aria-label="Delete uploaded video" disabled={!review||actionBusy} onClick={()=>setDeleting(true)}><Trash2 size={18}/></button><Link href="/new" className="button secondary small"><Plus size={16}/> New review</Link></div></div>
          {isFixture&&review&&<div className="fixture-banner"><Info size={17}/><strong>Fixture preview</strong><span>These are demonstration notes, not AI findings about your video.</span></div>}
          {isFixture&&review&&['partial','completed'].includes(review.status)&&liveProfile&&<section className="fixture-upgrade" aria-label="Analyze this upload with AI"><div><strong>Ready for a real AI review?</strong><p>Use this existing upload with {liveProfile.name}. {liveProfile.description}</p>{liveProfile.minimum_allowance_usd&&<small>Sets aside up to {dollars(liveProfile.minimum_allowance_usd)} from Fravli’s shared review spending limit. Provider charges are billed separately to the connected account.</small>}{liveBudgetBlock&&<p role="status">{liveBudgetBlock}</p>}</div><button className="button primary small" disabled={!csrf||actionBusy||Boolean(liveBudgetBlock)} onClick={analyzeExistingUpload}>{actionBusy?<LoaderCircle className="spin" size={16}/>:<ScanEye size={16}/>} Run AI review</button></section>}
          {errorText&&<div className="error-banner" role="alert"><XCircle size={18}/><span>{errorText}</span></div>}
          {review?.mode==='live'&&terminal.has(review.status)&&<div className="review-summary"><span><Info size={15}/> AI suggestions · check against your video</span><button onClick={openCoverage}>{review.usage?.sampled_frames!==undefined?`${review.usage.sampled_frames} ${isEpisodeReview(review)?'images supplied':'frames reviewed'} · `:''}{review.usage?.rejected_candidates?`${review.usage.rejected_candidates} suggestions omitted · `:''}View coverage <ArrowRight size={13}/></button></div>}
          {review&&<section className="assessment-summary" aria-label="Video assessment scores">
            <div className="assessment-summary-heading"><strong>Video assessment</strong><span>Provisional ratings · click a criterion for evidence and scope</span></div>
            <div className="assessment-grid">{assessmentCriteria.map(criterion=>{const assessment=review.mode==='live'?review.assessments?.find(item=>item.category===criterion.category):undefined;const score=assessmentScore(assessment);return <button key={criterion.category} className="assessment-card" onClick={()=>setAssessmentCategory(criterion.category)} aria-haspopup="dialog" aria-label={`${criterion.title}: ${score===null?assessment?.status==='not_applicable'?'Not applicable':'Not assessed':`${score} of 5, provisional`}. View details`}><span className="assessment-card-title">{criterion.title}<ChevronRight size={13}/></span><strong className={score===null?'assessment-unrated':''}>{score===null?assessment?.status==='not_applicable'?'Not applicable':'Not assessed':<>{score}<small> / 5</small></>}</strong><span className="assessment-card-scope">{criterion.scope}</span></button>;})}</div>
          </section>}
          {review&&assessmentCategory&&<AssessmentDialog key={`${review.id}-${assessmentCategory}`} review={review} category={assessmentCategory} issues={issues} close={()=>setAssessmentCategory(null)} seekEvidence={timestamp=>{setAssessmentCategory(null);if(player.current){player.current.currentTime=timestamp/1000;setCurrentTime(timestamp);}}} openIssue={issue=>{setAssessmentCategory(null);setFilter('all');setSeverityFilter('all');seek(issue);requestAnimationFrame(()=>{const card=document.getElementById(`issue-${issue.id}`);if(card&&panelBody.current)panelBody.current.scrollTop+=card.getBoundingClientRect().top-panelBody.current.getBoundingClientRect().top-12;document.getElementById('tab-findings')?.focus();});}}/>}
          <div className={`review-layout ${review?'with-assessments':''}`}>
            <section className="player-panel" aria-label="Video and timeline"><div className="player-toolbar"><span><Frame size={15}/> SOURCE VIDEO</span><span className="small-label">Fit to canvas</span></div><div className="video-canvas">{canPlay?<><video key={review.asset_id} ref={player} src={`/api/assets/${review.asset_id}/media`} controls preload="metadata" playsInline onTimeUpdate={e=>setCurrentTime(e.currentTarget.currentTime*1000)} onLoadedMetadata={e=>{setDuration(e.currentTarget.duration*1000);setMediaError(false);}} onError={()=>setMediaError(true)} aria-label="Review video"/>{mediaError&&<div className="media-message"><Info size={22}/><p>Playback is not ready or unavailable.<br/>The original media may still be preparing.</p><button className="button secondary small" onClick={()=>{setMediaError(false);player.current?.load();}}>Retry playback</button></div>}</>:<div className="media-message"><LoaderCircle size={30} className="spin"/><p>Preparing your video</p></div>}</div>
              <div className="timeline-header"><span><Film size={15}/> Review timeline</span><strong>{time(currentTime)} <span>/ {time(duration)}</span></strong></div><div className="timeline"><input type="range" min="0" max={Math.max(duration,1)} value={Math.min(currentTime,duration||1)} step="100" aria-label="Seek video" onChange={e=>{const value=Number(e.target.value);if(player.current)player.current.currentTime=value/1000;setCurrentTime(value);}}/>
                <div className="timeline-track" aria-hidden="true"><div style={{width:`${duration?currentTime/duration*100:0}%`}}/></div><div className="timeline-markers">{visibleIssues.map(i=><button key={i.id} className={`marker ${selected===i.id?'selected':''}`} style={{left:`${Math.max(1,Math.min(99,duration?i.start_ms/duration*100:0))}%`}} aria-label={`${time(i.start_ms)} ${humanize(i.category)} ${i.severity}`} title={`${time(i.start_ms)} · ${humanize(i.category)}`} onClick={()=>{seek(i);requestAnimationFrame(()=>{const card=document.getElementById(`issue-${i.id}`);if(card&&panelBody.current)panelBody.current.scrollTop+=card.getBoundingClientRect().top-panelBody.current.getBoundingClientRect().top-12;document.getElementById('tab-findings')?.focus();});}}/>)}</div><div className="timeline-ticks"><span>00:00</span><span>{time(duration/4)}</span><span>{time(duration/2)}</span><span>{time(duration*3/4)}</span><span>{time(duration)}</span></div></div>
              <div className="evidence-footer"><ShieldCheck size={15}/><span>Source-aligned timestamps. Your original stays unchanged.</span></div>
            </section>
            <aside className="findings-panel" aria-label="Review findings">
              <div className="findings-heading"><div><h2>Review notes <span>{issues.length}</span></h2><p className="findings-subtitle">Inspect the evidence. Keep your judgment.</p></div><ScanEye size={20}/></div>
              <div className="review-tabs" role="tablist" aria-label="Review details">{reviewTabs.map(tab=><button key={tab} id={`tab-${tab}`} role="tab" aria-selected={reviewTab===tab} aria-controls={`panel-${tab}`} tabIndex={reviewTab===tab?0:-1} onClick={()=>setReviewTab(tab)} onKeyDown={event=>{const index=reviewTabs.indexOf(tab);const next=event.key==='ArrowRight'?(index+1)%3:event.key==='ArrowLeft'?(index+2)%3:event.key==='Home'?0:event.key==='End'?2:null;if(next!==null){event.preventDefault();setReviewTab(reviewTabs[next]);document.getElementById(`tab-${reviewTabs[next]}`)?.focus();}}}>{humanize(tab)}{tab==='findings'&&<span>{issues.length}</span>}</button>)}</div>
              <div ref={panelBody} className="review-panel-body">
              <section role="tabpanel" id="panel-findings" aria-labelledby="tab-findings" hidden={reviewTab!=='findings'} tabIndex={0}>
              {running&&<div className="stage-card" aria-live="polite"><LoaderCircle className="spin" size={20}/><div><strong>{humanize(review.stage||review.status)}</strong><p>You can leave this page. Your review keeps running.</p></div></div>}
              {!review&&!error&&<div className="empty-findings"><LoaderCircle className="spin"/><p>Loading review…</p></div>}
              {issues.length>0&&<div className="findings-filter"><label htmlFor="category">Show</label><select id="category" value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">All categories</option>{[...new Set(issues.map(i=>i.category))].map(cat=><option key={cat} value={cat}>{humanize(cat)}</option>)}</select><label className="sr-only" htmlFor="severity">Severity</label><select id="severity" value={severityFilter} onChange={e=>setSeverityFilter(e.target.value)}><option value="all">Any severity</option><option value="critical">Critical</option><option value="minor">Minor</option></select><span>{visibleIssues.length} of {issues.length}</span></div>}
              <div className="issue-list">{visibleIssues.map((issue,index)=><article id={`issue-${issue.id}`} key={issue.id} className={`issue-card ${selected===issue.id?'selected':''}`}><button className="issue-select" onClick={()=>seek(issue)} aria-expanded={selected===issue.id}><div className="issue-topline"><span className="timecode">{time(issue.start_ms)}</span><span className={`severity ${issue.severity}`}>{humanize(issue.severity)}</span></div><span className="issue-category">{humanize(issue.category)}<ChevronDown size={15}/></span><p>{issue.description}</p></button>{selected===issue.id&&<div className="issue-expanded">{issue.evidence_ids?.length>0&&<div className="evidence-images">{issue.evidence_ids.filter(id=>!review?.evidence?.find(e=>e.id===id)?.kind).slice(0,2).map((id,j)=><a key={id} href={`/api/evidence/${id}`} target="_blank" rel="noreferrer" aria-label={`Open evidence ${j+1} for finding ${index+1}`}><img src={`/api/evidence/${id}`} alt={`Source evidence ${j+1} for ${humanize(issue.category)}`} loading="lazy"/><span>{issue.evidence_ids.length>1?(j===0?'Reference frame':'Review frame'):'Source frame'}<ArrowDownToLine size={12}/></span></a>)}</div>}{issue.evidence_ids?.length>0&&<div className="evidence-seek">{issue.evidence_ids.slice(0,2).map((id,j)=>{const evidence=review?.evidence?.find(e=>e.id===id);return evidence?<button key={id} aria-label={`Seek evidence ${j+1} at ${time(evidence.timestamp_ms)}`} onClick={()=>{if(player.current)player.current.currentTime=evidence.timestamp_ms/1000;setCurrentTime(evidence.timestamp_ms);}}><Play size={11}/>{time(evidence.timestamp_ms)}</button>:null;})}</div>}{issue.evidence_ids.map(id=>review?.evidence?.find(e=>e.id===id)).filter(e=>e?.kind).map(e=><blockquote className="text-evidence" key={e!.id}><small>{e!.kind==='transcript'?'Automatic transcript':'Audio signal observation'}</small><p>{e!.text}</p></blockquote>)}<button className="jump-button" onClick={()=>seek(issue)}><Play size={14}/> Jump to {time(issue.start_ms)}<ArrowRight size={14}/></button></div>}</article>)}</div>
              {review&&terminal.has(review.status)&&issues.length===0&&<div className="empty-findings">{review.status==='failed'?<XCircle/>:review.status==='cancelled'?<XCircle/>:<Info/>}<h3>{review.status==='failed'?'Review could not finish':review.status==='cancelled'?'Review cancelled':'No findings retained'}</h3><p>{review.status==='completed'||review.status==='partial'?'This does not mean the video is flawless. Open Coverage to see what was checked and what is missing.':review.status==='failed'?'See the message above for what happened and how to continue.':'A cancelled AI call may still use reserved allowance. Check the allowance before starting another review.'}</p>{['completed','partial'].includes(review.status)&&<button className="button secondary small" onClick={openCoverage}>Explore coverage <ArrowRight size={14}/></button>}</div>}
              {issues.length>0&&visibleIssues.length===0&&<div className="empty-findings"><p>No findings match these filters.</p><button className="button secondary small" onClick={()=>{setFilter('all');setSeverityFilter('all');}}>Clear filters</button></div>}
              </section>
              <section role="tabpanel" id="panel-transcript" aria-labelledby="tab-transcript" hidden={reviewTab!=='transcript'} tabIndex={0}>
              {review?.transcript?.status==='ready'&&<div className="transcript-details"><h3>Automatic transcript</h3><p>Speech recognition can make mistakes. These words are evidence for review, not a verified script.</p><div>{review.transcript.segments.map(segment=><button key={segment.id} onClick={()=>{if(player.current)player.current.currentTime=segment.start_ms/1000;setCurrentTime(segment.start_ms);}}><span>{time(segment.start_ms)}</span>{segment.text}</button>)}</div></div>}
              {review?.transcript?.status!=='ready'&&<div className="empty-findings"><Info/><h3>Transcript unavailable</h3><p>{review?.transcript?.reason||'No automatic transcript is available for this review. You can still listen to the source video.'}</p></div>}
              </section>
              <section role="tabpanel" id="panel-coverage" aria-labelledby="tab-coverage" hidden={reviewTab!=='coverage'} tabIndex={0}>
          {review?.mode==='live'&&terminal.has(review.status)&&<p className="review-caution">AI findings are unverified suggestions. Check each one against the video before acting.</p>}
          {review?.mode==='live'&&terminal.has(review.status)&&review.usage?.sampled_frames!==undefined&&<p className="review-caution">{visualSamplingSummary(review)} {review.usage.verification?.status==='completed'?`A separate model pass retained ${review.usage.verification.accepted} of ${review.usage.verification.selected} checked visual suggestions. This is not human verification.`:review.usage.verification?.status==='unavailable'?(review.usage.verification.error_code==='provider_credits_exhausted'?'The AI provider has no usable credit for the visual cross-check. Visual suggestions were withheld; contact the demo owner to fund the provider connection. Its allowance remains held.':'The visual cross-check could not complete; visual suggestions were withheld. Its allowance remains held.'):review.usage.verification?.status==='not_needed'?'No visual candidates required a second pass. This does not establish that the video is free of defects.':'No separate visual cross-check ran for this review.'}</p>}
          {Boolean(review?.usage?.rejected_candidates)&&<div className="fixture-banner" role="status"><Info size={17}/><span>{review?.usage?.rejected_candidates} AI suggestion(s) were omitted because their evidence did not support them, a check was inconclusive, or the checking limit was reached. Review coverage remains partial.</span></div>}
              {review?.coverage&&<div className="coverage-details"><h3>Review coverage</h3><p className="coverage-intro">Coverage describes the checks performed, not a score for your video.</p><div>{review.coverage.map((c,index)=><div className="coverage-row" key={`${c.category}-${index}`}><div><strong>{humanize(c.category)}</strong><span className={`coverage-status coverage-${c.status}`}>{humanize(c.status)}</span></div>{c.reason&&<p>{c.reason}</p>}</div>)}</div></div>}
              {!review?.coverage&&<p className="review-caution">Coverage will appear when analysis is available.</p>}
              </section></div>
            </aside>
          </div><div className="review-bottom-note"><Info size={15}/><span>Fravli helps you inspect. Your editorial judgment makes the final call.</span>{activeIssue&&<span className="selected-caption">Selected: {time(activeIssue.start_ms)}</span>}</div>
        </>}

        {view==='library'&&<><div className="section-page-heading"><div><div className="eyebrow">YOUR WORKSPACE</div><h1>A little perspective.<br/><span>All in one place.</span></h1><p>Reviews from this browser session. Your next story starts here.</p></div><Link href="/new" className="button primary"><Plus size={17}/> New review</Link></div><div className="library-summary"><span><FolderOpen size={17}/> Session library</span><span>{history.length} review{history.length===1?'':'s'}</span></div>{loading?<div className="empty-library"><LoaderCircle className="spin"/><p>Loading your reviews…</p></div>:history.length===0?<div className="empty-library"><div className="empty-icon"><Film size={32}/></div><h2>Your story goes here.</h2><p>Upload a video to begin. Your reviews will appear here<br/>while this browser session is available.</p><Link href="/new" className="button primary"><Plus size={17}/> Review your first video</Link></div>:<div className="library-grid">{history.map(item=><Link href={`/reviews/${item.id}`} className="library-card" key={item.id}><div className="library-thumbnail"><Film size={38}/><span>{item.duration_ms?time(item.duration_ms):'VIDEO'}</span></div><div className="library-card-body"><h3>{item.filename}</h3><div><Status status={item.status}/><span className="library-mode">{item.mode==='fixture'||item.profile_id==='fixture'?'Fixture preview':humanize(item.profile_id)}</span></div><footer><span>{new Date(item.created_at).toLocaleDateString(undefined,{month:'short',day:'numeric'})}</span><ArrowRight size={16}/></footer></div></Link>)}</div>}<div className="library-privacy"><ShieldCheck size={17}/><p>This library belongs to your browser session. Clearing cookies loses access. Accounts and cross-device libraries are planned for a later release.</p></div></>}

        {view==='settings'&&<><div className="section-page-heading"><div><div className="eyebrow">MAKE YOURSELF AT HOME</div><h1>Your studio.<br/><span>Your perspective.</span></h1><p>A few thoughtful preferences for a clearer workspace.</p></div></div><section className="settings-card"><div><h2>Appearance</h2><p>Choose the light that feels right. Saved on this device.</p></div><div className="theme-options">{(['light','dark'] as const).map(t=><button key={t} aria-pressed={theme===t} className={`theme-option ${t}`} onClick={()=>changeTheme(t)}><span className="theme-mini"><i/><i/><i/></span><span>{t==='light'?<Sun size={16}/>:<Moon size={16}/>} {humanize(t)}{theme===t&&<Check size={16}/>}</span></button>)}</div></section><AnthropicConnection csrf={csrf} onChange={refreshProfiles}/><section className="settings-card"><div><h2>Review profiles</h2><p>Availability reflects configuration, not verified account credit or analysis quality.</p></div><div className="connection-list">{profiles.map(p=><div key={p.id}><div><strong>{p.name}</strong><p>{p.available?p.description:p.reason??'Not configured by the operator.'}</p></div><span className={`connection-state ${p.available?'available':''}`}>{p.available?'Available':'Not connected'}</span></div>)}</div></section><section className="settings-card privacy-settings"><ShieldCheck size={24}/><div><h2>A private session</h2><p>Your uploads and reviews are accessible through this browser session. You can delete an upload from its review. Account sign-in and cross-device history are planned.</p><a href="/privacy">Read about data handling <ArrowRight size={14}/></a></div></section></>}
      </main><footer className="app-footer"><span>Made for a closer look.</span><a href="/privacy">Privacy & data</a><a href="https://github.com/syedmouaazfarrukh/fravli" target="_blank" rel="noreferrer">GitHub <ArrowRight size={12}/></a></footer>
    </div>
    {deleting&&<DeleteDialog busy={actionBusy} cancel={()=>setDeleting(false)} confirm={deleteAsset}/>}
  </div>;
}


function Allowance({budget,ready,connected,refresh}:{budget:Budget|null;ready:boolean;connected:boolean;refresh:()=>void}) {
  const disclosure=useRef<HTMLDetailsElement>(null);
  useEffect(()=>{
    const outside=(event:PointerEvent)=>{if(disclosure.current&&!disclosure.current.contains(event.target as Node))disclosure.current.open=false;};
    const escape=(event:KeyboardEvent)=>{if(event.key==='Escape'&&disclosure.current?.open){disclosure.current.open=false;disclosure.current.querySelector('summary')?.focus();}};
    document.addEventListener('pointerdown',outside);document.addEventListener('keydown',escape);
    return()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',escape);};
  },[]);
  return <details ref={disclosure} className="allowance-control"><summary aria-label="Review spending limit and AI connection" aria-describedby="allowance-value" className={`allowance-trigger allowance-${!connected?'unavailable':budget?.status??'unavailable'}`}><span className="allowance-dot"/><span id="allowance-value">{!ready?'Connecting…':!connected?<strong>AI not connected</strong>:<>Review limit <strong>{!budget||budget.status==='unavailable'?'unavailable':budget.status==='expired'?'expired':budget.status==='exhausted'?'exhausted':`${dollars(budget.remaining_usd)} left`}</strong></>}</span><ChevronDown size={13}/></summary><section className="demo-allowance" aria-label="Spending limit breakdown" aria-live="polite">
          <div><span className="section-label">REVIEW SPENDING LIMIT</span><strong>{!budget||budget.status==='unavailable'?'Allowance unavailable':budget.status==='expired'?'Demo expired':`${dollars(budget.remaining_usd)} remaining of ${dollars(budget.limit_usd)}`}</strong><p>This is Fravli’s shared safety budget, not money or credit in an AI provider account. Anthropic and OpenRouter balances are unknown and separate.</p>{!connected&&<p>No AI profile is connected. The fixture preview uses no AI.</p>}<p>{!budget||budget.status==='unavailable'?'AI reviews pause when the allowance cannot be checked. The free fixture still works.':budget.status==='expired'?'Contact the demo owner to extend access. The free fixture still works.':budget.status==='exhausted'?'Demo allowance used up. Contact the demo owner for more. The free fixture still works.':'Each AI review reserves a maximum amount here. The connected provider bills its own account; actual charges may be lower.'}</p>{budget&&budget.status!=='unavailable'&&<small>Allocated {dollars(budget.allocated_usd)} · Held {dollars(budget.held_usd)}{budget.expires_at?` · Expires ${new Date(budget.expires_at).toLocaleString()}`:''}</small>}</div>
          <div className="allowance-actions"><button className="button secondary small" disabled={!ready} onClick={refresh} aria-label="Refresh review spending limit">Refresh</button><Link href="/settings#anthropic-connection" className="text-button">Manage AI connection <ArrowRight size={14}/></Link></div>
</section></details>;
}

function DeleteDialog({busy,cancel,confirm}:{busy:boolean;cancel:()=>void;confirm:()=>void}) {
  const dialog=useRef<HTMLDialogElement>(null);
  useEffect(()=>{dialog.current?.showModal();},[]);
  return <dialog ref={dialog} className="delete-dialog" onCancel={event=>{event.preventDefault();if(!busy)cancel();}} aria-labelledby="delete-title"><div className="delete-symbol"><Trash2 size={24}/></div><h2 id="delete-title">Delete this video?</h2><p>This removes the uploaded video, its evidence and review access. Any running review will be cancelled. This cannot be undone.</p><div><button className="button secondary" onClick={cancel} disabled={busy} autoFocus>Keep video</button><button className="button danger" onClick={confirm} disabled={busy}>{busy?<LoaderCircle size={16} className="spin"/>:<Trash2 size={16}/>} Delete video</button></div></dialog>;
}


const assessmentCriteria = [
  {category:'character_consistency',title:'Character consistency',scope:'Foxelli · core',description:'Look for changes in a character’s face, hair, outfit or apparent age between shots.'},
  {category:'continuity',title:'Continuity',scope:'Foxelli · core',description:'Look for props, locations, lighting or time of day changing without an explanation in the episode.'},
  {category:'visual_defect',title:'Visual defects',scope:'Foxelli · core',description:'Inspect distorted hands or faces, rendering glitches and illegible on-screen text. Lip sync is shown separately for clarity.'},
  {category:'lip_sync',title:'Lip sync',scope:'Foxelli · core visual',description:'Check whether visible mouth movement aligns with the audible speech. Foxelli includes lip sync within visual defects.'},
  {category:'audio',title:'Audio',scope:'Foxelli · additional',description:'Listen for wrong or missing voices, abrupt cuts and volume jumps. Matching additional-category strategist notes earns extra credit.'},
  {category:'story',title:'Story',scope:'Foxelli · additional',description:'Review the opening hook, slow stretches and whether the cliffhanger lands. Matching additional-category strategist notes earns extra credit.'},
];
function assessmentScore(assessment:Assessment|undefined):number|null {
  const value=assessment?.score;
  return assessment?.status==='assessed'&&typeof value==='number'&&Number.isFinite(value)&&value>=1&&value<=5?value:null;
}
function AssessmentDialog({review,category,issues,close,seekEvidence,openIssue}:{review:Review;category:string;issues:Issue[];close:()=>void;seekEvidence:(timestamp:number)=>void;openIssue:(issue:Issue)=>void}) {
  const dialog=useRef<HTMLDialogElement>(null);
  useEffect(()=>{
    const trigger=document.activeElement as HTMLElement|null;
    dialog.current?.showModal();
    const overflow=document.body.style.overflow;document.body.style.overflow='hidden';
    return()=>{document.body.style.overflow=overflow;trigger?.focus();};
  },[]);
  const criterion=assessmentCriteria.find(item=>item.category===category)!;
  const assessment=review.mode==='live'?review.assessments?.find(item=>item.category===category):undefined;
  const score=assessmentScore(assessment);
  const evidence=(review.evidence??[]).filter(item=>assessment?.evidence_ids?.includes(item.id));
  const related=issues.filter(issue=>issue.category===category||issue.evidence_ids.some(id=>assessment?.evidence_ids?.includes(id)));
  return <dialog ref={dialog} className="assessment-dialog" aria-labelledby="assessment-title" onCancel={event=>{event.preventDefault();close();}}>
    <header><div><span className="assessment-source">{criterion.scope}</span><h2 id="assessment-title">{criterion.title}</h2></div><button autoFocus className="icon-button" aria-label="Close assessment details" onClick={close}><X size={20}/></button></header>
    <div className="assessment-dialog-body">
      <section className="assessment-verdict"><strong>{score===null?assessment?.status==='not_applicable'?'Not applicable':'Not assessed':`${score} / 5 · Provisional`}</strong><p>{assessment?.rationale||'This review has no saved assessment for this criterion. A score cannot be inferred from its findings or from an empty result.'}</p>{score===null&&assessment?.status==='assessed'&&<p>No valid rating was returned, so no numerical score is shown.</p>}</section>
      <section><h3>Why this criterion?</h3><p>{criterion.description}</p><p>Included because Foxelli’s <cite>An AI reviewer for microdramas</cite> brief names this review area. The brief defines the scope; Fravli’s ratings below are a separate, provisional interpretation.</p></section>
      <section><h3>How to read this rating</h3><p>This is a Fravli rating of the assessed evidence, not an official Foxelli score or a measure of reviewer accuracy. A high score does not establish that the video is flawless.</p><ol className="rating-scale"><li>Major issues</li><li>Substantial issues</li><li>Mixed quality</li><li>Minor issues</li><li>No material issues in the assessed evidence</li></ol>{review.rating_rubric_version&&<small>Rating rubric: {review.rating_rubric_version}</small>}</section>
      <section><h3>Checks and limits</h3>{assessment?.checks?.length?<ul>{assessment.checks.map((check,index)=><li key={index}>{check}</li>)}</ul>:<p>No assessment checks recorded.</p>}{assessment?.limitations?.length?<ul className="assessment-limitations">{assessment.limitations.map((limit,index)=><li key={index}>{limit}</li>)}</ul>:<p>Review the Coverage tab for the analysis methods and their limits.</p>}</section>
      <section><h3>Supporting evidence</h3>{evidence.length?<div className="assessment-evidence">{evidence.map(item=><button key={item.id} onClick={()=>seekEvidence(item.timestamp_ms)}><Play size={14}/><span>Inspect {time(item.timestamp_ms)}{item.kind?` · ${humanize(item.kind)}`:''}</span><ArrowRight size={14}/></button>)}</div>:<p>No source evidence linked to this assessment.</p>}{related.length>0&&<><h3 className="related-heading">Related findings</h3><div className="assessment-evidence">{related.map(issue=><button key={issue.id} onClick={()=>openIssue(issue)}><span><strong>{time(issue.start_ms)}</strong> {issue.description}</span><ArrowRight size={14}/></button>)}</div></>}</section>
      <section className="foxelli-rubric"><h3>Foxelli’s separate reviewer evaluation</h3><p>Foxelli evaluates the reviewer against strategist notes. These weights are not video scores, and cannot be calculated from this rating.</p><dl>{[['Issues found','40%'],['False positives','25%'],['Approach','15%'],['Timecodes','10%'],['Cost and speed','10%']].map(([label,weight])=><div key={label}><dt>{label}</dt><dd>{weight}</dd></div>)}</dl><p>Audio and story matches earn extra credit. The brief does not specify a numerical pass threshold or a formula for converting these areas into an overall score.</p></section>
    </div>
  </dialog>;
}
