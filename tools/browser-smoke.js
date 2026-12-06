(async function(){
if(window.top!==window.self)return;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn){for(let i=0;i<150;i++){if(fn())return;await sleep(50)}throw Error("timeout "+location.hash+" "+document.body.innerText.slice(-400))}
const button=t=>Array.from(document.querySelectorAll('button')).find(b=>b.textContent===t);
const outcomes=[];
try{
await until(()=>document.body.innerText.includes("Recent audits"));outcomes.push("overview empty state");
location.hash="audit";await until(()=>button("Load example"));const sel=Array.from(document.querySelectorAll("select")).find(n=>Array.from(n.options).some(o=>o.value==="OTP request"));sel.value="OTP request";button("Load example").click();button("Audit call").click();await until(()=>document.body.innerText.includes("Turn 1 · agent · P01"));outcomes.push("builder -> structured critical evidence");
button("Audit call").click();await until(()=>document.body.innerText.includes("existing audit result is displayed"));outcomes.push("duplicate feedback");
button("Open review").click();await until(()=>button("Record decision"));outcomes.push("report opens associated review");
await until(()=>button("Record decision"));let reason=Array.from(document.querySelectorAll("select")).find(n=>Array.from(n.options).some(o=>o.value==="Evidence supports finding"));reason.value="Evidence supports finding";window.confirm=()=>true;button("Record decision").click();await until(()=>document.body.innerText.includes("Decision recorded"));outcomes.push("review decision");
location.hash="batch";await until(()=>button("Process batch"));let transfer=new DataTransfer();transfer.items.add(new File(['{"call_id":"smoke","turns":[{"role":"agent","text":"Hello."}]}\n{bad}\n'],"calls.jsonl"));document.querySelector("input[type=file]").files=transfer.files;button("Process batch").click();await until(()=>button("Download batch report"));if(currentBatch.ok!==1||currentBatch.invalid!==1)throw Error("batch accounting");outcomes.push("batch valid and invalid rows");
for(const [page,needle] of [["monitor","Start simulation"],["history","Apply filters"],["analytics","Policy categories"],["policies","Read-only catalog"],["bench","Detection quality"],["invariants","Saved test run"],["architecture","Deployment and scale"]]){location.hash=page;await until(()=>document.getElementById("view").innerText.includes(needle));outcomes.push(page)}
location.hash="monitor";await until(()=>button("Start simulation"));for(const l of document.querySelectorAll("label"))if(l.firstChild.textContent==="count")l.querySelector("input").value=4;button("Start simulation").click();await until(()=>document.getElementById("view").innerText.includes("completed"));outcomes.push("seeded run completes through UI");
location.hash="audit";await until(()=>button("Load example"));let mode=document.querySelector("#view select");mode.value="Raw JSON";mode.onchange();let raw=document.querySelector("#view textarea");raw.value="{";button("Audit call").click();await until(()=>document.getElementById("notice").textContent.length>0);outcomes.push("invalid JSON feedback");
let frame=document.createElement("iframe");frame.style.width="390px";frame.style.height="800px";frame.src="/?narrow=1#overview";document.body.append(frame);await until(()=>frame.contentDocument?.body?.innerText.includes("Recent audits"));let root=frame.contentDocument.documentElement;if(root.scrollWidth>root.clientWidth+1)throw Error("mobile overflow "+root.scrollWidth+"/"+root.clientWidth);outcomes.push("390px overview fits viewport");
await fetch("/smoke-result",{method:"POST",body:JSON.stringify({ok:true,outcomes})})
}catch(e){await fetch("/smoke-result",{method:"POST",body:JSON.stringify({ok:false,outcomes,error:String(e)})})}
})();
