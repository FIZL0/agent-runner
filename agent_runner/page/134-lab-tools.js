/* The lab's tools (064-lab-tools.logic.js), kept in this browser; nothing real is read or changed */
const LABTOOL_KEY='ar-lab-tools', LABTERMS={};
const labToolsNow=()=>labTools(labToolsParse(store.get(LABTOOL_KEY)),Math.floor(Date.now()/1000),Object.keys(LABTERMS).length);
/* the answer to one POST /tools, the terminal's too */
function labToolRan(body){
  if(String(body.op).startsWith('term_'))return labTerm(LABTERMS,body);
  const r=labToolDone(labToolsParse(store.get(LABTOOL_KEY)),body,Math.floor(Date.now()/1000));
  if(r.answer.ok)store.set(LABTOOL_KEY,JSON.stringify(r.kept));
  return r.answer;
}
const labToolsNote=()=>`<div class="small">For this lab only: these tools are examples, and no press reaches a real machine.</div>${store.get(LABTOOL_KEY)?'<div class="btns"><button class="btn" data-tool="labreset">Put the examples back</button></div>':''}`;
function labToolsReset(){store.set(LABTOOL_KEY,'');S.toolSaid={};S.press={};S.sure=null;return loadTools()}
