
const NOVA_ICONS={
 nova:'<svg width="13" height="13" viewBox="0 0 16 16"><path d="M3 1.5h6L13 5v9.5H3z" fill="#2b2d30" stroke="#6f737a" stroke-width="1"/><path d="M9 1.5V5h4" fill="none" stroke="#6f737a" stroke-width="1"/><path d="M11.2 4.6 9.4 8.2l-1.8-3.6v6.8l1.8-3.6 1.8 3.6z" fill="#3574f0"/></svg>',
 file:'<svg width="13" height="13" viewBox="0 0 16 16"><path d="M3 1.5h6L13 5v9.5H3z" fill="#2b2d30" stroke="#6f737a" stroke-width="1"/><path d="M9 1.5V5h4" fill="none" stroke="#6f737a" stroke-width="1"/></svg>',
 folder:'<svg width="14" height="14" viewBox="0 0 16 16"><path d="M1.5 3.5a1 1 0 0 1 1-1h3l1.2 1.5h6.8a1 1 0 0 1 1 1v7a1 1 0 0 1-1 1h-11a1 1 0 0 1-1-1z" fill="#8a8f98"/></svg>',
 chev:'<svg width="9" height="9" viewBox="0 0 10 10"><path d="M3.5 1.5 7 5 3.5 8.5" fill="none" stroke="currentColor" stroke-width="1.4"/></svg>',
 py:'<svg width="13" height="13" viewBox="0 0 16 16"><rect x="3" y="1.5" width="10" height="13" rx="2" fill="#3574f0"/><path d="M5.5 5h5M5.5 8h5M5.5 11h3.2" stroke="#fff" stroke-width="1.3"/></svg>',
 js:'<svg width="13" height="13" viewBox="0 0 16 16"><rect x="2" y="2" width="12" height="12" rx="2" fill="#e8c832"/><path d="M5 11.2c.3.7 1 1.2 1.9 1.2 1 0 1.8-.6 1.8-1.7V7.5H7.2v1.1h.4v2c0 .5-.3.8-.7.8-.4 0-.6-.2-.8-.6zM11.6 8.3c-.2-.6-.9-1-1.7-1-1 0-1.7.6-1.7 1.4 0 1.9 3.5 1 3.5 2.2 0 .5-.5.8-1.1.8-.7 0-1.1-.4-1.3-.9l-1.1.5c.3 1.1 1.2 1.7 2.4 1.7 1.3 0 2.3-.8 2.3-2 0-2-3.5-1.2-3.5-2.3 0-.4.4-.7.9-.7.5 0 .8.3 1 .7z" fill="#222"/></svg>',
 css:'<svg width="13" height="13" viewBox="0 0 16 16"><rect x="2" y="2" width="12" height="12" rx="2" fill="#2b6cb0"/><path d="M5 5.2l.9 2L5 9.2l-.9-2zM11 5.2l.9 2-.9 2-.9-2z" fill="#fff"/></svg>',
 html:'<svg width="13" height="13" viewBox="0 0 16 16"><path d="M3 1.5h10v9l-5 4-5-4z" fill="#d1652a"/><path d="M5.5 5 7 8l-1.5 3M10.5 5 9 8l1.5 3" stroke="#fff" stroke-width="1.3" fill="none"/></svg>',
 md:'<svg width="13" height="13" viewBox="0 0 16 16"><rect x="1.5" y="3" width="13" height="10" rx="2" fill="#2b2d30" stroke="#6f737a"/><path d="M4 10.5V6l2 2.4L8 6v4.5" stroke="#bcbec4" stroke-width="1.2" fill="none"/></svg>',
 json:'<svg width="13" height="13" viewBox="0 0 16 16"><path d="M5 1.5H3.2C2.5 1.5 2 2 2 2.7V5c0 .7-.5 1.2-1.2 1.2H.5v3.6h.3C1.5 9.8 2 10.3 2 11v2.3c0 .7.5 1.2 1.2 1.2H5v-3h2v3h3.8c.7 0 1.2-.5 1.2-1.2V11c0-.7.5-1.2 1.2-1.2h.3V6.2h-.3C12.5 6.2 12 5.7 12 5V2.7c0-.7-.5-1.2-1.2-1.2H7v3H5z" fill="#c9a44a" transform="scale(0.85) translate(1.2 1.2)"/></svg>',
 img:'<svg width="13" height="13" viewBox="0 0 16 16"><rect x="1.5" y="2.5" width="13" height="11" rx="1.5" fill="#2b2d30" stroke="#6f737a"/><circle cx="5" cy="6" r="1.4" fill="#e8c832"/><path d="M2 12.5 5.5 9l2 2L11 7.5l3.5 5z" fill="#3574f0"/></svg>'
};
function iconForFile(p){
 const e=(p.split('.').pop()||'').toLowerCase();
 if(p.endsWith('.nova'))return 'nova';
 if(e==='py')return 'py'; if(e==='js')return 'js'; if(e==='css')return 'css';
 if(e==='html'||e==='htm')return 'html'; if(e==='md')return 'md';
 if(e==='json')return 'json'; if(['png','jpg','jpeg','gif','svg','webp','ico'].includes(e))return 'img';
 return 'file';
}
function novaIcon(kind){return '<span class="ic">'+(NOVA_ICONS[kind]||NOVA_ICONS.file)+'</span>';}

'use strict';
// ===== Nova IDE (IntelliJ/PyCharm-style layout) =====
const $=(s)=>document.querySelector(s);
const $$=(s)=>[...document.querySelectorAll(s)];
const editor=$('#editor'), hl=$('#highlightCode'), hlPre=$('#highlight'), linesEl=$('#lineNumbers');
const state={files:[],tabs:[],active:null,contents:{},bps:{},debug:{on:false},vm:{options:'-Xmx512m -Xms64m',heap_mb:512,stack:256,trace:false,strict:true,suspend:false,port:'5005',debugger:'nova'},theme:'darcula',customThemes:{}};

// ---- themes ----
const THEMES={
 darcula:{bg:'#1e1f22',panel:'#26282c',fg:'#bcbec4',kw:'#cf8e6d',str:'#6aab73',num:'#2aacb8',com:'#7a7e85',cls:'#bcbec4',fn:'#56a8f5',accent:'#3574f0'},
 dracula:{bg:'#1e1f22',panel:'#26282c',fg:'#bcbec4',kw:'#cf8e6d',str:'#6aab73',num:'#2aacb8',com:'#7a7e85',cls:'#bcbec4',fn:'#56a8f5',accent:'#3574f0'},
 'one-dark':{bg:'#282c34',panel:'#21252b',fg:'#abb2bf',kw:'#c678dd',str:'#98c379',num:'#d19a66',com:'#5c6370',cls:'#e5c07b',fn:'#61afef',accent:'#61afef'},
 light:{bg:'#ffffff',panel:'#f0f0f0',fg:'#222222',kw:'#0000ff',str:'#067d17',num:'#1750eb',com:'#808080',cls:'#2c5f2d',fn:'#5a3fa0',accent:'#2470c5'},
 solarized:{bg:'#002b36',panel:'#073642',fg:'#93a1a1',kw:'#859900',str:'#2aa198',num:'#b58900',com:'#586e75',cls:'#268bd2',fn:'#268bd2',accent:'#268bd2'},
 'high-contrast':{bg:'#000000',panel:'#000000',fg:'#ffffff',kw:'#ffff00',str:'#00ff00',num:'#00ffff',com:'#bbbbbb',cls:'#00ffff',fn:'#ffff00',accent:'#00ff00'},
 monokai:{bg:'#272822',panel:'#3e3d32',fg:'#f8f8f2',kw:'#f92672',str:'#e6db74',num:'#ae81ff',com:'#75715e',cls:'#a6e22e',fn:'#a6e22e',accent:'#f92672'}
};
function applyTheme(name,custom){
 const t=custom||state.customThemes[name]||THEMES[name]||THEMES.darcula;
 state.theme=name;
 const r=document.documentElement.style;
 r.setProperty('--bg',t.bg);r.setProperty('--editor-bg',t.bg);r.setProperty('--panel',t.panel);
 r.setProperty('--fg',t.fg);r.setProperty('--kw',t.kw);r.setProperty('--str',t.str);r.setProperty('--num',t.num);r.setProperty('--com',t.com);r.setProperty('--cls',t.cls);r.setProperty('--fn',t.fn);r.setProperty('--accent',t.accent);
 r.setProperty('--tab-active',t.bg);
 $('#sbTheme').textContent=name;
 highlight();
}

// ---- syntax highlighting (Nova) ----
const KEYWORDS=new Set('public private protected static void int float double long bool string char class interface extends implements fn kernel if else while for foreach return break continue switch case default try catch finally throw import unsafe async await new this super true false null var let const ref out in of void byte'.split(' '));
function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function highlight(){
 const src=editor.value;
 let out='',i=0,n=src.length;
 const isId=(c)=>/[A-Za-z_]/.test(c), isDig=(c)=>/[0-9]/.test(c);
 while(i<n){
  const c=src[i];
  if(src.startsWith('//',i)){let j=src.indexOf('\n',i); if(j<0)j=n; out+='<span class="tok-com">'+esc(src.slice(i,j))+'</span>'; i=j; continue;}
  if(c=='"'||c=="'"){let j=i+1; while(j<n&&src[j]!=c){if(src[j]=='\\')j++; j++;} j=Math.min(n,j+1); out+='<span class="tok-str">'+esc(src.slice(i,j))+'</span>'; i=j; continue;}
  if(isDig(c)||(c=='0'&&(src[i+1]=='x'||src[i+1]=='b'))){let j=i; while(j<n&&/[0-9A-Za-z_]/.test(src[j]))j++; out+='<span class="tok-num">'+esc(src.slice(i,j))+'</span>'; i=j; continue;}
  if(isId(c)){let j=i; while(j<n&&/[A-Za-z0-9_]/.test(src[j]))j++; const w=src.slice(i,j);
   const next=src.slice(j).match(/^\s*\(/); const after=src[j];
   if(KEYWORDS.has(w)) out+='<span class="tok-kw">'+esc(w)+'</span>';
   else if(/^[A-Z]/.test(w)) out+='<span class="tok-cls">'+esc(w)+'</span>';
   else if(next) out+='<span class="tok-fn">'+esc(w)+'</span>';
   else out+=esc(w);
   i=j; continue;}
  out+=esc(c); i++;
 }
 hl.innerHTML=out+'\n';
 syncScroll(); renderLineNumbers(); updateStatus();
}
function syncScroll(){hlPre.scrollTop=editor.scrollTop;hlPre.scrollLeft=editor.scrollLeft;linesEl.scrollTop=editor.scrollTop;}
function renderLineNumbers(){
 const count=editor.value.split('\n').length;
 const name=curName(); const bps=(name&&state.bps[name])||[];
 let cur=-1;
 if(state.debug.on&&state.debug.line) cur=state.debug.line;
 let h=''; for(let k=1;k<=count;k++){const cls=['ln',bps.includes(k)?'bp':'',k===cur?'cur':''].join(' '); h+='<div class="'+cls+'" data-line="'+k+'">'+k+'</div>';}
 linesEl.innerHTML=h;
 linesEl.querySelectorAll('.ln').forEach(el=>{el.onclick=()=>toggleBp(+el.dataset.line);});
}
function updateStatus(){
 const pos=editor.selectionStart||0; const before=editor.value.slice(0,pos); const ls=before.split('\n'); const ln=ls.length, col=ls[ls.length-1].length+1;
 $('#sbLnCol').textContent='Ln '+ln+', Col '+col;
 $('#fileInfo').textContent=(curName()||'')+'  Ln '+ln+':'+col;
}
function curName(){return state.active;}

// ---- project tree ----
function buildTree(files){
 const root={name:'nova-project',dirs:{},files:[]};
 files.forEach(f=>{const parts=f.split('/'); let node=root;
  for(let i=0;i<parts.length-1;i++){const d=parts[i]; if(!node.dirs[d])node.dirs[d]={name:d,dirs:{},files:[]}; node=node.dirs[d];}
  node.files.push({name:parts[parts.length-1],path:f});});
 return root;
}
function renderNode(node,parentPath){
 const wrap=document.createElement('div');
 Object.keys(node.dirs).sort().forEach(d=>{
  const li=document.createElement('div'); li.className='dir row'; li.innerHTML='<span class=\"chev-ic\">'+NOVA_ICONS.chev+'</span>'+novaIcon('folder')+'<span>'+d+'</span>'; li.dataset.dir=d;
  const sub=document.createElement('ol'); sub.style.display='none';
  li.onclick=(e)=>{e.stopPropagation(); const open=sub.style.display!=='none'; sub.style.display=open?'none':'block'; li.classList.toggle('open',!open);};
  wrap.appendChild(li); wrap.appendChild(sub); renderNode(node.dirs[d],parentPath+'/'+d).querySelectorAll(':scope > *').forEach(c=>sub.appendChild(c));
 });
 node.files.slice().sort((a,b)=>a.name.localeCompare(b.name)).forEach(f=>{
  const li=document.createElement('div'); li.className='row '+(f.path.endsWith('.nova')?'file-nova':'file-other'); li.innerHTML=novaIcon(iconForFile(f.path))+'<span>'+f.name+'</span>'; li.dataset.path=f.path;
  if(f.path===state.active)li.classList.add('selected');
  li.title=f.path;
  li.onclick=()=>openFile(f.path);
  wrap.appendChild(li);
 });
 return wrap;
}
function renderProject(){
 const tree=$('#projectTree'); tree.innerHTML='';
 const root=buildTree(state.files);
 const frag=renderNode(root,'');
 [...frag.children].forEach(c=>tree.appendChild(c));
 const structs=[...tree.querySelectorAll('.dir')]; structs.forEach(d=>{ /* start collapsed except top-level examples handled by click */ });
 renderStructure();
}
async function loadFiles(){
 try{const r=await fetch('/api/files'); const j=await r.json(); state.files=j.files||[]; renderProject();
  const first=state.files.find(f=>f.endsWith('hello.nova'))||state.files.find(f=>f.endsWith('.nova'))||state.files[0];
  if(first) openFile(first);
 }catch(e){logOut('Backend not reachable. Start: python backend/server.py 8791  then open http://127.0.0.1:8791/');}
}

// ---- tabs / editor ----
function openFile(path){
 if(state.active&&state.contents[state.active]!==undefined) state.contents[state.active]=editor.value;
 state.active=path; renderTabs(); renderProjectSelection();
 if(path in state.contents){editor.value=state.contents[path]; highlight(); return renderStructure();}
 fetch('/api/file?path='+encodeURIComponent(path)).then(r=>r.json()).then(j=>{
  state.contents[path]=j.content||''; editor.value=state.contents[path]; highlight(); renderStructure(); renderCrumbs();
 }).catch(e=>{editor.value='// could not load '+path; highlight();});
}
function renderProjectSelection(){ $$('#projectTree div').forEach(d=>d.classList.toggle('selected',d.dataset.path===state.active)); }
function renderTabs(){
 const bar=$('#editorTabs'); bar.innerHTML='';
 const names=[...new Set([...(state.active?[state.active]:[]),...state.tabs])];
 names.forEach(p=>{
  const t=document.createElement('div'); t.className='tab'+(p===state.active?' active':'');
  const dirty=state.contents[p]!==undefined&&state.contents[p]!==editor.value&&p===state.active;
  t.innerHTML=novaIcon(iconForFile(p))+'<span>'+(p.split('/').pop())+'</span>'+(dirty?'<span class="dirty-dot">●</span>':'');
  const x=document.createElement('span'); x.className='close'; x.textContent='×'; x.title='Close';
  x.onclick=(e)=>{e.stopPropagation(); closeTab(p);};
  t.appendChild(x); t.onclick=()=>{if(state.active!==p)openFile(p);};
  bar.appendChild(t);
 });
 if(!state.active){bar.innerHTML='<div class="tab">(no file open)</div>';}
}
function closeTab(p){ state.tabs=state.tabs.filter(x=>x!==p); if(state.active===p){state.active=state.tabs[0]||null; if(state.active)openFile(state.active); else {editor.value=''; highlight();}} renderTabs(); }
function renderCrumbs(){ $('#breadcrumbs').textContent=state.active||''; }
function renderStructure(){
 const el=$('#structureTree'); if(!el)return; el.innerHTML='';
 const src=editor.value; const items=[];
 const re=/(?:class|interface)\s+(\w+)|(?:fn|void|int|float|double|bool|string|kernel[^\n]*|public|private|protected)[^\n;{=]*?\b(\w+)\s*\(/g;
 let m; const seen=new Set();
 while((m=re.exec(src))!==null){const name=m[1]||m[2]; if(!name||seen.has(name))continue; seen.add(name);
  const d=document.createElement('div'); d.className='row'; d.innerHTML=novaIcon(m[1]?'nova':'file')+'<span>'+name+'</span>';
  d.onclick=()=>{const idx=src.indexOf(name); if(idx>=0){editor.focus(); editor.selectionStart=editor.selectionEnd=idx; editor.scrollTop=idx; }};
  el.appendChild(d);}
 if(!items.length&&!el.children.length){el.innerHTML='<div style="color:var(--dim)">No structure</div>';}
}

// ---- run / debug ----
function logOut(s){const o=$('#outputLog'); o.textContent+= (o.textContent?'\n':'')+s;}
function showTab(name){ $$('#bottomTabs button').forEach(b=>b.classList.toggle('active',b.dataset.tab===name)); $$('.bt-pane').forEach(p=>p.classList.toggle('active',p.id==='tab-'+name)); }
$$('#bottomTabs button').forEach(b=>b.onclick=()=>showTab(b.dataset.tab));
function vmPayload(){return {options:state.vm.options,heap_mb:+state.vm.heap_mb,stack:+state.vm.stack,trace:state.vm.trace,strict:state.vm.strict,suspend:state.vm.suspend,port:state.vm.port,debugger:state.vm.debugger,breakpoints:state.bps};}
async function apiPost(path,body){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}); return r.json();}

// ---- Nova Console (bottom) ----
function conPrint(text, cls){
 const el=$('#consoleLog'); if(!el) return;
 const line=document.createElement('div'); line.className=cls||'c-out'; line.textContent=text;
 el.appendChild(line); el.scrollTop=el.scrollHeight;
}
function conCommand(cmd){ conPrint(cmd,'c-cmd'); }
function conEcho(src){ conPrint(src,'c-echo'); }
function showConsole(){ setBottomVisible(true); showTab('console'); const inp=$('#consoleInput'); if(inp) inp.focus(); }
function conRunSource(source, filename, modeLabel){
 return apiPost('/api/run',{source:source,filename:filename}).then(j=>{
   if(j.output) conPrint(j.output.replace(/\s+$/,''),'c-out');
   if(j.error) conPrint('NovaError: '+j.error,'c-err');
   conPrint('Process finished with exit code '+(j.error?1:0),'c-done');
   return j;
 }).catch(e=>{ conPrint('Console backend error: '+e,'c-err'); });
}
async function runProgram(){
 const src=editor.value; const name=state.active||'main.nova';
 showTab('run'); const out=$('#runOutput'); out.textContent='Running '+name+' ...\n';
 const vm=vmPayload();
 conCommand('nova run '+name+'  '+vm.options+' -Xmx'+vm.heap_mb+'m');
 conEcho(src);
 showConsole();
 $('#btnRun').disabled=true;
 $('#sbReady').textContent='Running';
 try{const j=await apiPost('/api/run',{source:src,filename:name});
  out.textContent=(j.output||'')+(j.error?'\nNovaError: '+j.error:'\n\nProcess finished with exit code 0');
  if(j.output) conPrint(j.output.replace(/\s+$/,''),'c-out');
  if(j.error){ conPrint('NovaError: '+j.error,'c-err'); conPrint('Process finished with exit code 1','c-done'); }
  else conPrint('Process finished with exit code 0','c-done');
  $('#sbReady').textContent=j.error?'Finished with errors':'Ready';
  updateProblems(j.error);
 }catch(e){out.textContent='Backend error: '+e; conPrint('Backend error: '+e,'c-err');}
 $('#btnRun').disabled=false;
}
async function startDebug(){
 const src=editor.value; const name=state.active||'main.nova';
 showTab('debug'); $('#debugToolbar').classList.remove('hidden');
 const vm=vmPayload();
 conCommand('nova debug '+name+'  '+vm.options+' -Xmx'+vm.heap_mb+'m -agentlib:jdwp=transport=dt_socket,server=y,suspend='+(vm.suspend?'y':'n')+',address='+vm.port);
 conEcho(src);
 showConsole();
 $('#debugStatus').textContent='Launching VM '+vm.options+' heap='+vm.heap_mb+'MB port='+vm.port+' ...';
 conPrint('Connected to Nova VM (port '+vm.port+', heap '+vm.heap_mb+'MB, debugger '+vm.debugger+')','c-sys');
 state.debug.on=true;
 try{const j=await apiPost('/api/debug/start',{source:src,filename:name,vm:vm,breakpoints:state.bps});
  renderDebugOutput(j); applySnapshot(j.snapshot);
  if(j.output) conPrint(j.output.replace(/\s+$/,''),'c-out');
  if(j.error) conPrint('NovaError: '+j.error,'c-err');
  $('#debugStatus').textContent=j.error?('Error: '+j.error):'Paused (VM '+vm.options+')';
  conPrint(j.error?('Debug launch failed: '+j.error):'Paused at breakpoint / entry','c-sys');
 }catch(e){$('#debugStatus').textContent='Debug backend error: '+e; conPrint('Debug backend error: '+e,'c-err');}
}
async function dbgStep(mode){
 if(!state.debug.on)return;
 conPrint('> '+mode,'c-sys');
 $('#debugStatus').textContent=mode==='resume'?'Resumed':('Stepping '+mode+' ...');
 try{const j=await apiPost('/api/debug/step',{mode:mode});
  if(mode==='stop'){$('#debugStatus').textContent='Stopped'; state.debug.on=false; $('#debugToolbar').classList.add('hidden'); conPrint('Debug session stopped','c-done'); return;}
  renderDebugOutput(j); applySnapshot(j.snapshot);
  if(j.output) conPrint(j.output.replace(/\s+$/,''),'c-out');
  $('#debugStatus').textContent='Paused';
 }catch(e){$('#debugStatus').textContent='Step error: '+e; conPrint('Step error: '+e,'c-err');}
}
function initConsole(){
 const inp=$('#consoleInput'); if(!inp) return;
 const runIt=()=>{
   const code=inp.value.trim(); if(!code) return;
   conPrint('nova> '+code,'c-echo');
   inp.value='';
   conEcho(code);
   conRunSource('fn main() {\n'+code+'\n}', 'console.nova');
 };
 inp.addEventListener('keydown',(e)=>{ if(e.key==='Enter'){ e.preventDefault(); runIt(); }});
 const b=$('#btnConsoleRun'); if(b) b.onclick=runIt;
 const cl=$('#btnConsoleClear'); if(cl) cl.onclick=()=>{ const el=$('#consoleLog'); if(el) el.innerHTML=''; };
 const cx=$('#btnConsoleClose'); if(cx) cx.onclick=(e)=>{ e.stopPropagation(); showTab('run'); };
 conPrint('Nova Console — run output and debug events appear here. Type Nova code in the prompt below.','c-sys');
}

function updateProblems(err){
 const p=$('#problemsList'); const cnt=$('#sbProblems');
 if(err){p.innerHTML='<span class="err">'+esc(err)+'</span>'; cnt.textContent='1 problem';}
 else{p.textContent='No problems'; cnt.textContent='0 problems';}
}
async function startDebug(){
 const src=editor.value; const name=state.active||'main.nova';
 showTab('debug'); $('#debugToolbar').classList.remove('hidden');
 const vm=vmPayload();
 $('#debugStatus').textContent='Launching VM '+vm.options+' heap='+vm.heap_mb+'MB port='+vm.port+' ...';
 state.debug.on=true;
 try{const j=await apiPost('/api/debug/start',{source:src,filename:name,vm:vm,breakpoints:state.bps});
  renderDebugOutput(j); applySnapshot(j.snapshot);
  $('#debugStatus').textContent=j.error?('Error: '+j.error):'Paused (VM '+vm.options+')';
 }catch(e){$('#debugStatus').textContent='Debug backend error: '+e;}
}
function renderDebugOutput(j){
 const o=$('#runOutput');
 if(j&&j.output){o.textContent=j.output+(j.error?'\nNovaError: '+j.error:'');} else if(j&&j.error){o.textContent='NovaError: '+j.error;}
 if(j&&j.vm){logOut('Debug VM options: '+j.vm.options+' | heap '+j.vm.heap_mb+'MB trace='+j.vm.trace);}
}
function applySnapshot(snap){
 if(!snap||!snap.length){$('#debugVars').textContent='(running / no frame)'; $('#debugStack').textContent=''; return;}
 const fr=snap[snap.length-1];
 state.debug.line=fr[1];
 let vs=''; Object.keys(fr[2]||{}).forEach(k=>{vs+=k+' = '+JSON.stringify(fr[2][k])+'\n';});
 $('#debugVars').textContent=vs||'(no locals)';
 $('#debugStack').textContent=snap.map((f,i)=>'#'+i+' '+f[0]+':'+f[1]).join('\n');
 renderBps(); highlight(); renderWatches(fr[2]);
}
const watches=[];
function renderWatches(vars){
 const w=$('#watches'); w.innerHTML='';
 watches.forEach((expr,i)=>{const d=document.createElement('div'); d.textContent=expr+' = '+(vars&&expr in vars?JSON.stringify(vars[expr]):'?'); w.appendChild(d);});
}
$('#btnWatchAdd').onclick=()=>{const v=$('#watchInput').value.trim(); if(v){watches.push(v); $('#watchInput').value=''; renderWatches({});}};
function renderBps(){
 const el=$('#debugBps'); let s=''; Object.keys(state.bps).forEach(f=>{state.bps[f].forEach(ln=>{s+=f.split('/').pop()+':'+ln+'\n';});});
 el.textContent=s||'No breakpoints (click a line number)';
}
function toggleBp(line){
 const name=curName(); if(!name)return;
 state.bps[name]=state.bps[name]||[];
 const i=state.bps[name].indexOf(line);
 if(i>=0)state.bps[name].splice(i,1); else state.bps[name].push(line);
 renderLineNumbers(); renderBps();
}
async function dbgStep(mode){
 if(!state.debug.on)return;
 $('#debugStatus').textContent=mode==='resume'?'Resumed':('Stepping '+mode+' ...');
 try{const j=await apiPost('/api/debug/step',{mode:mode});
  if(mode==='stop'){$('#debugStatus').textContent='Stopped'; state.debug.on=false; $('#debugToolbar').classList.add('hidden'); return;}
  renderDebugOutput(j); applySnapshot(j.snapshot);
  $('#debugStatus').textContent='Paused';
 }catch(e){$('#debugStatus').textContent='Step error: '+e;}
}

// ---- VM settings (right tool + modal share state) ----
function readVmFromUI(){
 state.vm.options=$('#vmOptions').value; state.vm.heap_mb=+$('#vmHeapMax').value||512; state.vm.stack=+$('#vmStack').value||256;
 state.vm.trace=$('#vmTrace').checked; state.vm.strict=$('#vmStrict').checked; state.vm.suspend=$('#vmSuspend').checked;
 state.vm.port=$('#vmPort').value; state.vm.debugger=$('#vmDebugger').value;
 $('#sbVm').textContent='VM: '+state.vm.options;
 localStorage.setItem('novaVm',JSON.stringify(state.vm));
}
function writeVmToUI(){
 $('#vmOptions').value=state.vm.options; $('#vmHeapMax').value=state.vm.heap_mb; $('#vmStack').value=state.vm.stack;
 $('#vmTrace').checked=state.vm.trace; $('#vmStrict').checked=state.vm.strict; $('#vmSuspend').checked=state.vm.suspend;
 $('#vmPort').value=state.vm.port; $('#vmDebugger').value=state.vm.debugger;
 $('#sbVm').textContent='VM: '+state.vm.options;
}
['vmOptions','vmHeapMax','vmStack','vmTrace','vmStrict','vmPort','vmDebugger','vmSuspend'].forEach(id=>{const el=document.getElementById(id); if(el){el.addEventListener('input',readVmFromUI); el.addEventListener('change',readVmFromUI);}});
function openSettings(){
 $('#setVmOptions').value=state.vm.options; $('#setVmHeap').value=state.vm.heap_mb; $('#setVmStack').value=state.vm.stack; $('#setVmPort').value=state.vm.port;
 $('#setVmTrace').checked=state.vm.trace; $('#setVmStrict').checked=state.vm.strict; $('#setVmSuspend').checked=state.vm.suspend; $('#setVmDebugger').value=state.vm.debugger;
 $('#modalSettings').classList.remove('hidden');
}
$('#btnSettings').onclick=openSettings;
$('#btnSettingsCancel').onclick=()=>$('#modalSettings').classList.add('hidden');
$('#btnSettingsOk').onclick=()=>{
 state.vm.options=$('#setVmOptions').value; state.vm.heap_mb=+$('#setVmHeap').value||512; state.vm.stack=+$('#setVmStack').value||256; state.vm.port=$('#setVmPort').value;
 state.vm.trace=$('#setVmTrace').checked; state.vm.strict=$('#setVmStrict').checked; state.vm.suspend=$('#setVmSuspend').checked; state.vm.debugger=$('#setVmDebugger').value;
 writeVmToUI(); readVmFromUI(); $('#modalSettings').classList.add('hidden'); logOut('VM settings applied: '+state.vm.options+' heap='+state.vm.heap_mb+'MB');
};

// ---- theme editor ----
function openThemeEditor(){
 const cur=state.customThemes[state.theme]||THEMES[state.theme]||THEMES.darcula;
 const fields=['bg','panel','fg','kw','str','num','com','cls','fn','accent'];
 const box=$('#themeEditorFields'); box.innerHTML='';
 fields.forEach(k=>{const row=document.createElement('div'); row.className='theme-row';
  row.innerHTML='<label>'+k+'</label>';
  const inp=document.createElement('input'); inp.type='color'; inp.value=cur[k]||'#000000'; inp.dataset.key=k;
  row.appendChild(inp); box.appendChild(row);});
 $('#themeExportOut').textContent='';
 $('#modalTheme').classList.remove('hidden');
}
$('#btnThemes').onclick=openThemeEditor;
$('#themeSelect').onchange=(e)=>{const v=e.target.value; const tl=document.querySelector('#themeBtn .jb-dd-label'); if(tl) tl.textContent=e.target.options[e.target.selectedIndex]?.text||v; if(v==='custom'){openThemeEditor();} else applyTheme(v);};
$('#btnThemeCancel').onclick=()=>$('#modalTheme').classList.add('hidden');
$('#btnThemeOk').onclick=()=>{
 const t={}; $$('#themeEditorFields input').forEach(i=>{t[i.dataset.key]=i.value;});
 state.customThemes.custom=t; applyTheme('custom',t); $('#modalTheme').classList.add('hidden');
 localStorage.setItem('novaCustomTheme',JSON.stringify(t));
};
$('#btnThemeExport').onclick=()=>{
 const t={}; $$('#themeEditorFields input').forEach(i=>{t[i.dataset.key]=i.value;});
 $('#themeExportOut').textContent=JSON.stringify({name:'custom',colors:t},null,2);
};

// ---- toolbar wiring ----
$('#btnRun').onclick=runProgram;
$('#btnDebug').onclick=startDebug;
$('#btnStop').onclick=()=>dbgStep('stop');
$('#btnResume').onclick=()=>dbgStep('resume');
$('#btnPause').onclick=()=>dbgStep('resume');
$('#btnStepOver').onclick=()=>dbgStep('over');
$('#btnStepInto').onclick=()=>dbgStep('into');
$('#btnStepOut').onclick=()=>dbgStep('out');
$('#btnStopDebug').onclick=()=>dbgStep('stop');
$('#btnNew').onclick=()=>{
 const name='untitled_'+Date.now()+'.nova';
 state.contents[name]='// New Nova file\nfn main() {\n    print("Hello Nova!");\n}\n';
 if(!state.files.includes(name))state.files.push(name);
 state.active=name; state.tabs.push(name); editor.value=state.contents[name]; highlight(); renderProject(); renderTabs(); renderCrumbs();
};
$('#btnCollapseAll').onclick=()=>{$$('#projectTree .dir').forEach(d=>d.classList.remove('open')); $('#projectTree ol').forEach(o=>o.style.display='none');};
$$('.rt-tabs button').forEach(b=>b.onclick=()=>{$$('.rt-tabs button').forEach(x=>x.classList.toggle('active',x===b)); $$('.rt-pane').forEach(p=>p.classList.toggle('active',p.id==='rt-'+b.dataset.rt));});
editor.addEventListener('input',()=>{highlight(); if(state.active)state.contents[state.active]=editor.value;});
editor.addEventListener('scroll',syncScroll);
editor.addEventListener('click',updateStatus);
editor.addEventListener('keyup',updateStatus);
document.addEventListener('keydown',(e)=>{
 if(e.key==='F5'&&!e.shiftKey){e.preventDefault(); runProgram();}
 if(e.key==='F9'){e.preventDefault(); dbgStep('resume');}
 if(e.key==='F8'){e.preventDefault(); dbgStep('over');}
 if(e.key==='F7'){e.preventDefault(); dbgStep('into');}
 if(e.shiftKey&&e.key==='F5'){e.preventDefault(); startDebug();}
 if(e.key==='s'&&(e.ctrlKey||e.metaKey)){e.preventDefault(); logOut('Saved '+curName()+' (in-memory; backend save not wired)');}
});


// ---- custom JetBrains dropdowns ----
function initJBDropdown(btnId, menuId, hiddenId){
 const btn=document.getElementById(btnId), menu=document.getElementById(menuId), hidden=document.getElementById(hiddenId);
 if(!btn||!menu) return;
 const label=btn.querySelector('.jb-dd-label');
 function close(){ menu.classList.add('hidden'); }
 function open(){ menu.classList.remove('hidden'); }
 btn.onclick=(e)=>{ e.stopPropagation(); menu.classList.contains('hidden')?open():close(); };
 menu.querySelectorAll('button').forEach(b=>{
   b.onclick=()=>{
     menu.querySelectorAll('button').forEach(x=>x.classList.remove('sel')); b.classList.add('sel');
     if(label) label.textContent=b.textContent;
     if(hidden){ hidden.value=b.dataset.val; hidden.dispatchEvent(new Event('change',{bubbles:true})); }
     close();
   };
 });
 document.addEventListener('click',close);
}
initJBDropdown('runConfigBtn','runConfigMenu','runConfig');
initJBDropdown('themeBtn','themeMenu','themeSelect');


// IntelliJ dialog extras
(function(){
 const x1=document.getElementById('btnSettingsX'); if(x1) x1.onclick=()=>$('#modalSettings').classList.add('hidden');
 const x2=document.getElementById('btnThemeX'); if(x2) x2.onclick=()=>$('#modalTheme').classList.add('hidden');
 const ap=document.getElementById('btnSettingsApply'); if(ap) ap.onclick=()=>{ const ok=document.getElementById('btnSettingsOk'); if(ok) ok.click(); };
 const rn=document.getElementById('btnSettingsRun'); if(rn) rn.onclick=()=>{ const ok=document.getElementById('btnSettingsOk'); if(ok) ok.click(); runProgram(); };
 const nm=document.getElementById('setVmName'); const rc=document.getElementById('runConfig');
 document.querySelectorAll('.jb-tree-item').forEach(it=>{ it.onclick=()=>{ document.querySelectorAll('.jb-tree-item').forEach(y=>y.classList.remove('sel')); it.classList.add('sel'); if(nm) nm.value=it.textContent.trim(); if(rc){ rc.value=it.textContent.includes('Debug')?'debug':(it.textContent.includes('Custom')?'custom':'main'); rc.dispatchEvent(new Event('change',{bubbles:true})); } }; });
})();

// ---- init ----
(function init(){
 try{const vm=JSON.parse(localStorage.getItem('novaVm')||'null'); if(vm)state.vm=Object.assign(state.vm,vm);}catch(e){}
 try{const ct=JSON.parse(localStorage.getItem('novaCustomTheme')||'null'); if(ct)state.customThemes.custom=ct;}catch(e){}
 writeVmToUI();
 const savedTheme=localStorage.getItem('novaTheme')||'darcula';
 $('#themeSelect').value=THEMES[savedTheme]?savedTheme:'darcula';
 applyTheme(THEMES[savedTheme]?savedTheme:'darcula');
 $('#themeSelect').addEventListener('change',()=>localStorage.setItem('novaTheme',$('#themeSelect').value));
 editor.value='// Loading project...'; highlight();
 loadFiles().then(()=>{ if(state.active)state.contents[state.active]=editor.value; renderBps(); });
 logOut('Nova IDE ready. Tools: F5 run, Shift+F5 debug, F9 resume, F8 step over, F7 step into.');
})();

initConsole();

// ---- toggleable bottom / console ----
let _bottomHidden=false;
function setBottomVisible(vis){ _bottomHidden=!vis; var ba=document.getElementById('bottomArea'); if(ba){ ba.style.display=vis?'flex':'none'; } if(!vis){ document.querySelectorAll('#bottomTabs button').forEach(function(b){b.classList.remove('active');}); document.querySelectorAll('.bt-pane').forEach(function(p){p.classList.remove('active');}); } }
function toggleBottomTo(tab){ var btn=document.querySelector('#bottomTabs button[data-tab="'+tab+'"]'); var isActive = btn && btn.classList.contains('active') && !_bottomHidden; if(isActive){ setBottomVisible(false); } else { setBottomVisible(true); showTab(tab); } }
document.querySelectorAll('#bottomTabs button').forEach(function(b){ b.onclick=function(){ toggleBottomTo(b.dataset.tab); }; });
(function(){ var cx=document.getElementById('btnConsoleClose'); if(cx) cx.onclick=function(e){ e.stopPropagation(); setBottomVisible(false); }; })();
document.addEventListener('keydown',function(e){ if(e.ctrlKey && e.code==='Backquote'){ e.preventDefault(); toggleBottomTo('console'); } });


// ---- project switcher popup ----
(function initProjMenu(){
 var btn=document.getElementById('projBtn'), menu=document.getElementById('projMenu'); if(!btn||!menu) return;
 function close(){ menu.classList.add('hidden'); }
 btn.onclick=function(e){ e.stopPropagation(); menu.classList.contains('hidden')?menu.classList.remove('hidden'):close(); };
 document.addEventListener('click',function(){ close(); });
 menu.addEventListener('click',function(e){ e.stopPropagation(); });
 var p=document.getElementById('pmPath'), cp=document.getElementById('pmCurPath');
 function setPaths(){ var loc=location.pathname||''; var root='E:\\nova ide'; try{ var u=new URL(location.href); if(u.origin.indexOf('127.0.0.1')>=0||u.origin.indexOf('localhost')>=0){ root='E:\\nova ide'; } }catch(e){} if(cp) cp.textContent=root; if(p) p.textContent=root; }
 setPaths();
 var openB=document.getElementById('pmOpen'); if(openB) openB.onclick=function(){ close(); if(window.pywebview && pywebview.api && pywebview.api.open_folder){ pywebview.api.open_folder(); } else if(window.showDirectoryPicker){ showDirectoryPicker().catch(function(){}); } else { logOut('Open…: choose a project folder (native file picker available in the desktop app).'); } };
 var cloneB=document.getElementById('pmClone'); if(cloneB) cloneB.onclick=function(){ close(); var url=prompt('Clone Repository — Git URL:','https://github.com/'); if(url){ logOut('Cloning '+url+' … (git clone runs in a terminal; paste the URL into your git client)'); } };
 var homeB=document.getElementById('pmHome'); if(homeB) homeB.onclick=function(){ close(); logOut('Nova Home: welcome screen (coming soon in Nova IDE).'); };
})();


// ---- Git tool window ----
let gitState={repo:false,branch:'',files:[],log:[],branches:[],remote:'',ahead:0,behind:0};
function gitBadge(f){ var c=f.x==='?'?'?':(f.y&&f.y!==' '&&f.y!=='?'?f.y:(f.x==='A'?'A':(f.x==='U'||f.y==='U'?'U':(f.x||'M')))); return '<span class="git-badge gb-'+c+'">'+c+'</span>'; }
function gitIgnored(p){ return /(^|\/)\.git\//.test(p) || p==='dist/NovaIDE.exe' || /^(build|dist)\//.test(p); }
function gitVisibleFiles(){ return (gitState.files||[]).filter(function(f){ return !gitIgnored(f.path); }); }
async function gitApi(body){ var r=await fetch('/api/git',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}); return r.json(); }
function gitLogPrint(s,cls){ var el=document.getElementById('gitLogOut'); if(!el) return; el.textContent += s+'\n'; el.scrollTop=el.scrollHeight; var st=document.querySelector('#bottomTabs button[data-tab="gitlog"]'); if(st) st.classList.add('git-updated'); }
function setLeftTool(which){
 var p=document.getElementById('leftTool'), g=document.getElementById('gitTool');
 if(!p||!g) return;
 var showGit = (which==='git');
 p.classList.toggle('hidden-pane', showGit);
 g.classList.toggle('hidden-pane', !showGit);
 var sp=document.getElementById('stripeProject'), sg=document.getElementById('stripeGit');
 if(sp) sp.classList.toggle('active', !showGit); if(sg) sg.classList.toggle('active', showGit);
}
function renderGit(){
 var body=document.getElementById('gitBody'); if(!body) return;
 if(!gitState.repo){
   body.innerHTML='<div class="git-empty"><div class="big">No Git repository</div>This project is not under Git yet.<br><button class="git-btn" id="btnGitInit2">Create Git Repository</button></div>';
   var b=document.getElementById('btnGitInit2'); if(b) b.onclick=gitInit;
   return;
 }
 var files=gitVisibleFiles();
 var staged=files.filter(function(f){return f.x!==' '&&f.x!=='?';});
 var unstaged=files.filter(function(f){return f.x==='?'||(f.y&&f.y!==' ');});
 var html='';
 html+='<div class="git-sec">Branch</div>';
 html+='<div class="git-branch-row cur">'+esc(gitState.branch||'(detached)')+(gitState.remote?' <span class="gup">→ '+esc(gitState.remote)+'</span>':'');
 if(gitState.ahead) html+=' <span class="gup">↑'+gitState.ahead+'</span>';
 if(gitState.behind) html+=' <span class="gup">↓'+gitState.behind+'</span>';
 html+='</div>';
 (gitState.branches||[]).forEach(function(br){ if(br.name!==gitState.branch) html+='<div class="git-branch-row" data-br="'+esc(br.name)+'">⎇ '+esc(br.name)+(br.upstream?' <span class="gup">'+esc(br.upstream)+'</span>':'')+'</div>'; });
 html+='<div class="git-tools"><button class="git-btn ghost" id="btnGitFetch">Fetch</button><button class="git-btn ghost" id="btnGitPull">Pull</button><button class="git-btn" id="btnGitPush">Push</button></div>';
 function fileRows(list, stagedFlag){
   if(!list.length) return '<div class="git-row" style="cursor:default;color:#6f737a">Nothing here</div>';
   return list.map(function(f){ return '<div class="git-row" data-path="'+esc(f.path)+'" data-staged="'+(stagedFlag?'1':'0')+'">'+gitBadge(f)+'<span class="gpath">'+esc(f.path)+'</span><button class="gact" data-act="'+(stagedFlag?'reset':'add')+'">'+(stagedFlag?'Unstage':'Stage')+'</button><button class="gact" data-act="diff">Diff</button></div>'; }).join('');
 }
 html+='<div class="git-sec">Changes ('+unstaged.length+')</div>'+fileRows(unstaged,false);
 html+='<div class="git-sec">Staged ('+staged.length+')</div>'+fileRows(staged,true);
 html+='<div class="git-sec">Commit</div><div class="git-commit-box"><textarea id="gitMsg" placeholder="Commit message…"></textarea><label class="git-check"><input type="checkbox" id="gitAddAll" checked> Stage all files before commit</label><button class="git-btn" id="btnGitCommit">Commit</button></div>';
 html+='<div id="gitDiffBox"></div>';
 html+='<div class="git-sec">Recent commits</div>';
 if(gitState.log&&gitState.log.length) html+=gitState.log.slice(0,15).map(function(l){return '<div class="git-log-row"><span class="gh">'+esc(l.hash)+'</span>'+esc(l.msg)+'</div>';}).join(''); else html+='<div class="git-log-row">No commits yet</div>';
 body.innerHTML=html;
 body.querySelectorAll('.git-row[data-path]').forEach(function(row){
   row.onclick=function(e){
     var actBtn=e.target.closest('[data-act]');
     var path=row.dataset.path;
     if(actBtn){ e.stopPropagation(); gitFileAction(actBtn.dataset.act, path, row.dataset.staged==='1'); return; }
     openFile(path);
   };
 });
 body.querySelectorAll('.git-branch-row[data-br]').forEach(function(el){ el.onclick=function(){ gitCheckout(el.dataset.br); }; });
 var bc=document.getElementById('btnGitCommit'); if(bc) bc.onclick=gitCommit;
 var bp=document.getElementById('btnGitPush'); if(bp) bp.onclick=function(){ gitRemote('push'); };
 var bl=document.getElementById('btnGitPull'); if(bl) bl.onclick=function(){ gitRemote('pull'); };
 var bf=document.getElementById('btnGitFetch'); if(bf) bf.onclick=function(){ gitRemote('fetch'); };
}
async function refreshGit(){
 try{ var j=await gitApi({action:'status'}); gitState=Object.assign(gitState,j); renderGit(); decorateTreeGit(); updateBranchUI(); }
 catch(e){ var b=document.getElementById('gitBody'); if(b) b.innerHTML='<div class="git-empty">Git backend unavailable: '+esc(''+e)+'</div>'; }
}
function updateBranchUI(){
 var els=document.querySelectorAll('.branch-btn');
 els.forEach(function(el){ if(gitState.branch) { var t=el.childNodes; } });
 var sb=document.getElementById('sbBranch'); if(sb&&gitState.branch) sb.innerHTML='<span class="ic">'+(window.__branchSvg||'')+'</span> Lào'.slice(0,0)||sb.innerHTML;
 var btn=document.querySelector('.branch-btn'); if(btn){ btn.innerHTML=btn.innerHTML.replace(/[^<]*<span class="chev"/, ' '+esc(gitState.branch)+' <span class="chev"'); }
}
function decorateTreeGit(){
 var map={}; (gitState.files||[]).forEach(function(f){ if(!gitIgnored(f.path)) map[f.path]=f; });
 document.querySelectorAll('#projectTree .row[data-path]').forEach(function(row){
   var f=map[row.dataset.path]; if(!f) return;
   var nameEl=row.querySelector('span:last-child'); if(!nameEl) return;
   var c=f.x==='?'?'U':(f.y&&f.y!==' '&&f.y!=='?'?f.y:(f.x==='A'?'A':(f.x||'M')));
   nameEl.classList.add('st-'+c);
   if(!row.querySelector('.git-badge')){ var b=document.createElement('span'); b.className='git-badge gb-'+c; b.textContent=c; b.style.marginLeft='6px'; row.appendChild(b); }
 });
}
async function gitInit(){ gitLogPrint('$ git init',''); var j=await gitApi({action:'init'}); gitLogPrint(j.stdout||j.stderr||(j.ok?'Initialized':'Failed'),''); if(j.ok){ conPrint('Git repository created','c-sys'); } await refreshGit(); }
async function gitFileAction(act,path,staged){
 if(act==='add'){ gitLogPrint('$ git add -- '+path,''); var j=await gitApi({action:'add',path:path}); }
 else if(act==='reset'){ gitLogPrint('$ git reset -- '+path,''); var j=await gitApi({action:'reset',path:path}); }
 else if(act==='diff'){ gitShowDiff(path,staged); return; }
 else return;
 if(j&&(j.stdout||j.stderr)) gitLogPrint((j.stdout||'')+(j.stderr||''),'');
 await refreshGit();
}
async function gitShowDiff(path,staged){
 showTab('gitlog'); setBottomVisible(true);
 gitLogPrint('$ git diff '+(staged?'--cached ':'')+path,'');
 var j=await gitApi({action:'diff',path:path,staged:staged});
 var box=document.getElementById('gitDiffBox');
 var txt=(j.stdout||j.stderr||'(no diff)');
 if(box) box.innerHTML='<div class="git-sec">Diff — '+esc(path)+'</div><pre class="git-diff">'+esc(txt)+'</pre>';
 gitLogPrint(txt,'');
}
async function gitCommit(){
 var msg=(document.getElementById('gitMsg')||{}).value||'';
 var addAll=(document.getElementById('gitAddAll')||{}).checked;
 if(!msg.trim()){ gitLogPrint('Commit message required',''); return; }
 gitLogPrint('$ git '+(addAll?'add -A && ':'')+'commit -m "'+msg+'"','');
 var j=await gitApi({action:'commit',message:msg,add_all:!!addAll});
 gitLogPrint((j.stdout||'')+(j.stderr||(j.ok?'Committed':'Commit failed: '+(j.error||''))),'');
 await refreshGit();
}
async function gitRemote(kind){
 gitLogPrint('$ git '+kind,''); showTab('gitlog'); setBottomVisible(true);
 var j=await gitApi({action:kind});
 gitLogPrint((j.stdout||'')+(j.stderr||(j.ok?'Done':'Failed: '+(j.error||''))),'');
 await refreshGit();
}
async function gitCheckout(br){ gitLogPrint('$ git checkout '+br,''); var j=await gitApi({action:'checkout_branch',branch:br}); gitLogPrint((j.stdout||'')+(j.stderr||''),''); await refreshGit(); }
(function initGit(){
 var sg=document.getElementById('stripeGit');
 if(sg) sg.onclick=function(){ var g=document.getElementById('gitTool'); var hidden=g.classList.contains('hidden-pane'); if(hidden){ setLeftTool('git'); refreshGit(); } else setLeftTool('project'); };
 var sp=document.getElementById('stripeProject');
 if(sp) sp.onclick=function(){ setLeftTool('project'); };
 var rf=document.getElementById('btnGitRefresh'); if(rf) rf.onclick=refreshGit;
 var pm=document.getElementById('pmGitInit'); if(pm) pm.onclick=function(){ var m=document.getElementById('projMenu'); if(m) m.classList.add('hidden'); gitInit(); setLeftTool('git'); };
 refreshGit();
})();

