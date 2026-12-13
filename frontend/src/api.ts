const H={'Authorization':'Bearer '+(import.meta.env.VITE_API_TOKEN||'demo-admin-token'),'Content-Type':'application/json'};
export const api={
 tickets:(q='')=>fetch('/api/tickets?q='+encodeURIComponent(q),{headers:H}).then(r=>r.json()),
 ticket:(id:string)=>fetch('/api/tickets/'+id,{headers:H}).then(r=>r.json()),
 analytics:()=>fetch('/api/analytics',{headers:H}).then(r=>r.json()),
 create:(body:any)=>fetch('/api/messages',{method:'POST',headers:H,body:JSON.stringify(body)}).then(r=>r.json()),
 approve:(id:string,edited_text:string)=>fetch(`/api/tickets/${id}/approve-reply`,{method:'POST',headers:H,body:JSON.stringify({edited_text})}).then(r=>r.json()),
 patch:(id:string,body:any)=>fetch('/api/tickets/'+id,{method:'PATCH',headers:H,body:JSON.stringify(body)}).then(r=>r.json()),
};
