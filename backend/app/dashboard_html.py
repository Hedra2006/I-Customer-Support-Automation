DASHBOARD_HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>AI Support Automation</title>
<style>
*{box-sizing:border-box}body{font-family:Inter,system-ui,sans-serif;margin:0;background:#f6f7fb;color:#172033}
header{background:#111827;color:#fff;padding:20px 28px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px}
main{max-width:1200px;margin:auto;padding:24px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}
.card{background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:18px;box-shadow:0 2px 10px #0001}
.num{font-size:32px;font-weight:800}.muted{color:#667085}input,select,textarea,button{padding:10px 12px;border:1px solid #d0d5dd;border-radius:9px;font:inherit}
button{background:#4f46e5;color:#fff;border:0;cursor:pointer;font-weight:700}button.secondary{background:#eef2ff;color:#3730a3}
.row{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0}.ticket{cursor:pointer}.ticket:hover{border-color:#818cf8}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;background:#eef2ff;font-size:12px;font-weight:700}
.Critical{background:#fee4e2}.High{background:#fef0c7}.Medium{background:#e0eaFF}.Low{background:#dcfae6}
pre{white-space:pre-wrap;background:#f9fafb;padding:12px;border-radius:10px}form{display:grid;gap:10px}
@media(max-width:640px){main{padding:14px}}
</style></head><body>
<header><div><h1 style="margin:0">AI Customer Support Automation</h1><div>Human-approved AI replies · Demo mode</div></div>
<div class="badge">Token: demo-admin-token</div></header>
<main>
<section class="grid" id="stats" aria-label="Overview statistics"></section>
<div class="row"><input id="q" placeholder="Search tickets…" aria-label="Search">
<select id="priority"><option value="">All priorities</option><option>Critical</option><option>High</option><option>Medium</option><option>Low</option></select>
<select id="status"><option value="">All statuses</option><option>open</option><option>in_progress</option><option>waiting_customer</option><option>resolved</option></select>
<button onclick="load()">Refresh</button></div>
<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(320px,1fr))">
<section><h2>Tickets</h2><div id="tickets" style="display:grid;gap:12px"></div></section>
<section><h2>Ticket detail</h2><div class="card" id="detail">Select a ticket to see AI summary, sentiment, conversation and suggested reply.</div>
<h2>New customer message</h2><form class="card" onsubmit="createTicket(event)">
<input name="name" required placeholder="Customer name"><input name="email" type="email" placeholder="Email">
<textarea name="message" required rows="4" placeholder="Customer message…"></textarea>
<button>Classify, route &amp; draft reply</button><div id="msg" class="muted"></div></form>
<h2>Analytics</h2><div class="card"><pre id="analytics">Loading…</pre></div></section></div>
</main><script>
const H={'Authorization':'Bearer demo-admin-token','Content-Type':'application/json'};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function load(){
 const a=await(await fetch('/api/analytics',{headers:H})).json();
 stats.innerHTML=[['Total',a.total_tickets],['Open',a.open_tickets],['Resolved',a.resolved_tickets],['Critical',a.critical_tickets]]
  .map(([k,v])=>`<div class="card"><div class="muted">${k} tickets</div><div class="num">${v}</div></div>`).join('');
 analytics.textContent=JSON.stringify(a,null,2);
 const qs=new URLSearchParams({q:q.value,priority:priority.value,status:status.value});
 const ts=await(await fetch('/api/tickets?'+qs,{headers:H})).json();
 tickets.innerHTML=ts.length?ts.map(t=>`<article class="card ticket" tabindex="0" onclick="show('${t.id}')">
  <span class="badge ${t.priority}">${t.priority}</span> <span class="badge">${esc(t.sentiment)}</span> <span class="badge">${esc(t.status)}</span>
  <h3>${esc(t.subject)}</h3><div class="muted">${esc(t.customer_name)} · ${esc(t.category)} → ${esc(t.department)}</div></article>`).join('')
  :'<div class="card">No tickets match. Try clearing filters.</div>';
}
async function show(id){
 const t=await(await fetch('/api/tickets/'+id,{headers:H})).json();
 const draft=[...t.messages].reverse().find(m=>m.sender_type==='ai_draft'&&!m.approved);
 detail.innerHTML=`<h3>${esc(t.subject)}</h3><p><b>AI summary:</b> ${esc(t.analysis?.summary||'')}</p>
 <p><span class="badge ${t.priority}">${t.priority}</span> <span class="badge">${esc(t.sentiment)}</span>
 <span class="badge">${esc(t.category)}</span> <span class="badge">${esc(t.department)}</span></p>
 <h4>Conversation</h4>${t.messages.map(m=>`<p><b>${esc(m.sender_type)}:</b> ${esc(m.body)}</p>`).join('')}
 ${draft?`<h4>Suggested reply (human approval required)</h4><textarea id="draft" rows="5" style="width:100%">${esc(draft.body)}</textarea>
 <div class="row"><button onclick="approve('${t.id}')">Approve &amp; send</button></div>`:''}
 <div class="row"><button class="secondary" onclick="setStatus('${t.id}','in_progress')">In progress</button>
 <button class="secondary" onclick="setStatus('${t.id}','resolved')">Resolve</button></div>`;
}
async function approve(id){await fetch(`/api/tickets/${id}/approve-reply`,{method:'POST',headers:H,body:JSON.stringify({edited_text:draft.value})});load();show(id)}
async function setStatus(id,status){await fetch('/api/tickets/'+id,{method:'PATCH',headers:H,body:JSON.stringify({status})});load();show(id)}
async function createTicket(e){e.preventDefault();const f=new FormData(e.target);
 const r=await fetch('/api/messages',{method:'POST',headers:H,body:JSON.stringify(Object.fromEntries(f))});
 const t=await r.json();msg.textContent=r.ok?`Created: ${t.category} · ${t.priority} → ${t.department}`:t.error;load();if(t.id)show(t.id)}
load();
</script></body></html>"""
