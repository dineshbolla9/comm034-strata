"use strict";
const $=q=>document.querySelector(q);
const el=(tag,text,cls)=>{
  const e=document.createElement(tag);
  if(text!=null)e.textContent=String(text);
  if(cls)e.className=cls;
  return e;
};
const message=text=>$("#notice").textContent=text;
async function fetchData(path,options){
  const reply=await fetch(path,options);
  if(!reply.headers.get("content-type")?.includes("application/json"))
    throw Error("The field station is unavailable. Please try again.");
  const result=await reply.json();
  if(!reply.ok)throw Error(result.error||"Unable to read notes.");
  return result;
}
function action(button,job){
  return async event=>{
    event?.preventDefault();
    if(button.disabled)return;
    button.disabled=true;
    message("Working…");
    try{message((await job())||"");}
    catch(err){message(err.message);}
    finally{button.disabled=false;}
  };
}
function table(title,cols,rows,heat=false){
  const card=el("article",null,"panel"), frame=el("div",null,"frame");
  const grid=el("table"),hdr=grid.createTHead().insertRow(),body=grid.createTBody();
  cols.forEach(c=>hdr.append(el("th",c)));
  for(const values of rows){
    const line=body.insertRow();
    values.forEach((value,i)=>{
      const cell=line.insertCell();
      cell.textContent=value;
      if(heat&&i)cell.dataset.level=Math.min(value,2);
    });
  }
  frame.append(grid);
  card.append(el("h2",title),rows.length?frame:el("p","No observations yet."));
  return card;
}
function showLengths(stats){
  const block=el("article",null,"panel"),bars=el("div",null,"trace");
  const limit=stats.sequence.slice(0,60),peak=Math.max(...limit);
  limit.forEach((v,i)=>{
    const slot=el("div",null,"bar");
    const bar=el("i");
    bar.style.setProperty("--size",Math.round(93*v/peak)+"px");
    slot.append(el("strong",v),bar,el("small",i+1));
    bars.append(slot);
  });
  const numbers=el("div",null,"meters");
  for(const [k,v] of [["Mean",stats.mean],["Median",stats.median],["Std. dev.",stats.sd]]){
    const n=el("div",k);
    n.append(el("b",Number(v.toFixed(2))));
    numbers.append(n);
  }
  block.append(el("h2","Sentence lengths"),numbers,bars,el("small","Words in reading order"+(stats.sequence.length>60?" · first 60 shown":"")));
  return block;
}
function display(data){
  $("#setup").hidden=true;
  $("#results").hidden=false;
  $("#facts").textContent=data.items.length+" files   /   "+data.unique+" distinct   /   "+data.ms+" ms on server";
  $("#matrix").replaceChildren();
  if(data.matrix&&data.items.length>1){
    const cols=["Word",...data.items.map((r,i)=>(i+1)+" · "+r.name.slice(0,-4))];
    $("#matrix").append(table("Shared vocabulary",cols,data.matrix.map(([key,ns])=>[key,...ns]),true));
  }
  const tabs=$("#tabs");
  tabs.replaceChildren();
  data.items.forEach((item,i)=>{
    const btn=el("button",item.name);
    btn.append(el("em",item.status||"Skipped"));
    tabs.append(btn);
    btn.onclick=()=>{
      for(const b of tabs.children)b.setAttribute("aria-pressed",b===btn);
      const panel=$("#detail");
      panel.replaceChildren();
      if(item.error){panel.append(el("p",item.error));return;}
      const caption=el("p",item.words+" words   ·   "+item.sentences+" sentences   ·   SHA-256  "+item.digest.slice(0,16)+"…","metrics");
      caption.title=item.digest;
      panel.append(caption);
      const r=item.result;
      if(r.terms)panel.append(table("Vocabulary",["Word","Count"],r.terms));
      if(r.starts)panel.append(table("Openings",["First word","Count"],r.starts));
      if(r.lengths)panel.append(showLengths(r.lengths));
    };
  });
  const valid=data.items.findIndex(x=>!x.error);
  tabs.children[Math.max(valid,0)].click();
  window.scrollTo(0,0);
}
async function survey(){
  const d=await fetchData("/report");
  const total=$("#totals");
  total.replaceChildren();
  for(const [key,title] of [["notes","Unique notes"],["words","Words"],["sentences","Sentences"],["mean","Words per sentence"]]){
    const box=el("article");
    box.append(el("b",d.totals[key]??"—"),el("span",title));
    total.append(box);
  }
  const history=table("Refresh history",["UTC","Trigger","Added","Total"],
    d.history.map(h=>[h.finished.slice(0,19).replace("T"," "),h.mode,h.imported,h.total]));
  history.id="history";
  const list=(title,rows)=>table(title,["Word","Mentions","Notes"],rows.map(r=>[r.term,r.uses,r.sites]));
  $("#boards").replaceChildren(history,list("Across notes",d.breadth),list("Frequent words",d.terms),
    list("Sentence openings",d.starts),table("Length distribution",["Words","Sentences"],d.lengths.map(r=>[r.length,r.uses])));
}
if($("#form")){
  let files=[];
  function choose(list){
    files=list;
    $("#names").textContent=list.map(n=>n.name).join("   /   ")||"Select at least one note.";
    message("");
  }
  $("#notes").onchange=e=>choose(Array.from(e.target.files));
  $("#sample").onclick=action($("#sample"),async()=>{
    const s=await fetchData("/examples");
    $("#notes").value="";
    choose(s.map(x=>new File([x.contents],x.name,{type:"text/plain"})));
  });
  $("#form").onsubmit=action($("#read"),async()=>{
    const form=new FormData($("#form"));
    if(!files.length||files.length>5)throw Error("Choose one to five notes.");
    if(!form.has("view"))throw Error("Select at least one reading.");
    for(const file of files)form.append("note",file);
    display(await fetchData("/read",{method:"POST",body:form}));
  });
  $("#back").onclick=()=>{
    $("#setup").hidden=false;$("#results").hidden=true;$("#sample").focus();window.scrollTo(0,0);
  };
}else{
  $("#publish").onclick=action($("#publish"),async()=>{
    const r=await fetchData("/refresh",{method:"POST",headers:{"Content-Type":"application/json"},body:'{"refresh":true}'});
    await survey();
    return "Survey refreshed. New notes added: "+r.imported;
  });
  $("#reload").onclick=action($("#reload"),survey);
  $("#reload").click();
}
