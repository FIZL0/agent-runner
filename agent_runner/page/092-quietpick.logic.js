/* B1011: the rows Shift+click and Ctrl/Cmd+click may pick in the Chats list, in list order: every chat and every task
   window (a kept response, '+response:<id>') of `g` ({top, quiet} as sideRows draws them); a chat still starting is not */
const pickRows=g=>((g&&g.top)||[]).concat((g&&g.quiet)||[]).filter(c=>c&&!c.stand&&c.name).map(c=>c.name);
/* B1011: picked rows split for the bulk delete: `chats` (c<n>) are deleted, `rids` the task windows closed (the task stays) */
const pickSplit=names=>({chats:(names||[]).filter(n=>/^c\d+$/.test(n)),
  rids:(names||[]).filter(n=>/^\+response:/.test(n)).map(n=>n.slice('+response:'.length))});
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{pickRows,pickSplit});
