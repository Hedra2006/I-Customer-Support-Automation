
import {useEffect,useState} from 'react';
import {api} from './api'; import type {Ticket,Analytics} from './types'; import Badge from './components/Badge';
export default function App(){
 const [tickets,setTickets]=useState<Ticket[]>([]); const [stats,setStats]=useState<Analytics|null>(null);
 const [selected,setSelected]=useState<Ticket|null>(null); const [q,setQ]=useState(''); const [error,setError]=useState('');
 const [form,setForm]=useState({name:'',email:'',message:''});
 async function load(){try{setTickets(await api.tickets(q));setStats(await api.analytics());setError('')}catch{setError('Could not reach the API. Is the backend running on :8000 (or demo server)?')}}
 useEffect(()=>{load()},[]);
 async function open(id:string){setSelected(await api.ticket(id))}
 const draft=selected?.messages?.filter(m=>m.sender_type==='ai_draft'&&!m.approved).at(-1);
 return <div>
  <header className="bg-slate-900 text-white p-6"><h1 className="text-2xl font-extrabold">AI Customer Support Automation</h1>
  <p className="text-slate-300">Classification · sentiment · priority · routing · human-approved replies</p></header>
  <main className="max-w-6xl mx-auto p-6 space-y-6">
   {error&&<div role="alert" className="bg-red-50 border border-red-200 rounded-xl p-4">{error}</div>}
   <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
    {[['Total',stats?.total_tickets],['Open',stats?.open_tickets],['Resolved',stats?.resolved_tickets],['Critical',stats?.critical_tickets]]
     .map(([k,v])=><div key={k as string} className="bg-white rounded-2xl border p-5"><div className="text-slate-500">{k} tickets</div><div className="text-3xl font-extrabold">{v??'—'}</div></div>)}
   </section>
   <div className="flex gap-2"><input aria-label="Search tickets" className="border rounded-lg px-3 py-2 flex-1" placeholder="Search tickets…" value={q} onChange={e=>setQ(e.target.value)}/>
   <button className="bg-indigo-600 text-white font-bold rounded-lg px-4" onClick={load}>Search</button></div>
   <div className="grid md:grid-cols-2 gap-6 items-start">
    <section className="space-y-3"><h2 className="text-xl font-bold">Tickets</h2>
     {tickets.length===0?<div className="bg-white border rounded-2xl p-5">No tickets yet.</div>:
      tickets.map(t=><article key={t.id} tabIndex={0} onClick={()=>open(t.id)} className="bg-white border rounded-2xl p-5 cursor-pointer hover:border-indigo-400">
       <div className="flex gap-2 flex-wrap"><Badge>{t.priority}</Badge><Badge>{t.sentiment}</Badge><Badge>{t.status}</Badge></div>
       <h3 className="font-bold mt-2">{t.subject}</h3><p className="text-slate-500">{t.customer_name} · {t.category} → {t.department}</p></article>)}
    </section>
    <section className="space-y-6">
     <div className="bg-white border rounded-2xl p-5"><h2 className="text-xl font-bold">Ticket detail</h2>
      {!selected?<p className="text-slate-500">Select a ticket.</p>:<>
       <h3 className="font-bold mt-2">{selected.subject}</h3>
       <p className="mt-2"><b>AI summary:</b> {selected.analysis?.summary}</p>
       <div className="flex gap-2 mt-2 flex-wrap"><Badge>{selected.priority}</Badge><Badge>{selected.sentiment}</Badge><Badge>{selected.department}</Badge></div>
       <h4 className="font-bold mt-4">Conversation</h4>
       {selected.messages?.map(m=><p key={m.id} className="mt-1"><b>{m.sender_type}:</b> {m.body}</p>)}
       {draft&&<><h4 className="font-bold mt-4">Suggested reply — human approval required</h4>
        <textarea id="draft" className="w-full border rounded-lg p-3" rows={5} defaultValue={draft.body}/>
        <button className="bg-indigo-600 text-white font-bold rounded-lg px-4 py-2 mt-2"
         onClick={async()=>{await api.approve(selected.id,(document.getElementById('draft') as HTMLTextAreaElement).value);load();open(selected.id)}}>Approve & send</button></>}
       <div className="flex gap-2 mt-4">
        <button className="bg-indigo-50 font-bold rounded-lg px-3 py-2" onClick={async()=>{await api.patch(selected.id,{status:'in_progress'});load();open(selected.id)}}>In progress</button>
        <button className="bg-indigo-50 font-bold rounded-lg px-3 py-2" onClick={async()=>{await api.patch(selected.id,{status:'resolved'});load();open(selected.id)}}>Resolve</button>
       </div></>}
     </div>
     <form className="bg-white border rounded-2xl p-5 space-y-3" onSubmit={async e=>{e.preventDefault();const t=await api.create(form);load();if(t.id)open(t.id)}}>
      <h2 className="text-xl font-bold">New customer message</h2>
      <input required className="w-full border rounded-lg px-3 py-2" placeholder="Customer name" onChange={e=>setForm({...form,name:e.target.value})}/>
      <input type="email" className="w-full border rounded-lg px-3 py-2" placeholder="Email" onChange={e=>setForm({...form,email:e.target.value})}/>
      <textarea required className="w-full border rounded-lg px-3 py-2" rows={4} placeholder="Customer message…" onChange={e=>setForm({...form,message:e.target.value})}/>
      <button className="bg-indigo-600 text-white font-bold rounded-lg px-4 py-2">Classify, route & draft</button>
     </form>
     <div className="bg-white border rounded-2xl p-5"><h2 className="text-xl font-bold">Analytics</h2>
      <pre className="overflow-auto text-sm mt-2">{JSON.stringify(stats,null,2)}</pre></div>
    </section>
   </div>
  </main></div>;
}
