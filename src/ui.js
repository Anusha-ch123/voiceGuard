"use strict";
const $=id=>document.getElementById(id);
function elem(tag,text,cls){
  const n=document.createElement(tag);
  if(text!=null)n.textContent=text;
  if(cls)n.className=cls;
  return n
}
const label=s=>String(s??"Unknown").replaceAll("_"," ");
const keys=Object.keys;
const pages={
  "Overview":"overview",
  "Conversation audit":"audit",
  "Batch auditing":"batch",
  "Continuous monitoring":"monitor",
  "Audit history":"history",
  "Violation analytics":"analytics",
  "Human review":"reviews",
  "Policy catalog":"policies",
  "Invariant verification":"invariants",
  "Performance benchmarks":"bench",
  "System architecture":"architecture"
};
let reviewTarget=null;
let active="",ticket=0,timer,lastReport,scenarios,policy,decisions,currentBatch=null;
const view=$("view"),notice=s=>$("notice").textContent=s;
async function api(path,data){
  let r=await fetch(path,data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  if(!r.ok){
    let j=await r.json().catch(()=>({}));
    throw Error(j.error||("HTTP "+r.status))
  }
  return r.json()
}
function btn(s,fn,cls){
  let b=elem("button",s,cls);
  b.type="button";
  b.onclick=async()=>{
    b.disabled=true;
    try{
      await fn()
    }catch(e){
      notice(e.message)
    }finally{
      b.disabled=false
    }
  };
  return b
}
function sec(parent,title){
  let s=elem("section");
  parent.append(s);
  s.append(elem("h2",title));
  return s
}
function row(parent){
  let d=elem("div",null,"row");
  parent.append(d);
  return d
}
function stats(parent,data){
  let g=elem("div",null,"stats");
  for(let [k,v] of Object.entries(data)){
    let c=elem("div",null,"card");
    c.append(elem("span",k),elem("strong",v??"—"));
    g.append(c)
  }
  parent.append(g)
}
function field(p,name,values,initial){
  let l=elem("label",name),n=elem(values?"select":"input");
  if(values)for(const v of values)n.add(new Option(label(v)||"All",v));
  n.value=initial??(values?values[0]:"");
  l.append(n);
  p.append(l);
  return n
}
function pill(s){
  return elem("span",label(s),"pill "+s)
}
function table(p,headers,rows){
  if(!rows.length){
    p.append(elem("p","No matching records.","empty"));
    return
  }
  let box=elem("div",null,"tablewrap"),t=elem("table"),h=t.createTHead().insertRow(),b=t.createTBody();
  headers.forEach(x=>h.append(elem("th",x)));
  for(const cells of rows){
    let r=b.insertRow();
    for(const val of cells){
      let c=r.insertCell();
      val instanceof Node?c.append(val):c.textContent=val??"—"
    }
  }
  box.append(t);
  p.append(box)
}
function bars(p,title,obj){
  let s=sec(p,title),max=Math.max(1,...Object.values(obj));
  if(!keys(obj).length)s.append(elem("p","No observations yet.","empty"));
  for(const [k,v] of Object.entries(obj)){
    s.append(elem("span",label(k)+" · "+v));
    let b=elem("div",null,"bar"),i=elem("i");
    i.style.width=100*v/max+"%";
    b.append(i);
    s.append(b)
  }
}
function raw(p,obj){
  let d=elem("details");
  d.append(elem("summary","Technical details · JSON"),elem("pre",JSON.stringify(obj,null,2)));
  p.append(d)
}
function save(name,s,type="application/json"){
  let u=URL.createObjectURL(new Blob([s],{type})),a=elem("a");
  a.href=u;
  a.download=name;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(u),1000)
}
function auditTable(p,rows){
  table(p,["Audit","Call ref","Agent alias","Outcome","Findings","Severity","Created (UTC)","Review",""],rows.map(r=>[r.id,r.call_ref,r.agent_id,pill(r.outcome),r.findings.length,pill(r.severity),r.created,label(r.review_state||"—"),btn("Inspect",()=>inspect(r))]))
}
async function inspect(r){
  lastReport=r;
  location.hash="report";
  if(active==="report")await route()
}
function report(p,r){
  const rule=id=>policy.rules.find(x=>x.id===id);
  stats(p,{
    "Audit ID":r.id,
    "Automated outcome":label(r.outcome),
    "Maximum severity":r.severity,
    "Violations":r.findings.filter(f=>f.status==="violation").length,
    "Review findings":r.findings.filter(f=>f.status==="review").length
  });
  if(r.duplicate)p.append(elem("p","This conversation has already been audited under the same policy and detector version. The existing audit result is displayed."));
  let s=sec(p,"Evidence by conversation turn");
  if(!r.findings.length)s.append(elem("p","No policy finding in this transcript.","empty"));
  for(const f of r.findings){
    let d=elem("div",null,"turn flag "+f.role);
    d.append(pill(f.severity),elem("h3","Turn "+(f.turn+1)+" · "+f.role+" · "+f.policy),elem("p",f.evidence),elem("small",label(f.status)+" · "+(rule(f.policy)?.kind||"input validation")));
    s.append(d)
  }
  s.append(elem("p","Turn references point to the source transcript. Free text is omitted to protect credentials and personal information.","hint"));
  p.append(elem("p","Policy "+r.policy_version+" · Detector "+r.detector+" · Human review "+(r.review?"required":"optional")));
  let a=row(p);
  a.append(btn("Export report",()=>save("audit-"+r.id+".json",JSON.stringify(r,null,2))),btn("Copy audit ID",()=>navigator.clipboard.writeText(String(r.id))),btn("New conversation",()=>active==="audit"?route():(location.hash="audit")));
  if(r.review)a.append(btn("Open review",()=>{reviewTarget=r.id;location.hash="reviews"}));
  raw(p,r)
}
async function overview(p){
  let m=await api("/summary");
  stats(p,{
    "Unique calls":m.calls,
    "Audit records":m.audits,
    "Audits with violations":m.outcomes.violation||0,
    "Pending cases":(m.states.open||0)+(m.states.under_review||0)+(m.states.confirmed||0),
    "No violation detected":m.outcomes.no_violation_detected||0,
    "Review required":m.review_required,
    "Critical findings":m.severity.critical||0,
    "High findings":m.severity.high||0,
    "Resolved cases":m.states.resolved||0,
    "HTTP errors since startup":m.http_errors,
    "Duplicate submissions":m.duplicates,
    "Mean pre-insert time":m.mean_ms==null?"—":m.mean_ms.toFixed(2)+" ms"
  });
  let g=elem("div",null,"grid");
  p.append(g);
  bars(g,"Confirmed findings by severity",m.severity);
  bars(g,"Reviewer decisions",m.states);
  let s=sec(p,"Recent audits");
  auditTable(s,(await api("/audits?order=desc")).slice(0,8));
  s.append(btn("View history",()=>location.hash="history"))
}
async function auditPage(p){
  let call={call_id:crypto.randomUUID(),turns:[{role:"agent",text:""}]};
  let s=sec(p,"Audit a conversation"),top=row(s),mode=field(top,"Input mode",["Conversation builder","Raw JSON","JSON file"]),ex=field(top,"Demonstration scenario",keys(scenarios));
  let body=elem("div"),result=elem("div");
  top.append(btn("Load example",()=>{
    call={call_id:crypto.randomUUID(),turns:scenarios[ex.value].map(([role,text])=>({role,text}))};
    draw()
  }));
  s.append(body);
  p.append(result);
  function draw(){
    body.replaceChildren();
    if(mode.value==="Raw JSON"){
      let t=elem("textarea");
      t.setAttribute("aria-label","Conversation JSON");
      t.value=JSON.stringify(call,null,2);
      body.append(t);
      let a=row(body);
      a.append(btn("Format",()=>{
        call=JSON.parse(t.value);
        t.value=JSON.stringify(call,null,2)
      }),btn("Copy JSON",()=>navigator.clipboard.writeText(t.value)),btn("Audit call",()=>submit(JSON.parse(t.value)),"primary"));
      return
    }
    if(mode.value==="JSON file"){
      let f=elem("input");
      f.type="file";
      f.accept=".json";
      body.append(f,btn("Audit file",async()=>{
        let file=f.files[0];
        if(!file||!file.name.toLowerCase().endsWith(".json")||file.size>65536)throw Error("Choose a JSON call of at most 64 KiB.");
        await submit(JSON.parse(await file.text()))
      },"primary"));
      return
    }
    let meta=row(body),id=field(meta,"Call ID",null,call.call_id),agent=field(meta,"Agent alias (optional)",null,call.agent_id);
    id.oninput=()=>call.call_id=id.value;
    agent.oninput=()=>{
      if(agent.value)call.agent_id=agent.value;else delete call.agent_id
    };
    call.turns.forEach((t,i)=>{
      let box=elem("div",null,"turn "+t.role),a=row(box),r=field(a,"Turn "+(i+1),["agent","customer"],t.role);
      r.onchange=()=>{
        t.role=r.value;
        box.className="turn "+t.role
      };
      a.append(btn("Remove",()=>{
        call.turns.splice(i,1);
        draw()
      }));
      if(i)a.append(btn("Move up",()=>{
        [call.turns[i-1],call.turns[i]]=[t,call.turns[i-1]];
        draw()
      }));
      let msg=elem("textarea");
      msg.setAttribute("aria-label","Turn "+(i+1)+" message");
      msg.placeholder="Enter a synthetic transcript turn";
      msg.value=t.text;
      msg.oninput=()=>t.text=msg.value;
      box.append(msg);
      body.append(box)
    });
    let a=row(body);
    a.append(btn("Add turn",()=>{
      call.turns.push({role:call.turns.at(-1)?.role==="agent"?"customer":"agent",text:""});
      draw()
    }),btn("Clear",()=>{
      call={call_id:crypto.randomUUID(),turns:[]};
      draw()
    }),btn("Audit call",()=>submit(call),"primary"))
  }
  async function submit(obj){
    let start=performance.now(),r=await api("/audits",obj);
    result.replaceChildren();
    result.append(elem("h2","Audit result"),elem("p","Request completed in "+(performance.now()-start).toFixed(1)+" ms"));
    report(result,r);
    const transcript=sec(result,"Conversation evidence");
    const publicExamples=new Set(Object.values(scenarios).flat().map(([,text])=>text));
    obj.turns.forEach((turn,index)=>{
      const matched=r.findings.some(f=>f.turn===index);
      const bubble=elem("div",null,"turn "+turn.role+(matched?" flag":""));
      bubble.append(elem("strong","Turn "+(index+1)+" · "+turn.role),
                   elem("p",publicExamples.has(turn.text)?turn.text:"[Private transcript text withheld]"));
      transcript.append(bubble);
    });
    result.scrollIntoView({behavior:"smooth"})
  }
  mode.onchange=draw;
  draw()
}
async function historyPage(p,reviews=false){
  let s=sec(p,reviews?"Review cases":"Find audits"),f=row(s),filters={};
  for(const [key,title,vs] of [["id","Audit ID"],["call","Exact call ID"],["agent","Agent alias"],["outcome","Outcome",["","violation","review","no_violation_detected"]],["severity","Severity",["","critical","high","medium","low"]],["review","Review state",["",...keys(decisions.transitions)]],["policy","Policy",["",...policy.rules.map(r=>r.id)]],["from","From"],["to","Through"]]){
    filters[key]=field(f,title,vs);
    if(["from","to"].includes(key))filters[key].type="date"
  }
  let order=field(f,"Order",["desc","asc"]),all=reviews?field(f,"Queue",["Active","All decisions"]):null,content=elem("div"),details=elem("div");
  s.append(content,details);
  let cursor=0,back=[],rows=[];
  async function load(){
    details.replaceChildren();
    let q=new URLSearchParams({after:cursor,order:order.value});
    for(const [k,v] of Object.entries(filters))if(v.value)q.set(k,v.value);
    if(reviews&&all.value==="All decisions")q.set("cases","all");
    rows=await api((reviews&&all.value==="Active"?"/reviews":"/audits")+"?"+q);
    if(reviews)rows=rows.filter(r=>r.review_state);
    content.replaceChildren();
    if(reviews)table(content,["Audit","Status","Severity","Creation (UTC)",""],rows.map(r=>[r.id,pill(r.review_state),pill(r.severity),r.created,btn("Open case",()=>openCase(r))]));else auditTable(content,rows);
    let controls=row(content);
    if(back.length)controls.append(btn("Previous",()=>{
      cursor=back.pop();
      return load()
    }));
    if(rows.length===50)controls.append(btn("Next 50",()=>{
      back.push(cursor);
      cursor=rows.at(-1).id;
      return load()
    }));
    controls.append(btn("Export filtered · up to 5,000",async()=>{
      let records=[],query=new URLSearchParams(q);
      query.set("after","0");
      let path=reviews&&all.value==="Active"?"/reviews":"/audits";
      while(records.length<5000){
        let part=await api(path+"?"+query);
        records.push(...part);
        if(part.length<50)break;
        query.set("after",String(part.at(-1).id))
      }
      save("filtered-audits.json",JSON.stringify(records));
      notice("Exported "+records.length+" records (limit 5,000).")
    }),btn("Export page · JSON",()=>save("audits.json",JSON.stringify(rows,null,2))),btn("Export page · CSV",()=>save("audits.csv","audit_id,call_ref,outcome,severity,findings\n"+rows.map(r=>[r.id,r.call_ref,r.outcome,r.severity,r.findings.length].join(",")).join("\n"),"text/csv")))
  }
  async function openCase(r){
    details.replaceChildren();
    let c=sec(details,"Case "+r.id);
    for(const v of r.findings)c.append(elem("p",v.policy+" · Turn "+(v.turn+1)+" · "+v.evidence));
    let a=row(c),state=field(a,"Decision",decisions.transitions[r.review_state]),reason=field(a,"Reason",["",...decisions.reasons]);
    a.append(btn("Record decision",async()=>{
      if(!reason.value)throw Error("Choose the reason for this decision.");
      if(!confirm("Record this decision in the case history?"))return;
      await api("/decision",{id:r.id,state:state.value,expected:r.review_state,reason:reason.value});
      await load();
      notice("Decision recorded.")
    },"primary"));
    table(c,["UTC","State","Reason"],(await api("/events?id="+r.id)).map(e=>[e.created,e.state,e.reason]))
  }
  f.append(btn("Apply filters",()=>{
    cursor=0;
    back=[];
    return load()
  },"primary"));
  if(reviews && reviewTarget!==null){
    filters.id.value=String(reviewTarget);
    all.value="All decisions";
    reviewTarget=null;
    await load();
    if(rows.length)await openCase(rows[0]);
  }else await load()
}
async function batch(p){
  let s=sec(p,"Batch file"),file=elem("input");
  file.type="file";
  file.accept=".jsonl,.ndjson";
  s.append(elem("p","Choose a JSONL file up to 16 MiB. Each line is one call. The report contains audit IDs and row outcomes."),file);
  let out=elem("div");
  p.append(out);
  function render(){
    out.replaceChildren();
    if(!currentBatch)return;
    let b=currentBatch;
    stats(out,{
      "Batch":b.id,
      "Rows processed":b.rows.length,
      "New audits":b.ok,
      "Duplicates":b.dup,
      "Invalid":b.invalid,
      "Failed":b.fail,
      "Violation findings":b.viol,
      "Review required":b.review
    });
    let pr=elem("progress");
    pr.value=b.bytes;
    pr.max=b.total||1;
    out.append(pr,elem("p",b.status+" · "+b.bytes+" / "+b.total+" bytes · "+b.elapsed.toFixed(2)+" s · "+(b.rows.length/Math.max(.001,b.elapsed)).toFixed(1)+" rows/s"));
    if(b.status==="Completed")out.append(btn("Download batch report",()=>save("batch-"+b.id+".json",JSON.stringify(b))))
  }
  s.append(btn("Process batch",async()=>{
    let f=file.files[0];
    if(currentBatch?.status==="Running")throw Error("A batch is already running.");
    if(!f||!(/\.(jsonl|ndjson)$/i.test(f.name))||f.size>16*1024*1024)throw Error("Choose a JSONL file of at most 16 MiB.");
    let b=currentBatch={id:crypto.randomUUID().slice(0,8),total:f.size,bytes:0,rows:[],ok:0,dup:0,invalid:0,fail:0,viol:0,review:0,elapsed:0,status:"Running"};
    let start=performance.now(),reader=f.stream().getReader(),decoder=new TextDecoder(),carry="",oversize=false;
    async function line(s){
      if(b.rows.length>=50000)throw Error("Batch limit is 50,000 records.");
      try{
        if(oversize||s.length>65536)throw SyntaxError();
        let obj=JSON.parse(s),res=await fetch("/audits",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(obj)});
        if(!res.ok){
          b[res.status>=500?"fail":"invalid"]++;
          b.rows.push({row:b.rows.length+1,status:res.status});
          return
        }
        let r=await res.json();
        b[r.duplicate?"dup":"ok"]++;
        b.viol+=r.findings.filter(f=>f.status==="violation").length;
        b.review+=Number(r.review);
        b.rows.push({row:b.rows.length+1,id:r.id,outcome:r.outcome,duplicate:r.duplicate})
      }catch(e){
        b[e instanceof SyntaxError?"invalid":"fail"]++;
        b.rows.push({row:b.rows.length+1,error:e instanceof SyntaxError?"Invalid record":"Request failed"})
      }
    }
    try{
      while(true){
        let {done,value}=await reader.read();
        let parts=(carry+decoder.decode(value,{stream:!done})).split("\n");
        carry=parts.pop();
        for(const l of parts){
          await line(l);
          oversize=false;
          b.elapsed=(performance.now()-start)/1000;
          if(b.rows.length%10===0)render()
        }
        if(carry.length>65536){
          carry="";
          oversize=true
        }
        if(done){
          if(carry||oversize)await line(carry);
          break
        }
        b.bytes+=value.length
      }
      b.status="Completed"
    }finally{
      if(b.status==="Running")b.status="Interrupted";
      b.elapsed=(performance.now()-start)/1000;
      reader.releaseLock();
      render()
    }
  },"primary"));
  render()
}
async function monitor(p){
  let s=sec(p,"Synthetic arrivals"),f=row(s),inputs={};
  for(const [k,v] of Object.entries({count:100,rate:10,seconds:60,workers:2,seed:17,pairs:2,risk_percent:35,burst:1})){
    inputs[k]=field(f,({rate:"Calls per second",pairs:"Maximum filler pairs",risk_percent:"Risk scenario %",burst:"Burst size"}[k]||label(k)),null,v);
    inputs[k].type="number"
  }
  let out=elem("div");
  p.append(out);
  async function update(){
    let v=await api("/simulation");
    out.replaceChildren();
    stats(out,{
      "State":v.state,
      "Received":v.received||0,
      "Committed":v.processed||0,
      "In flight":v.in_flight||0,
      "Failed":v.failed||0,
      "Violation calls":v.violations||0,
      "Reviews":v.reviews||0,
      "Calls/s":(v.rate||0).toFixed(1)
    })
  }
  s.append(btn("Start simulation",async()=>{
    await api("/simulation/start",Object.fromEntries(Object.entries(inputs).map(([k,i])=>[k,Number(i.value)])));
    await update()
  },"primary"),btn("Stop and drain",async()=>{
    await api("/simulation/stop",{});
    await update()
  }));
  s.append(elem("p","Completed synthetic transcripts enter the same verification and persistence path as uploaded calls.","hint"));
  await update();
  if(active==="monitor")timer=setInterval(()=>update().catch(e=>notice(e.message)),1000)
}
async function policies(p){
  let s=sec(p,"Demonstration policy catalog"),f=row(s),q=field(f,"Search"),kind=field(f,"Category",["",...new Set(policy.rules.map(r=>r.kind))]),severity=field(f,"Severity",["","critical","high","medium","low"]),out=elem("div");
  s.append(out);
  function draw(){
    out.replaceChildren();
    for(const r of policy.rules.filter(r=>(!kind.value||r.kind===kind.value)&&(!severity.value||r.severity===severity.value)&&(r.id+" "+r.name).toLowerCase().includes(q.value.toLowerCase()))){
      let el=elem("details"),h=elem("summary",r.id+" · "+r.name+" · "+r.severity);
      el.append(h,elem("p","Applicable speaker: "+r.role+" · Method: "+r.kind+" · "+(r.enabled?"Enabled":"Disabled")),elem("pre",JSON.stringify(r,null,2)));
      out.append(el)
    }
    if(!out.childElementCount)out.append(elem("p","No matching policy."))
  }
  q.oninput=kind.onchange=severity.onchange=draw;
  draw();
  s.append(elem("p","Read-only catalog · version "+policy.version+". Administrators edit src/policies.json, validate and restart the service.","hint"))
}
async function analytics(p){
  let m=await api("/summary"),g=elem("div",null,"grid");
  p.append(g);
  bars(g,"Violations by policy",m.policies);
  bars(g,"Violations by agent",m.agents);
  let cats={};
  for(const [id,n] of Object.entries(m.policies)){
    let k=policy.rules.find(r=>r.id===id)?.kind||"Historical";
    cats[k]=(cats[k]||0)+n
  }
  bars(g,"Policy categories",cats);
  bars(g,"Violations per day (UTC)",m.violation_days);
  let s=sec(p,"Audit volume and latency");
  table(s,["Date (UTC)","Calls audited","Mean pre-insert ms"],m.daily.map(x=>[x.day,x.calls,x.ms?.toFixed(2)]));
  p.append(elem("p","HTTP error responses since startup: "+m.http_errors+". Historical records without timestamps are excluded from time series."))
}
async function bench(p){
  let b=await api("/benchmarks"),r=b.runs.at(-1);
  stats(p,{
    "Measured calls":r.n.toLocaleString(),
    "Calls per second":r.calls_s.toFixed(0),
    "p99 latency":r.p99_ms.toFixed(2)+" ms",
    "Wall time":r.seconds.toFixed(2)+" s"
  });
  let s=sec(p,"Local SQLite benchmark");
  s.append(elem("p",b.scope+" · "+b.measured_utc+" · Python "+b.python+" · SQLite "+b.sqlite));
  table(s,["Calls","Workers","Seconds","Calls/s","Mean ms","p50 ms","p95 ms","p99 ms","Max ms","Peak RSS KiB","Errors","Duplicates"],b.runs.map(x=>[x.n,x.workers,...[x.seconds,x.calls_s,x.mean_ms,x.p50_ms,x.p95_ms,x.p99_ms,x.max_ms].map(i=>i.toFixed(2)),x.peak_process_rss_kib,x.failures,x.duplicates]));
  s.append(elem("p","Closed-loop synthetic benchmark. Per-call timers include verification and commit. Network, voice transcription and human review are outside this measurement."));
  let trials=b.runs.filter(x=>x.n===1000),rates={};
  for(const w of [1,4]){
    let v=trials.filter(x=>x.workers===w).map(x=>x.calls_s).sort((a,b)=>a-b);
    if(v.length)rates[w+" worker(s)"]=Math.round(v[Math.floor(v.length/2)])
  }
  bars(p,"Median throughput · 1,000-call trials (calls/s)",rates);
  let q=await api("/quality"),t=sec(p,"Detection quality · fresh synthetic evaluation");
  stats(t,{"Precision":q.precision.toFixed(2),"Recall":q.recall.toFixed(2),"F1":q.f1.toFixed(2),"Exact accuracy":q.accuracy.toFixed(2)});
  table(t,["Expected","Predicted","Cases"],q.matrix.map(x=>[x.expected,x.predicted,x.n]));
  raw(t,q)
}
async function invariants(p){
  let v=await api("/invariants"),s=sec(p,"Automated verification");
  s.append(elem("p","Saved test run · "+v.utc+" · "+v.tests+" tests executed"));
  table(s,["ID","Invariant","Verification","Regression test","Boundary"],v.rows.map(x=>[x.id,x.property,pill(x.status),x.test,x.limitation]))
}
function architecture(p){
  let s=sec(p,"Processing paths");
  table(s,["Boundary","Implementation","On failure"],[["Ingress","Loopback HTTP / bounded JSONL reader","Reject invalid input"],["Synthetic source","Bounded worker pool → same Store.submit","Count failures; stop drains accepted work"],["Verification","Role → clause → prior state → findings","Uncertain evidence routes to review"],["Commit","SQLite transaction → audit + review + events","Rollback and retry identical payload"],["Operator","Read reports → record decision → history","Conflicting transitions fail"]]);
  sec(p,"Deployment and scale").append(elem("p","One workstation runs Python and SQLite WAL. At 10× daily volume, evaluate burst traffic and reviewer backlog. A proposed deployment adds authenticated ingress, a durable queue, replicated workers and PostgreSQL."))
}
const handlers={
  overview,
  audit:auditPage,
  batch,
  monitor,
  history:p=>historyPage(p),
  reviews:p=>historyPage(p,true),
  policies,
  analytics,
  bench,
  invariants,
  architecture,
  report:p=>lastReport?report(p,lastReport):p.append(elem("p","Select an audit in History."))
};
async function route(){
  let id=++ticket;
  clearInterval(timer);
  active=location.hash.slice(1)||"overview";
  if(!handlers[active])active="overview";
  notice("");
  $("title").textContent=Object.entries(pages).find(x=>x[1]===active)?.[0]||"Audit report";
  for(const a of $("nav").children){
    if(a.hash==="#"+active)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current")
  }
  view.textContent="Loading…";
  let content=elem("div");
  try{
    await handlers[active](content);
    if(id===ticket)view.replaceChildren(content)
  }catch(e){
    if(id===ticket)view.textContent="Unable to load page. "+e.message
  }
}
for(const [title,slug] of Object.entries(pages)){
  let a=elem("a",title);
  a.href="#"+slug;
  $("nav").append(a)
}
$("theme").onclick=()=>{
  let on=document.documentElement.classList.toggle("dark");
  localStorage.setItem("vg-theme",on?"dark":"light")
};
document.documentElement.classList.toggle("dark",localStorage.getItem("vg-theme")==="dark");
(async()=>{
  try{
    await api("/health");
    policy=await api("/policies");
    scenarios=await api("/scenarios");
    decisions=await api("/decisions");
    $("health").textContent="● Ready · Policy "+policy.version;
    window.onhashchange=route;
    await route()
  }catch(e){
    $("health").textContent="Unavailable";
    notice(e.message)
  }
})();
