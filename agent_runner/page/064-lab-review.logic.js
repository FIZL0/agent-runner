/* The lab's own changes to review: the example snapshot has none, so the page gives the Review view made-up ones and
   answers its presses (Approve, Not this…, Ask…) as a run would. Nothing real is pushed or undone */
const LAB_REVIEW=[
 {id:'pitch1',age:'2h',changes:[
  {id:'F91',key:'F91@1ab0000',title:'Greet people in Welsh',why:'It adds Welsh to the list of languages. The other greetings stay as they were.'},
  {id:'B92',key:'B92@1ab0001',title:'An empty name no longer breaks the greeting',why:'An empty name is now greeted as "friend". Before, the page showed an error.'},
  {id:'F93',key:'F93@1ab0002',title:'The greeting card has a dark theme',why:'The card follows the theme of the device. Its light colours did not change.'}]},
 {id:'pitch2',age:'20m',changes:[
  {id:'B94',key:'B94@1ab0003',title:'The start page loads without a flash',why:'The theme is now set before the page is first drawn, so it never shows the wrong one.'}]}];
/* each one's diff, as git writes it; a tag's first sign is \x3c, as this stands in the page's own script */
const LAB_DIFFS={
F91:`diff --git a/greet/languages.py b/greet/languages.py
--- a/greet/languages.py
+++ b/greet/languages.py
@@ -3,6 +3,7 @@ GREETINGS = {
     'en': 'Hello, {name}!',
     'fr': 'Bonjour, {name} !',
     'de': 'Hallo, {name}!',
+    'cy': 'Helo, {name}!',
 }

 DEFAULT = 'en'
@@ -18,3 +19,4 @@ def pick(code):
 def pick(code):
     """The greeting for a language code; English when it is not known."""
-    return GREETINGS.get(code, GREETINGS[DEFAULT])
+    short = (code or DEFAULT).lower().split('-')[0]  # cy-GB is cy
+    return GREETINGS.get(short, GREETINGS[DEFAULT])
diff --git a/tests/test_languages.py b/tests/test_languages.py
--- a/tests/test_languages.py
+++ b/tests/test_languages.py
@@ -12,3 +12,8 @@ def test_german():
 def test_german():
     assert greet('Ada', 'de') == 'Hallo, Ada!'

+
+def test_welsh():
+    assert greet('Ada', 'cy') == 'Helo, Ada!'
+    assert greet('Ada', 'cy-GB') == 'Helo, Ada!'
+    assert greet('Ada', 'CY') == 'Helo, Ada!'
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -21,3 +21,3 @@
 ## Languages

-English, French and German.
+English, French, German and Welsh.`,
B92:`diff --git a/greet/hello.py b/greet/hello.py
--- a/greet/hello.py
+++ b/greet/hello.py
@@ -8,5 +8,4 @@ def greet(name, code=None):
 def greet(name, code=None):
     """One line that greets a person."""
-    if not name:
-        raise ValueError('no name')
+    name = (name or '').strip() or 'friend'
     return pick(code).format(name=name)
diff --git a/tests/test_hello.py b/tests/test_hello.py
--- a/tests/test_hello.py
+++ b/tests/test_hello.py
@@ -1,8 +1,7 @@
-import pytest
-
 from greet.hello import greet


 def test_no_name():
-    with pytest.raises(ValueError):
-        greet('')
+    assert greet('') == 'Hello, friend!'
+    assert greet('   ') == 'Hello, friend!'
+    assert greet(None) == 'Hello, friend!'`,
F93:`diff --git a/web/theme.css b/web/theme.css
new file mode 100644
--- /dev/null
+++ b/web/theme.css
@@ -0,0 +1,11 @@
+:root {
+  --card: white;
+  --ink: black;
+}
+
+@media (prefers-color-scheme: dark) {
+  :root {
+    --card: black;
+    --ink: white;
+  }
+}
diff --git a/web/card.css b/web/card.css
--- a/web/card.css
+++ b/web/card.css
@@ -4,6 +4,6 @@
 .card {
   padding: 16px;
-  background: white;
-  color: black;
+  background: var(--card);
+  color: var(--ink);
   border-radius: 12px;
 }
diff --git a/web/index.html b/web/index.html
--- a/web/index.html
+++ b/web/index.html
@@ -5,3 +5,4 @@
   \x3ctitle>Greeter\x3c/title>
+  \x3clink rel="stylesheet" href="theme.css">
   \x3clink rel="stylesheet" href="card.css">
 \x3c/head>`,
B94:`diff --git a/web/theme.js b/web/theme.js
--- a/web/theme.js
+++ b/web/theme.js
@@ -1,4 +1,3 @@
-window.addEventListener('load', () => {
-  const kept = localStorage.getItem('theme');
-  if (kept) document.documentElement.dataset.theme = kept;
-});
+// Runs in the head, before the first paint: the page never shows the wrong theme.
+const kept = localStorage.getItem('theme');
+if (kept) document.documentElement.dataset.theme = kept;
diff --git a/web/start.html b/web/start.html
--- a/web/start.html
+++ b/web/start.html
@@ -3,8 +3,8 @@
 \x3chead>
   \x3ctitle>Start\x3c/title>
+  \x3cscript src="theme.js">\x3c/script>
   \x3clink rel="stylesheet" href="start.css">
 \x3c/head>
 \x3cbody>
   \x3cmain id="start">\x3c/main>
-  \x3cscript src="theme.js">\x3c/script>
 \x3c/body>`};
/* the kept answers:{change id: 'approve' | 'reopen' | 'drop'}; a change with one waits no more */
function labReviewParse(text){
  let j=null;try{j=JSON.parse(text||'null')}catch(e){}
  return Object.fromEntries(LAB_REVIEW.flatMap(p=>p.changes).filter(x=>j&&typeof j==='object'&&j[x.id]).map(x=>[x.id,j[x.id]]));
}
/* the example snapshot with the changes that still wait, as ui_model_need.review_split gives them; any other snapshot stays as it is */
function labReviewShown(s,kept){
  if(!labSnap(s)||(s.review||[]).length)return s;
  const review=LAB_REVIEW.map(p=>{const xs=p.changes.filter(x=>!kept[x.id]), n=xs.length;
    return{label:'PITCH',id:p.id,concept:'',title:'',what:`Approve ${n} change${n===1?'':'s'} to push`,ask:'',url:'',copy:'',age:p.age,options:[],answers:[],acts:['need_chat'],labels:{},keys:xs.map(x=>x.key),changes:xs.map(x=>({id:x.id,key:x.key,title:x.title,held:'',why:x.why,diff:LAB_DIFFS[x.id]}))}}).filter(r=>r.keys.length);
  const count=review.reduce((n,r)=>n+r.keys.length,0), line=`${count} change${count===1?'':'s'} to review`;
  const d=s.needs_digest;
  return{...s,review,needs_review:count?{count,line}:null,...(d&&count?{needs_digest:{...d,review:count,line:`${d.line} ${line}.`}}:{})};
}
/* one press on a review: {kept, answer}; null for an action that is not a review's */
function labReviewDone(was,name,a){
  if(!['review_approve','pitch_no','pitch_better','pitch_ask'].includes(name))return null;
  const p=LAB_REVIEW.find(x=>x.id===a.pid), wait=p?p.changes.filter(x=>!was[x.id]):[], no=out=>({kept:was,answer:{ok:false,out}});
  const xs=name==='review_approve'?wait.filter(x=>(a.keys||[]).includes(x.key)):a.tid?wait.filter(x=>x.id===a.tid):wait;
  if(!xs.length)return no('That change does not wait any more.');
  if(name==='pitch_ask')return{kept:was,answer:{ok:true,out:'',answer:`${xs[0].why}\n(An example answer: the lab asks no agent.)`}};
  const how=name==='review_approve'?'approve':name==='pitch_better'?'reopen':a.how==='drop'?'drop':'reopen';
  const kept={...was,...Object.fromEntries(xs.map(x=>[x.id,how]))}, what=a.tid||a.pid;
  const said=name==='pitch_better'?`${what}: the run undoes it and reopens it for a better way`:name==='pitch_no'?`${what}: the run undoes it`:'';
  return{kept,answer:{ok:true,out:'',...(said?{said}:{})}};
}
