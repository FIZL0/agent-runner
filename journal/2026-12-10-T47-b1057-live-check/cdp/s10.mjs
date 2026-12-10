import s3 from './s3.mjs';
export default async (t) => {
  await t.ev(`(()=>{const e=[...document.querySelectorAll('.tt')].find(e=>e.textContent.trim().startsWith('how come this run is'));e.click();return 1})()`);
  await t.sleep(7000);
  const u=new URL(await t.ev('location.href'));
  console.log(await t.send('Browser.grantPermissions',{origin:u.origin,permissions:['clipboardReadWrite','clipboardSanitizedWrite']}));
  await t.ev(`navigator.clipboard.writeText('BEFORE').then(()=>1,e=>String(e))`);
  await s3(t);
  console.log('clipboard:', await t.ev(`navigator.clipboard.readText().then(x=>x,e=>'ERR '+e)`));
};
