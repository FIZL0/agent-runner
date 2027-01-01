/* B1296a: the project's runner.toml has its own Lab ([run.tools.lab] with a page): the Tools page shows that one only */
const labOwnTool=tools=>(tools||[]).some(t=>t&&t.name==='lab'&&t.source!=='device'&&!!t.page);
if(typeof module!=='undefined')module.exports=Object.assign(module.exports||{},{labOwnTool});
