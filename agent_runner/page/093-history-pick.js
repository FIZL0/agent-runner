/* --- B1057: a mouse selects words in one way, at the live end as scrolled back --------------------------------------
   Scrolled back, a drag selects in the history (#feedpast), the browser's own selection. At the live end the session's
   frame lies under it and the terminal drew its own selection, another highlight, which reached no further than the
   screen. Now the frame hands a plain left drag to the page (session_frame.py): the history is drawn over the session
   (to the pixel the same) and the browser selects in it, so the highlight, the drag and the copy are the same in both.
   Where the history cannot stand in (pastMay: a menu, a question), the terminal selects as before. */
/* the text spot at a point of the frame, in the history's rows */
function pastSpot(fx,fy){
  const f=FD.frame, el=$('feedpast');if(!f||!el)return null;
  const r=f.getBoundingClientRect(), x=r.left+fx, y=r.top+fy, was=el.style.pointerEvents;
  el.style.pointerEvents='auto';  // at the end it lets the mouse through to the session
  let s=null;
  try{if(document.caretPositionFromPoint){const p=document.caretPositionFromPoint(x,y);if(p)s={n:p.offsetNode,o:p.offset}}
    else if(document.caretRangeFromPoint){const g=document.caretRangeFromPoint(x,y);if(g)s={n:g.startContainer,o:g.startOffset}}}
  finally{el.style.pointerEvents=was}
  return s&&$('pastrows').contains(s.n)?s:null;
}
/* the history drawn for a pick; false where the terminal keeps it */
function pastPickArm(){return HX.n===FD.n&&pastMay()&&(HX.st?true:pastArm(false))}
/* a drag from (x0,y0) to (x,y), in the frame's pixels: the words between are selected in the history */
function feedPick(x0,y0,x,y){
  if(!pastPickArm())return false;
  const a=pastSpot(x0,y0), b=pastSpot(x,y)||a;if(!a){pastRestSoon();return false}
  getSelection().setBaseAndExtent(a.n,a.o,b.n,b.o);return true;
}
/* a double click selects a word, a triple one its line, as in the history */
function feedPickWord(x,y,n){
  if(n<2||!pastPickArm())return false;
  const a=pastSpot(x,y), g=getSelection();if(!a){pastRestSoon();return false}
  if(n>=3){const row=(a.n.nodeType===1?a.n:a.n.parentNode).closest('.hchunk>div');if(!row){pastRestSoon();return false}g.selectAllChildren(row);return true}
  g.collapse(a.n,a.o);g.modify('move','backward','word');g.modify('extend','forward','word');return true;
}
/* a press in the frame lets go of what was selected, as a press in the history does */
function feedPickDrop(){if(pastPicked())getSelection().removeAllRanges()}
/* may the frame hand its drags to the page? */
function feedPickMay(){return HX.n===FD.n&&pastMay()}
/* the words selected in the history, for Ctrl+C (Cmd+C) in the frame: it copies them, and it is no interrupt */
function feedPicked(){return pastPicked()?String(getSelection()):''}
