/* B1299b: the page never draws an older state of the run. Snapshots carry a number (seq) that rises within one boot;
   one lower than the last taken, or than the floor a run control's answer set (after_seq: built before the press),
   is dropped. last: {boot, seq, min} */
function snapStale(last,s){
  if(!s||typeof s.seq!=='number'||!last)return false;
  if(s.boot&&last.boot&&s.boot!==last.boot)return false;  // a new boot starts its numbers again
  return s.seq<(last.seq||0)||s.seq<(last.min||0);
}
/* the last snapshot's place after s was taken (a new boot forgets the floor) */
function snapMark(last,s){
  if(!s||typeof s.seq!=='number')return last||{};
  const same=!s.boot||!last||!last.boot||s.boot===last.boot;
  return{boot:s.boot||(last&&last.boot)||'',seq:s.seq,min:same?(last&&last.min)||0:0};
}
/* a run control's answer j sets the run's state at once (j.after, what the run says now); snap is changed */
function ctlAfter(snap,j){
  const a=j&&j.ok&&j.after;if(!snap||!a||!a.run||a.up===false||!a.run.state)return snap;
  const set=r=>{const st=a.run.state, out={...(r||{}),state:st,say:a.run.say||st,tone:a.run.tone||''};
    if(st==='Running')Object.assign(out,{stopping:false,paused:false,forced:false});
    else if(st==='Stopping')out.stopping=true;
    else if(st==='Paused')Object.assign(out,{paused:true,stopping:false});
    else if(st==='Caps forced')Object.assign(out,{forced:true,paused:false,stopping:false});
    return out};
  if(snap._raw)snap._raw.run=set(snap._raw.run);else snap.run=set(snap.run);
  return snap;
}
/* the steps takeSnap goes through for each of snaps in turn, with presses held: what the Run card and the header's pill
   say after each (for the tests: by stream and by poll the page takes snapshots the same way) */
function snapFeed(snaps,presses,now){
  let last={}, cur={}, held=(presses||[]).map(p=>({...p}));const out=[];
  for(const s of snaps){let ask=false;
    if(!snapStale(last,s)){last=snapMark(last,s);cur={...cur,...s};const h=ctlSettle(cur,held,[],now);held=h.held;ask=h.ask;ctlHold(cur,held)}
    const r=cur.run||{};out.push({state:PLAIN_SAY[r.state]||r.state,pill:runPill(cur).text,slots:cur.slots,ask});
  }
  return out;
}
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{snapStale,snapMark,ctlAfter,snapFeed,ctlHold,ctlSettle});
