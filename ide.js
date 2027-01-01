
const NOVA_ICONS={ nova:'language', file:'description', folder:'folder', folderOpen:'folder_open', chev:'expand_more', py:'code', js:'code', css:'palette', html:'language', md:'article', json:'data_object', img:'image', txt:'notes', log:'receipt_long', cfg:'settings', lock:'lock' };
function iconForFile(p){
 const e=(p.split('.').pop()||'').toLowerCase(); const b=(p.split('/').pop()||'').toLowerCase();
 if(p.endsWith('.nova'))return 'nova';
 if(e==='py')return 'py'; if(e==='js')return 'js'; if(e==='css')return 'css';
 if(e==='html'||e==='htm')return 'html'; if(e==='md')return 'md';
 if(e==='json'||e==='jsonl')return 'json'; if(['png','jpg','jpeg','gif','svg','webp','ico'].includes(e))return 'img';
 if(['txt','model','modelfile'].includes(e)||b.startsWith('model')||b==='modelfile')return 'txt';
 if(e==='log')return 'log'; if(e==='cfg'||e==='toml'||e==='ini'||b==='pyvenv.cfg')return 'cfg';
 if(b==='.gitignore'||b==='.gitattributes')return 'lock';
 if(['mp4','mov','webm'].includes(e))return 'img';
 return 'file';
}
function novaIcon(kind){return '<span class="ic"><span class="ms-sym">'+(NOVA_ICONS[kind]||NOVA_ICONS.file)+'</span></span>';}

'use strict';
// ===== Nova IDE (IntelliJ/PyCharm-style layout) =====
const $=(s)=>document.querySelector(s);
const $$=(s)=>[...document.querySelectorAll(s)];
const editor=$('#editor'), hl=$('#highlightCode'), hlPre=$('#highlight'), linesEl=$('#lineNumbers');
const state={files:[],tabs:[],active:null,contents:{},bps:{},debug:{on:false},vm:{options:'-Xmx512m -Xms64m',heap_mb:512,stack:256,trace:false,strict:true,suspend:false,port:'5005',debugger:'nova'},theme:'darcula',customThemes:{},projectRoot:'',projectName:'nova-project',projectDirs:[]};

// ---- themes ----
const THEMES={
 darcula:{bg:'#1e1f22',panel:'#26282c',panel2:'#2b2d30',fg:'#bcbec4',dim:'#6f737a',border:'#393b40',hover:'#2e3033',selection:'#2e436e',kw:'#cf8e6d',str:'#6aab73',num:'#2aacb8',com:'#7a7e85',cls:'#bcbec4',fn:'#56a8f5',accent:'#3574f0'},
 dracula:{bg:'#282a36',panel:'#343746',panel2:'#3d4054',fg:'#f8f8f2',dim:'#9aa3c0',border:'#44475a',hover:'#3d4054',selection:'#44475a',kw:'#ff79c6',str:'#f1fa8c',num:'#bd93f9',com:'#6272a4',cls:'#8be9fd',fn:'#50fa7b',accent:'#ff79c6'},
 'one-dark':{bg:'#282c34',panel:'#21252b',panel2:'#323842',fg:'#abb2bf',dim:'#828997',border:'#3d434f',hover:'#333a45',selection:'#3e4451',kw:'#c678dd',str:'#98c379',num:'#d19a66',com:'#5c6370',cls:'#e5c07b',fn:'#61afef',accent:'#61afef'},
 cappuccino:{bg:'#2b2118',panel:'#3a2d20',panel2:'#463627',fg:'#f5e9da',dim:'#b8a894',border:'#57432f',hover:'#4d3a28',selection:'#5c4630',kw:'#e8a87c',str:'#a8c686',num:'#e27d60',com:'#9b8b7a',cls:'#f2c94c',fn:'#85c7de',accent:'#d9a05b'},
 light:{bg:'#ffffff',panel:'#f0f0f0',fg:'#222222',kw:'#0000ff',str:'#067d17',num:'#1750eb',com:'#808080',cls:'#2c5f2d',fn:'#5a3fa0',accent:'#2470c5'},
 solarized:{bg:'#002b36',panel:'#073642',fg:'#93a1a1',kw:'#859900',str:'#2aa198',num:'#b58900',com:'#586e75',cls:'#268bd2',fn:'#268bd2',accent:'#268bd2'},
 'high-contrast':{bg:'#000000',panel:'#000000',fg:'#ffffff',kw:'#ffff00',str:'#00ff00',num:'#00ffff',com:'#bbbbbb',cls:'#00ffff',fn:'#ffff00',accent:'#00ff00'},
 monokai:{bg:'#272822',panel:'#3e3d32',fg:'#f8f8f2',kw:'#f92672',str:'#e6db74',num:'#ae81ff',com:'#75715e',cls:'#a6e22e',fn:'#a6e22e',accent:'#f92672'}
};
const THEME_LABELS={darcula:'Darcula',dracula:'Dracula','one-dark':'One Dark',cappuccino:'Cappuccino',light:'Light',solarized:'Solarized Dark','high-contrast':'High Contrast',monokai:'Monokai',custom:'Custom…'};
function applyTheme(name,custom){
 const t=custom||state.customThemes[name]||THEMES[name]||THEMES.darcula;
 state.theme=name;
 const r=document.documentElement.style;
 const set=(k,v)=>{ if(v) r.setProperty(k,v); };
 set('--bg',t.bg); set('--editor-bg',t.editorBg||t.bg); set('--panel',t.panel);
 set('--panel2',t.panel2); set('--fg',t.fg); set('--dim',t.dim);
 set('--border',t.border); set('--hover',t.hover);
 set('--row-sel',t.selection); set('--selection',t.selection);
 set('--kw',t.kw); set('--str',t.str); set('--num',t.num); set('--com',t.com); set('--cls',t.cls); set('--fn',t.fn); set('--accent',t.accent);
 set('--tab-active',t.tabActive||t.bg);
 // JetBrains chrome aliases (used by the New UI rules)
 set('--jb-bg',t.bg); set('--jb-panel',t.panel); set('--jb-panel2',t.panel2||t.panel);
 set('--jb-hover',t.hover); set('--jb-border',t.border); set('--jb-sel',t.selection); set('--jb-accent',t.accent);
 const lbl=THEME_LABELS[name]||name; const sb=document.getElementById('sbTheme'); if(sb) sb.textContent=lbl;
 const dd=document.querySelector('#themeBtn .jb-dd-label'); if(dd) dd.textContent=lbl;
 try{ localStorage.setItem('novaTheme',name); }catch(e){}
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
 hl.innerHTML=applySquiggles(out)+'\n';
 syncScroll(); renderLineNumbers(); updateStatus();
 tagTabProblems(); tagLines();
}

// ---- live syntax diagnostics (IDEA-style squiggles + warnings) ----
let __diags=[]; let __diagSeq=0; let __diagTimer=null;
function diagRanges(src){
 // returns [[start,end,sev,msg],...] char offsets into src
 const lines=src.split('\n'); const starts=[0]; for(let k=0;k<lines.length;k++) starts.push(starts[k]+lines[k].length+1);
 const out=[];
 (__diags||[]).forEach(function(d){
  const li=Math.min(Math.max((d.line||1)-1,0),lines.length-1);
  const a=starts[li]+Math.max(0,(d.col||1)-1);
  let b=starts[li]+Math.max((d.col||1)-1,(d.end||(d.col||1)+1)-1);
  if(b<=a) b=a+1;
  // clamp to line (no newline)
  const le=starts[li]+lines[li].length; if(b>le) b=le; if(a>le) return;
  out.push([a,b,d.severity||'error',d.message||'']);
 });
 return out;
}
function applySquiggles(html){
 const src=editor.value; if(!src||!__diags||!__diags.length) return html;
 const ranges=diagRanges(src); if(!ranges.length) return html;
 // work on plain-text segments: rebuild from src using same tokenizing is complex; instead
 // wrap by tracking visible chars in html (tags are zero-width). html currently has escaped text + <span...> tags.
 const escMap={'&':'&amp;','<':'&lt;','>':'&gt;'};
 // Build plain text positions: walk html, map each visible char to html index range.
 const pos=[]; // pos[charIndex] = [htmlStart, htmlEnd]
 let i=0;
 while(i<html.length){
  const lt=html.indexOf('<',i);
  if(lt<0){ for(let k=i;k<html.length;k++) pos.push([k,k+1]); break; }
  for(let k=i;k<lt;k++){
   if(html[k]==='&'){ const semi=html.indexOf(';',k); const len=(semi<0?1:semi-k+1); pos.push([k,k+len]); k+=len-1; }
   else pos.push([k,k+1]);
  }
  const gt=html.indexOf('>',lt); if(gt<0) break; i=gt+1;
 }
 const charCount=pos.length;
 // HTML trailing '\n' appended in highlight() is NOT here (applySquiggles runs before it) -> charCount==src.length
 const sorted=ranges.slice().sort(function(x,y){return x[0]-y[0]||y[1]-x[1];});
 // merge overlaps: error wins, longest wins
 const merged=[];
 sorted.forEach(function(r){
  const last=merged[merged.length-1];
  if(last&&r[0]<last[1]){ if(r[2]==='error'&&last[2]!=='error'){last[2]='error';last[3]=r[3];} if(r[1]>last[1])last[1]=r[1]; }
  else merged.push([r[0],r[1],r[2],r[3]]);
 });
 let out='', cursor=0; // cursor in char space; we emit html slices
 let htmlCursor=0;
 function htmlPos(ci){ return ci>=pos.length?html.length:pos[ci][0]; }
 merged.forEach(function(r){
  const a=Math.max(0,Math.min(r[0],charCount)), b=Math.max(a+1,Math.min(r[1],charCount));
  if(a>=charCount) return;
  const ha=htmlPos(a), hb=(b>=pos.length?html.length:pos[b][0]);
  out+=html.slice(htmlCursor,ha);
  const cls=r[2]==='error'?'sq-err':'sq-warn';
  out+='<span class="'+cls+'" title="'+esc(r[3]).replace(/"/g,'&quot;')+'">'+html.slice(ha,hb)+'</span>';
  htmlCursor=hb;
 });
 out+=html.slice(htmlCursor);
 return out;
}
function tagLines(){
 const errs={}, warns={};
 (__diags||[]).forEach(function(d){ if(d.severity==='error') errs[d.line]=1; else warns[d.line]=1; });
 linesEl.querySelectorAll('.ln').forEach(function(el){
  const n=+el.dataset.line;
  el.classList.toggle('has-error',!!errs[n]);
  el.classList.toggle('has-warn',!errs[n]&&!!warns[n]);
 });
}
function badgeHTML(list){
 const e=(list||[]).filter(function(d){return d.severity==='error';}).length;
 const w=(list||[]).filter(function(d){return d.severity!=='error';}).length;
 if(!e&&!w) return '';
 return (e?'<span class="tp-err">\u26a0 '+e+'</span>':'')+(w?'<span class="tp-warn">'+(e?' ':'')+'\u26a0 '+w+'</span>':'');
}
function badgeTitle(list){
 const e=(list||[]).filter(function(d){return d.severity==='error';}).length;
 const w=(list||[]).filter(function(d){return d.severity!=='error';}).length;
 return e+' error(s), '+w+' warning(s)';
}
function tagTabProblems(){
 const bar=$('#editorTabs'); if(!bar||!state.active) return;
 const tab=bar.querySelector('.tab[data-path="'+state.active.replace(/"/g,'')+'"]');
 if(!tab) return;
 const list=(state._diagByFile&&state._diagByFile[state.active])||[];
 const e=list.filter(function(d){return d.severity==='error';}).length;
 const w=list.filter(function(d){return d.severity!=='error';}).length;
 let badge=tab.querySelector('.tab-prob');
 if(e||w){ if(!badge){badge=document.createElement('span'); badge.className='tab-prob'; tab.appendChild(badge);}
  badge.innerHTML=badgeHTML(list);
  badge.title=e+' error(s), '+w+' warning(s)'; }
 else if(badge) badge.remove();
}
function renderProblemsPane(){
 const p=$('#problemsList'); const cnt=$('#sbProblems'); if(!p)return;
 const all=state._diagByFile||{}; const cur=state.active?all[state.active]:null;
 let list=(cur&&cur.length)?cur.slice():(state.active?[]:(all.__pendingDiag||[]).slice()); if(state._runError) list=list.concat([{severity:'error',line:1,col:1,end:2,message:state._runError}]);
 const errs=list.filter(function(d){return d.severity==='error';});
 const warns=list.filter(function(d){return d.severity!=='error';});
 if(cnt){ cnt.innerHTML=errs.length?'<span class="sb-err">&#10008; '+errs.length+'</span>':'';
   cnt.innerHTML+=(errs.length&&warns.length?'  ':'')+(warns.length?'<span class="sb-warn">&#9888; '+warns.length+'</span>':'');
   if(!errs.length&&!warns.length) cnt.textContent='0 problems'; }
 const pill=document.getElementById('probPill');
 if(pill){ const tot=errs.length+warns.length;
  pill.innerHTML=tot?((errs.length?'<span class="pp-err">\u26a0 '+errs.length+'</span>':'')+(warns.length?'<span class="pp-warn">\u26a0 '+warns.length+'</span>':'')):'<span class="pp-ok">\u2713</span>';
  pill.title=errs.length+' error(s), '+warns.length+' warning(s) \u2014 Highlight: All Problems';
  pill.setAttribute('data-tip', errs.length+' error(s), '+warns.length+' warning(s)');
  pill.classList.toggle('hidden', !state.active);
 }
 if(!list.length){ p.textContent='No problems'; return; }
 p.innerHTML='<div class="prob-file">'+esc(state.active||'')+' <span>'+list.length+' problem'+(list.length===1?'':'s')+'</span></div><div class="prob-rows"></div>'; const rowsHost=p.querySelector('.prob-rows');
 let h='';
 list.slice().sort(function(a,b){return a.line-b.line||a.col-b.col;}).forEach(function(d){
  const ic=d.severity==='error'?'&#10008;':'&#9888;';
  const cls=d.severity==='error'?'prob-err':'prob-warn';
  const loc=(state.active||'')+':'+d.line+':'+d.col;
  h+='<div class="prob-row '+cls+'" data-line="'+d.line+'" data-col="'+d.col+'"><span class="prob-ic">'+ic+'</span><span class="prob-msg">'+esc(d.message||'')+'</span><span class="prob-loc">'+esc(loc)+'</span></div>';
 });
 rowsHost.innerHTML=h;
 p.querySelectorAll('.prob-row').forEach(function(r){
  r.onclick=function(){ gotoDiagLine(+r.dataset.line,+r.dataset.col); };
 });
}
function gotoDiagLine(line,col){
 const src=editor.value; const lines=src.split('\n');
 let off=0; for(let k=0;k<Math.min(line-1,lines.length);k++) off+=lines[k].length+1;
 off+=Math.max(0,(col||1)-1);
 editor.focus(); editor.setSelectionRange(off,Math.min(src.length,off+Math.max(1,1)));
 // scroll so the target line is visible
 const lh=21; editor.scrollTop=Math.max(0,(line-3)*lh); syncScroll();
}
function scheduleCheck(){
 if(__diagTimer) clearTimeout(__diagTimer);
 const path=state.active; if(!path||isImagePath(path)) return;
 __diagTimer=setTimeout(function(){ runCheck(path); }, 350);
}
async function runCheck(path){
 if(!path||path!==state.active) return;
 const src=editor.value; const seq=++__diagSeq;
 try{
  const j=await apiPost('/api/check',{source:src,filename:path});
  if(seq!==__diagSeq||path!==state.active) return;
  __diags=j.diagnostics||[];
  state._diagByFile=state._diagByFile||{}; state._diagByFile[path]=__diags;
  if(state.active===path){ highlight(); }
  renderProblemsPane();
 }catch(e){ /* keep last squiggles */ }
}


// ---- auto-close pairs, Enter expansion, auto-indent ----
const PAIRS={'{':'}','(' :')','[':']','"':'"',"'":"'"};
function _caretLineStart(v,pos){ const b=v.slice(0,pos); return b.lastIndexOf('\n')+1; }
function _indentOf(line){ const m=line.match(/^[ \t]*/); return m?m[0]:''; }
function autoIndentOnEnter(v, st, en, unit){
 unit=unit||'    ';
 if(st>en){ const t=st; st=en; en=t; }
 const ls=_caretLineStart(v,st);
 const nl=v.indexOf('\n',st);
 const le=nl<0?v.length:nl;
 const line=v.slice(ls,le);
 const before=v.slice(ls,st);
 const after=v.slice(st,le);
 const ind=_indentOf(line);
 const trimmed=before.trim();
 let ins, caret;
 if(trimmed.endsWith('{') && after.trimStart().startsWith('}')){
   // "{ | }" -> expand to three lines, middle line indented one level
   ins='\n'+ind+unit+'\n'+ind;
   caret=1+ind.length+unit.length;
 } else if(trimmed.endsWith('{') || trimmed.endsWith('(') || trimmed.endsWith('[')){
   // after an opener: one more indent level
   ins='\n'+ind+unit;
   caret=ins.length;
 } else if(trimmed==='' && after.trimStart().startsWith('}')){
   // empty line before a closing brace: move the brace line one level out
   const ded=ind.replace(/( {4}|\t)$/,'');
   ins='\n'+ded;
   caret=ins.length;
 } else if(trimmed==='}'){
   // after a line that only closes a block: dedent one level
   const ded=ind.replace(/( {4}|\t)$/,'');
   ins='\n'+ded;
   caret=ins.length;
 } else {
   // normal line: keep the same indent
   ins='\n'+ind;
   caret=ins.length;
 }
 return {value:v.slice(0,st)+ins+v.slice(en), caret:st+caret};
}
editor.addEventListener('keydown', function(e){
 if(typeof completionHandleKey==='function' && completionHandleKey(e)) return;
 if(e.key!=='Enter' || e.isComposing || e.ctrlKey || e.metaKey || e.altKey) return;
 e.preventDefault();
 const r=autoIndentOnEnter(editor.value, editor.selectionStart, editor.selectionEnd);
 editor.value=r.value;
 editor.selectionStart=editor.selectionEnd=r.caret;
 editor.dispatchEvent(new Event('input',{bubbles:true}));
});
editor.addEventListener('beforeinput', function(e){
 if(e.inputType!=='insertText') return;
 const v=editor.value, st=editor.selectionStart, en=editor.selectionEnd;
 if(st!==en) return; // selection replace: let default happen
 const ch=e.data||'';
 if(e.inputType==='insertText'){
   // typing a closer over the auto-inserted closer: step over it
   if((ch==='}'||ch===')'||ch===']') && v[st]===ch){
     e.preventDefault(); editor.selectionStart=editor.selectionEnd=st+1; return;
   }
   if((ch==='"'||ch==="'") && v[st]===ch){
     e.preventDefault(); editor.selectionStart=editor.selectionEnd=st+1; return;
   }
   const close=PAIRS[ch]; if(!close) return;
   // don't auto-close in comments / strings: crude check - skip if inside a // comment on this line
   const ls=_caretLineStart(v,st); const lineBefore=v.slice(ls,st);
   if(lineBefore.indexOf('//')>=0) return;
   e.preventDefault();
   editor.value=v.slice(0,st)+ch+close+v.slice(st);
   editor.selectionStart=editor.selectionEnd=st+1;
   editor.dispatchEvent(new Event('input',{bubbles:true}));
 }
});
// auto-format: reindent whole file, brace on same line (Java style in the request example)
function formatNova(source, unit = "    ") {
  const eol = source.includes("\r\n") ? "\r\n" : "\n";
  let depth = 0;
  let inComment = false;

  return source.split(/\r?\n/).map(raw => {
    const line = raw.trim();
    // A line starting with } goes one level back
    const level = Math.max(0, depth - (line.startsWith("}") ? 1 : 0));
    const result = inComment ? raw : line ? unit.repeat(level) + line : "";

    // Count braces, ignoring those inside strings and comments
    let quote = "";
    for (let i = 0; i < line.length; i++) {
      const c = line[i], next = line[i + 1];
      if (inComment) {
        if (c === "*" && next === "/") { inComment = false; i++; }
      } else if (quote) {
        if (c === "\\") i++;
        else if (c === quote) quote = "";
      } else if (c === "/" && next === "/") break;
      else if (c === "/" && next === "*") { inComment = true; i++; }
      else if (c === '"' || c === "'") quote = c;
      else if (c === "{") depth++;
      else if (c === "}") depth = Math.max(0, depth - 1);
    }
    return result;
  }).join(eol);
}
function formatCode(src){
 const lines=String(src||'').split('\n');
 const out=[]; let indent=0;
 const IND='    ';
 let inBlockComment=false;
 function stripSC(t){ return t.replace(/"(\\.|[^"\\])*"/g,'""').replace(/'(\\.|[^'\\])*'/g,"''").split('//')[0]; }
 function braceDelta(code){ let d=0; for(const c of code){ if(c==='{')d++; else if(c==='}')d--; } return d; }
 for(let raw of lines){
   let line=raw.trim();
   if(inBlockComment){ out.push(IND.repeat(Math.max(0,indent))+line); if(line.indexOf('*/')>=0) inBlockComment=false; continue; }
   if(line===''){ out.push(''); continue; }
   if(line.startsWith('/*')&&!line.includes('*/')){ out.push(IND.repeat(Math.max(0,indent))+line); inBlockComment=true; continue; }
   const code=stripSC(line);
   let leadClose=0;
   for(let k=0;k<code.length;k++){ const c=code[k]; if(c==='}') leadClose++; else if(c===' '||c==='\t') continue; else break; }
   const cur=Math.max(0, indent-leadClose);
   // "} else {"/"} catch"/"} finally" attach to previous line
   if(out.length && /^(else|catch|finally)\b/.test(line) && out[out.length-1].trimEnd().endsWith('}')){
     const head=line.split('{')[0].trim();
     out[out.length-1]=out[out.length-1].trimEnd()+' '+head+(line.includes('{')?' {':'');
     indent=Math.max(0, indent+braceDelta(code)); continue;
   }
   out.push(IND.repeat(cur)+line);
   indent=Math.max(0, indent+braceDelta(code));
 }
 return out.join('\n');
}
function applyFormat(){
 const v=editor.value; const st=editor.selectionStart;
 const f=formatCode(v); if(f===v) return;
 editor.value=f; if(state.active) state.contents[state.active]=f;
 // restore caret roughly by line/col
 const lines=v.slice(0,st).split('\n'); const ln=lines.length-1, col=lines[ln].length;
 const fl=f.split('\n'); let off=0; for(let k=0;k<Math.min(ln,fl.length-1);k++) off+=fl[k].length+1;
 off+=Math.min(col, fl[Math.min(ln,fl.length-1)]?fl[Math.min(ln,fl.length-1)].length:0);
 editor.selectionStart=editor.selectionEnd=Math.min(f.length,off);
 editor.dispatchEvent(new Event('input',{bubbles:true}));
}


// ---- diagnostic hover popup + quick fixes (IDEA-style) ----
let __hoverEl=null, __hoverTimer=null, __hoverDiag=null, __hoverPos=null;
function ensureHover(){
 let el=document.getElementById('novaDiagHover');
 if(el) return el;
 el=document.createElement('div'); el.id='novaDiagHover'; el.className='diag-hover hidden';
 document.body.appendChild(el);
 el.addEventListener('mouseenter',function(){ if(__hoverTimer){clearTimeout(__hoverTimer); __hoverTimer=null;} });
 el.addEventListener('mouseleave', hideDiagHover);
 return el;
}
function _charWidth(){
 // measure real char width from a squiggle span if present, else from highlight code
 const sq=document.querySelector('#highlight .sq-err, #highlight .sq-warn');
 if(sq && sq.textContent){ const r=sq.getBoundingClientRect(); if(r.width>0) return r.width/sq.textContent.length; }
 const cs=getComputedStyle(hlPre.querySelector('code')||hlPre);
 const m=document.createElement('span'); m.textContent='MMMMMMMMMM'; m.style.cssText='font-family:'+cs.fontFamily+';font-size:'+cs.fontSize+';visibility:hidden;position:absolute;';
 document.body.appendChild(m); const w=m.getBoundingClientRect().width/10; m.remove();
 return w>0?w:8.06;
}
function diagAt(clientX, clientY){
 // mouse lands on the TEXTAREA (it overlays the highlight layer) - map via textarea geometry.
 // Textarea & highlight share padding/scroll (syncScroll), so compute line/col from textarea rect.
 const wr=editor.getBoundingClientRect(); if(!wr) return null;
 const cs=getComputedStyle(editor);
 const padL=parseFloat(cs.paddingLeft)||6, padT=parseFloat(cs.paddingTop)||12;
 const lh=parseFloat(cs.lineHeight)||21;
 const chW=_charWidth();
 const x=clientX-wr.left+editor.scrollLeft-padL;
 const y=clientY-wr.top+editor.scrollTop-padT;
 const line=Math.floor(y/lh)+1;
 const col=Math.floor(x/chW)+1;
 if(line<1||col<1) return null;
 const hit=(__diags||[]).filter(function(d){ return d.line===line && col>=(d.col||1) && col<(d.end||(d.col||1)+1); });
 return hit.length?hit[0]:null;
}
function quickFixesFor(d){
 const fixes=[]; const msg=d.message||'';
 const src=editor.value; const lines=src.split('\n');
 const li=Math.min(Math.max(d.line-1,0),lines.length-1);
 const lineText=lines[li]||'';
 const tok=lineText.slice((d.col||1)-1, Math.max((d.col||1), (d.end||(d.col||1)+1)-1))||'';
 const off0=src.split('\n').slice(0,li).reduce(function(a,l){return a+l.length+1;},0)+((d.col||1)-1);
 const off1=off0+tok.length;
 function replaceTok(text){
   return function(){ editor.focus(); editor.value=src.slice(0,off0)+text+src.slice(off1); editor.selectionStart=editor.selectionEnd=off0+text.length; state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover(); };
 }
 if(/is already defined/.test(msg)&&/^Method /.test(msg)){
   fixes.push({label:'Remove duplicate method', apply:function(){
     const ls=lineText; const lineStart=off0-(d.col-1);
     let end=src.indexOf('\n',lineStart); if(end<0) end=src.length; else end=end+1;
     editor.focus(); editor.value=src.slice(0,lineStart)+src.slice(end);
     state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
   }});
 }
 if(/never used/.test(msg)&&tok){
   if(/Field /.test(msg)) fixes.push({label:'Remove unused field', apply:function(){
     const lineStart=off0-(d.col-1); let end=src.indexOf('\n',lineStart); if(end<0) end=src.length; else end=end+1;
     editor.focus(); editor.value=src.slice(0,lineStart)+src.slice(end);
     state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
   }});
   else if(/Local variable|Parameter/.test(msg)) fixes.push({label:'Remove declaration', apply:function(){
     const lineStart=off0-(d.col-1); let end=src.indexOf('\n',lineStart); if(end<0) end=src.length; else end=end+1;
     editor.focus(); editor.value=src.slice(0,lineStart)+src.slice(end);
     state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
   }});
 }
 if(/Unreachable code/.test(msg)){
   fixes.push({label:'Remove unreachable statement', apply:function(){
     const ls=off0-(d.col-1); let end=src.indexOf('\n',ls); if(end<0) end=src.length; else end=end+1;
     editor.focus(); editor.value=src.slice(0,ls)+src.slice(end);
     state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
   }});
 }
 if(/expected ';'/.test(msg)){
   fixes.push({label:"Add ';' at end of line", apply:function(){
     const le=off0-(d.col-1)+lineText.length;
     editor.focus(); editor.value=src.slice(0,le)+';'+src.slice(le);
     state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
   }});
 }
 if(/unexpected token ';' in expression/.test(msg)){
   fixes.push({label:"Remove stray ';' and insert default value", apply:function(){
     editor.focus(); editor.value=src.slice(0,off0)+'null'+src.slice(off0+1);
     state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
   }});
 }
 if(/Unresolved reference/.test(msg)){
   const cands=(d.candidates||[]);
   cands.forEach(function(rel){
     const base=rel.split('/').pop().replace(/\.nova$/,'');
     const curDir=(state.active||'').includes('/')?(state.active||'').split('/').slice(0,-1).join('/')+'/':'';
     let relPath=rel;
     if(curDir && rel.startsWith(curDir)) relPath=rel.slice(curDir.length);
     fixes.push({label:'Import \''+base+'\' from "'+relPath+'"', apply:function(){
       const imp='import "'+relPath+'" as '+base+';\n';
       editor.focus(); editor.value=imp+src;
       state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
     }});
   });
   if(!cands.length) fixes.push({label:'No file defines \''+(d.ref||tok)+'\' — create it in Project', apply:function(){ hideDiagHover(); }});
 }
 if(/expected '\}'/.test(msg)||/unterminated block/.test(msg)){
   fixes.push({label:'Add closing brace', apply:function(){
     editor.focus(); editor.value=src.replace(/\s+$/,'')+'\n}\n';
     state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
   }});
 }
 if(/unterminated string/.test(msg)){
   fixes.push({label:'Close string here', apply:function(){
     const le=off0-(d.col-1)+lineText.length;
     editor.focus(); editor.value=src.slice(0,le)+'"'+src.slice(le);
     state.contents[state.active]=editor.value; editor.dispatchEvent(new Event('input',{bubbles:true})); hideDiagHover();
   }});
 }
 if(tok && /^[A-Za-z_]/.test(tok)){
   fixes.push({label:'Rename to new name...', apply:function(){
     hideDiagHover(); editor.focus();
     editor.setSelectionRange(off0,off1);
   }});
 }
 return fixes;
}
function showDiagHover(d, x, y){
 const el=ensureHover(); __hoverDiag=d;
 const sev=d.severity==='error'?'Error':'Warning';
 const tok=((editor.value.split('\n')[d.line-1]||'').slice((d.col||1)-1, Math.max((d.col||1),(d.end||(d.col||1)+1)-1))||'');
 let h='<div class="dh-head"><span class="dh-sev '+(d.severity==='error'?'dh-err':'dh-warn')+'">'+sev+'</span><span class="dh-msg">'+esc(d.message||'')+'</span>'+(tok?'<span class="dh-tok">'+esc(tok)+'</span>':'')+'</div>';
 const fixes=quickFixesFor(d);
 if(fixes.length){
   h+='<div class="dh-fixes">';
   fixes.forEach(function(f,i){ h+='<button type="button" class="dh-fix" data-fix="'+i+'">'+esc(f.label)+'<span class="dh-key">Alt+Enter</span></button>'; });
   h+='</div>';
 }
 el.innerHTML=h;
 el.querySelectorAll('.dh-fix').forEach(function(b){
   b.onclick=function(){ const f=fixes[+b.dataset.fix]; if(f) f.apply(); };
 });
 el.classList.remove('hidden');
 const pad=8, W=el.offsetWidth, H=el.offsetHeight;
 let left=Math.max(6,Math.min(window.innerWidth-W-6, x));
 let top=y+14; if(top+H>window.innerHeight-6) top=y-H-14; if(top<6) top=6;
 el.style.left=left+'px'; el.style.top=top+'px';
}
function hideDiagHover(){
 const el=document.getElementById('novaDiagHover');
 if(el) el.classList.add('hidden');
 __hoverDiag=null;
 if(__hoverTimer){clearTimeout(__hoverTimer); __hoverTimer=null;}
}
function _hoverMove(e){
 if(e.target===ensureHover()) return;
 const d=diagAt(e.clientX, e.clientY);
 if(!d){ if(__hoverDiag) hideDiagHover(); return; }
 if(__hoverDiag===d) return;
 if(__hoverTimer){clearTimeout(__hoverTimer);}
 const x=e.clientX, y=e.clientY;
 __hoverTimer=setTimeout(function(){ showDiagHover(d,x,y); }, 350);
}
editor.addEventListener('mousemove', _hoverMove, true);
hlPre.addEventListener('mousemove', _hoverMove, true);
hlPre.addEventListener('mouseleave', hideDiagHover);
editor.addEventListener('mouseleave', function(){ /* popup has own mouseleave */ });
editor.addEventListener('scroll', hideDiagHover, true);
editor.addEventListener('mousedown', hideDiagHover, true);
(function initProbPill(){
 const pill=document.getElementById('probPill'); if(!pill||pill.dataset.bound) return; pill.dataset.bound='1';
 pill.addEventListener('click', function(e){
   e.stopPropagation();
   setBottomVisible(true); showTab('problems');
   const first=(__diags||[]).slice().sort(function(a,b){return a.line-b.line||a.col-b.col;})[0];
   if(first) gotoDiagLine(first.line, first.col);
 });
 pill.addEventListener('mouseenter', function(){
   const errs=(__diags||[]).filter(function(d){return d.severity==='error';}).length;
   const warns=(__diags||[]).filter(function(d){return d.severity!=='error';}).length;
   pill.setAttribute('data-tip', errs+' error(s), '+warns+' warning(s)');
 });
})();


function syncScroll(){hlPre.scrollTop=editor.scrollTop;hlPre.scrollLeft=editor.scrollLeft;linesEl.scrollTop=editor.scrollTop;}
function renderLineNumbers(){
 const count=editor.value.split('\n').length;
 const name=curName(); const bps=(name&&state.bps[name])||[];
 let cur=-1;
 if(state.debug.on&&state.debug.line) cur=state.debug.line;
 let h=''; for(let k=1;k<=count;k++){const cls=['ln',bps.includes(k)?'bp':'',k===cur?'cur':''].join(' '); h+='<div class="'+cls+'" data-line="'+k+'"><span class="gdot"></span><span>'+k+'</span></div>';}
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
 const root={name:state.projectName||'nova-project',dirs:{},files:[]};
 (state.projectDirs||[]).forEach(function(dp){ let node=root; dp.split('/').forEach(function(d){ if(!d)return; if(!node.dirs[d])node.dirs[d]={name:d,dirs:{},files:[]}; node=node.dirs[d]; }); });
 files.forEach(f=>{const parts=f.split('/'); let node=root;
  for(let i=0;i<parts.length-1;i++){const d=parts[i]; if(!node.dirs[d])node.dirs[d]={name:d,dirs:{},files:[]}; node=node.dirs[d];}
  node.files.push({name:parts[parts.length-1],path:f});});
 return root;
}
function syncProjectChip(){ var n=document.querySelector('.proj-name'); if(n)n.textContent=state.projectName||'nova-project'; var cp=document.getElementById('pmCurPath'); if(cp)cp.textContent=state.projectRoot||''; var pp=document.getElementById('pmPath'); if(pp)pp.textContent=state.projectRoot||''; var cn=document.getElementById('pmCurName'); if(cn)cn.textContent=state.projectName||'nova-project'; }
function showEmptyProject(){ var t=document.getElementById('projectTree'); if(t&&state.files.length===0){ t.innerHTML="<div class='tree-empty'>This project folder is empty.<br><button type='button' class='git-btn' id='btnEmptyNew'>New File</button></div>"; var b=document.getElementById('btnEmptyNew'); if(b)b.onclick=function(){ var nb=document.getElementById('btnNew'); if(nb)nb.click(); }; } }
function renderNode(node,parentPath,depth){
 const frag=document.createDocumentFragment();
 Object.keys(node.dirs).sort().forEach(d=>{
  const full=parentPath?parentPath+'/'+d:d;
  const li=document.createElement('div'); li.className='dir row tree-row'; li.dataset.path=''; li.dataset.dir=full;
  li.innerHTML='<span class="chev-ic ms-sym">expand_more</span>'+novaIcon('folder')+'<span class="tree-name">'+d+'</span>';
  const sub=document.createElement('ol'); sub.className='tree-kids'; sub.style.display='none';
  li.onclick=(e)=>{e.stopPropagation(); const open=sub.style.display!=='none'; sub.style.display=open?'none':'block'; li.classList.toggle('open',!open); const ic=li.querySelector('.ic .ms-sym'); if(ic)ic.textContent=!open?'folder_open':'folder';};
  frag.appendChild(li); frag.appendChild(sub); sub.appendChild(renderNode(node.dirs[d],full,depth+1));
 });
 node.files.slice().sort((a,b)=>a.name.localeCompare(b.name)).forEach(f=>{
  const li=document.createElement('div'); li.className='row tree-row '+(f.path.endsWith('.nova')?'file-nova':'file-other'); li.dataset.path=f.path;
  li.innerHTML='<span class="tree-indent"></span>'+novaIcon(iconForFile(f.path))+'<span class="tree-name">'+f.name+'</span>';
  if(f.path===state.active)li.classList.add('selected');
  li.onclick=()=>openFile(f.path);
  frag.appendChild(li);
 });
 return frag;
}
function renderProject(){
 const tree=$('#projectTree'); tree.innerHTML='';
 const root=buildTree(state.files);
 const head=document.createElement('div'); head.className='dir row tree-row tree-root opened'; head.id='treeRoot';
 head.innerHTML='<span class="chev-ic ms-sym">expand_more</span>'+novaIcon('folderOpen')+'<span class="tree-name">'+(state.projectName||'nova-project')+'</span><span class="tree-rootpath">'+(state.projectRoot||'')+'</span>';
 const kids=document.createElement('ol'); kids.className='tree-kids'; kids.style.display='block';
 kids.appendChild(renderNode(root,''));
 head.onclick=(e)=>{e.stopPropagation(); const open=kids.style.display!=='none'; kids.style.display=open?'none':'block'; head.classList.toggle('open',!open); head.classList.toggle('opened',open); const ic=head.querySelector('.ic .ms-sym'); if(ic)ic.textContent=!open?'folder':'folder_open';};
 tree.appendChild(head); tree.appendChild(kids);
 if(state.files.length===0) showEmptyProject();
 renderStructure();
}
// ---- dead-project unload (IDEA-style: project folder gone -> unload) ----
let __projPollTimer=null; let __projGone=false;
async function checkProjectAlive(){
 try{
  const r=await fetch('/api/project/status'); const j=await r.json();
  if(j && j.exists===false && !__projGone){
   __projGone=true;
   logOut('Project folder missing, unloading: '+(j.root||state.projectRoot||''));
   let res=null; try{ res=await (await fetch('/api/project/unload',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json(); }catch(e){}
   state.tabs=[]; state.contents={}; state.savedContents={}; state.active=null; editor.value=''; if(typeof hideImagePreview==='function')hideImagePreview();
   if(res&&res.root){ state.files=res.files||[]; state.projectDirs=res.dirs||[]; state.projectRoot=res.root; state.projectName=res.name||''; }
   syncProjectChip(); renderTabs(); highlight(); renderCrumbs();
   await loadFiles();
   logOut('Unloaded missing project. Now showing '+(state.projectName||'nova-project')+' ('+state.projectRoot+')');
  }
 }catch(e){}
}
function startProjectPoll(){ if(__projPollTimer) return; __projPollTimer=setInterval(checkProjectAlive,2500); }
async function loadFiles(){
 try{const r=await fetch('/api/files'); const j=await r.json(); state.files=j.files||[]; state.projectDirs=j.dirs||[]; if(j.root)state.projectRoot=j.root; if(j.name)state.projectName=j.name; syncProjectChip(); renderProject();
  if(state.files.length===0){ if(!window.__projPollStarted){window.__projPollStarted=true; startProjectPoll();} state.tabs=[]; state.active=null; editor.value=''; if(typeof hideImagePreview==='function')hideImagePreview(); highlight(); renderTabs(); renderCrumbs(); logOut('Opened empty project: '+(state.projectRoot||'')+' (0 files). Use the New File button, or paste code and press Ctrl+S to save.'); return; }
  if(!window.__projPollStarted){window.__projPollStarted=true; startProjectPoll();} checkProjectAlive();
  const first=state.files.find(f=>f.endsWith('hello.nova'))||state.files.find(f=>f.endsWith('.nova'))||state.files[0];
  if(first) openFile(first);
 }catch(e){logOut('Backend not reachable. Start: python backend/server.py 8791  then open http://127.0.0.1:8791/');}
}
async function openProjectFolder(path){
 var res=null;
 try{ res=await (await fetch('/api/project/open',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({path:path})})).json(); }catch(e){ logOut('Could not open folder: '+e.message); return false; }
 if(!res||res.ok===false){ logOut('Could not open folder: '+((res&&res.error)||'unknown error')); return false; }
 state.files=res.files||[]; state.projectDirs=res.dirs||[]; state.projectRoot=res.root||path; state.projectName=res.name||''; state.tabs=[]; state.contents={}; state.savedContents={}; state.active=null; syncProjectChip(); renderTabs(); await loadFiles(); logOut('Opened project '+(res.name||'')+' ('+state.files.length+' files)'); try{refreshGit();}catch(e){} return true;
}

// ---- image preview ----
const IMG_EXTS=['png','jpg','jpeg','gif','webp','svg','ico','bmp','avif'];
function isImagePath(p){ const e=(p.split('.').pop()||'').toLowerCase(); return IMG_EXTS.includes(e); }
function showImagePreview(path){
  const wrap=document.getElementById('imagePreview'); const ew=document.getElementById('editorWrap');
  if(!wrap) return false;
  wrap.classList.remove('hidden'); delete wrap.dataset.render; if(ew) ew.style.display='none';
  const img=document.getElementById('ipImg'); const name=document.getElementById('ipName'); const meta=document.getElementById('ipMeta'); const pct=document.getElementById('ipPct');
  if(name) name.textContent=path.split('/').pop();
  const url='/api/image?path='+encodeURIComponent(path);
  let zm=1.0, fit=true;
  function applyZoom(){
    if(!img) return;
    if(fit){ img.style.width=''; img.style.height=''; img.style.maxWidth='100%'; img.style.maxHeight='100%'; }
    else { img.style.maxWidth='none'; img.style.maxHeight='none'; if(img.naturalWidth){ img.style.width=Math.round(img.naturalWidth*zm)+'px'; img.style.height='auto'; } }
    if(pct) pct.textContent=fit?'fit':Math.round(zm*100)+'%';
  }
  if(img){
    img.onload=function(){
      if(meta) meta.textContent=path+'  -  '+img.naturalWidth+' x '+img.naturalHeight+' px';
      img.classList.toggle('pixelated', img.naturalWidth>0 && img.naturalWidth<=256);
      applyZoom();
    };
    img.onerror=function(){ if(meta) meta.textContent='Could not load image: '+path; };
    img.src=url+'&t='+(Date.now());
  }
  const zi=document.getElementById('ipZoomIn'), zo=document.getElementById('ipZoomOut'), bt=document.getElementById('ipFit'), ba=document.getElementById('ipActual');
  if(zi&&!zi.dataset.bound){ zi.dataset.bound='1'; zi.onclick=function(){ fit=false; zm=Math.min(8,zm*1.25); applyZoom(); }; }
  if(zo&&!zo.dataset.bound){ zo.dataset.bound='1'; zo.onclick=function(){ fit=false; zm=Math.max(0.1,zm/1.25); applyZoom(); }; }
  if(bt&&!bt.dataset.bound){ bt.dataset.bound='1'; bt.onclick=function(){ fit=true; applyZoom(); }; }
  if(ba&&!ba.dataset.bound){ ba.dataset.bound='1'; ba.onclick=function(){ fit=false; zm=1.0; applyZoom(); }; }
  if(img&&img.complete&&img.naturalWidth) applyZoom();
  return true;
}
function hideImagePreview(){
  const wrap=document.getElementById('imagePreview'); const ew=document.getElementById('editorWrap');
  if(wrap){ wrap.classList.add('hidden'); delete wrap.dataset.render; } if(ew) ew.style.display='';
}
function showRenderPreview(r){
  if(!r||!r.dataUrl) return false;
  const wrap=document.getElementById('imagePreview'); const ew=document.getElementById('editorWrap');
  if(!wrap) return false;
  wrap.dataset.render='1';
  wrap.classList.remove('hidden'); if(ew) ew.style.display='none';
  const img=document.getElementById('ipImg'); const name=document.getElementById('ipName'); const meta=document.getElementById('ipMeta'); const pct=document.getElementById('ipPct');
  if(name) name.textContent='Render \u2014 '+(r.width||'?')+' \u00d7 '+(r.height||'?');
  if(meta) meta.textContent='Render output  -  '+(r.width||'?')+' x '+(r.height||'?')+' px';
  if(pct) pct.textContent='fit';
  if(img){ img.classList.remove('pixelated'); img.style.width=''; img.style.height=''; img.style.maxWidth='100%'; img.style.maxHeight='100%'; img.onload=null; img.onerror=null; img.src=r.dataUrl; }
  return true;
}
(function(){ var c=document.getElementById('ipClose'); if(c) c.onclick=function(){ hideImagePreview(); }; })();
// ---- tabs / editor ----
function openFile(path){
 if(!path) return;
 if(state.active&&state.active!==path&&state.contents[state.active]!==undefined&&!isImagePath(state.active)) state.contents[state.active]=editor.value;
 if(!state.tabs.includes(path)) state.tabs.push(path);
 state.active=path; renderTabs(); renderProjectSelection(); /*rpcPushOnFile*/ try{if(typeof rpcPush==='function')setTimeout(rpcPush,250);}catch(e){}
 __diags=[]; if(state._diagByFile) delete state._diagByFile[path]; renderProblemsPane();
 if(isImagePath(path)){ showImagePreview(path); renderStructure(); renderCrumbs(); return; }
 hideImagePreview();
 if(path in state.contents){editor.value=state.contents[path]; highlight(); scheduleCheck(); return renderStructure();}
 fetch('/api/file?path='+encodeURIComponent(path)).then(r=>r.json()).then(j=>{
  state.contents[path]=j.content||''; (state.savedContents=state.savedContents||{})[path]=state.contents[path]; editor.value=state.contents[path]; highlight(); renderStructure(); renderCrumbs(); scheduleCheck();
 }).catch(e=>{editor.value='// could not load '+path; highlight();});
}
function renderProjectSelection(){ $$('#projectTree div').forEach(d=>d.classList.toggle('selected',d.dataset.path===state.active)); }
function renderTabs(){
 const bar=$('#editorTabs'); bar.innerHTML='';
 const names=(state.tabs||[]).slice();
 if(state.active&&!names.includes(state.active)) names.push(state.active);
 names.forEach(p=>{
  const t=document.createElement('div'); t.className='tab'+(p===state.active?' active':''); t.dataset.path=p;
  const dirty=!isImagePath(p)&&state.contents[p]!==undefined&&state.contents[p]!==editor.value&&p===state.active;
  t.innerHTML=novaIcon(iconForFile(p))+'<span>'+(p.split('/').pop())+'</span>'+(dirty?'<span class="dirty-dot">●</span>':'');
  const x=document.createElement('span'); x.className='close'; x.textContent='×'; x.dataset.tip='Close';
  x.onclick=(e)=>{e.stopPropagation(); if(typeof closeTabWithPrompt==='function')closeTabWithPrompt(p); else closeTab(p);};
  t.appendChild(x);
  const _dl=(state._diagByFile&&state._diagByFile[p])||[];
  if(_dl.length){ const _bd=document.createElement('span'); _bd.className='tab-prob'; _bd.innerHTML=badgeHTML(_dl); _bd.title=badgeTitle(_dl); t.appendChild(_bd); }
  t.onclick=(e)=>{ if(e.target===x) return; if(state.active!==p) openFile(p); };
  bar.appendChild(t);
 });
 if(!names.length){bar.innerHTML='<div class="tab">(no file open)</div>';}
}
function closeTab(p){ state.tabs=state.tabs.filter(x=>x!==p); if(state.active===p){state.active=state.tabs[state.tabs.length-1]||null; if(state.active)openFile(state.active); else {editor.value=''; if(typeof hideImagePreview==='function')hideImagePreview(); highlight();}} renderTabs(); }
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
function logOut(s){const o=$('#outputLog'); if(!o)return; s=String(s); if(o.getAttribute('data-last')===s)return; o.setAttribute('data-last',s); o.textContent+=(o.textContent?'\n':'')+s; var L=o.textContent.split('\n'); if(L.length>200)o.textContent=L.slice(L.length-200).join('\n');}
function showTab(name){ $$('#bottomTabs button').forEach(b=>b.classList.toggle('active',b.dataset.tab===name)); $$('.bt-pane').forEach(p=>p.classList.toggle('active',p.id==='tab-'+name)); }
$$('#bottomTabs button').forEach(b=>b.onclick=()=>showTab(b.dataset.tab));
function vmPayload(){return {options:state.vm.options,heap_mb:+state.vm.heap_mb,stack:+state.vm.stack,trace:state.vm.trace,strict:state.vm.strict,suspend:state.vm.suspend,port:state.vm.port,debugger:state.vm.debugger,breakpoints:state.bps};}
async function apiPost(path,body){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}); return r.json();}

// ---- Nova Console (bottom) ----
function conPrint(text, cls){
 const el=$('#consoleLog'); if(!el) return;
 const key=(cls||'c-out')+'|'+text;
 if(el.getAttribute('data-last')===key) return;
 el.setAttribute('data-last',key);
 const line=document.createElement('div'); line.className=cls||'c-out'; line.textContent=text;
 el.appendChild(line);
 while(el.children.length>500) el.removeChild(el.firstChild);
 el.scrollTop=el.scrollHeight;
}
function conCommand(cmd){ conPrint(cmd,'c-cmd'); }
function conEcho(src){ conPrint(src,'c-echo'); }
function conClear(){ const el=$('#consoleLog'); if(el){ el.innerHTML=''; el.scrollTop=0; } }
function restartConsoleClean(){
 const ba=document.getElementById('bottomArea'); let h=190;
 if(ba){ const r=ba.getBoundingClientRect(); if(r.height>40) h=Math.round(r.height); }
 conClear();
 if(ba){ ba.style.display='none'; }
 setBottomVisible(true); showTab('console');
 if(ba){ ba.style.display='flex'; ba.style.flex='0 0 '+h+'px'; ba.style.height=h+'px'; }
 const el=$('#consoleLog'); if(el) el.scrollTop=0;
}
function showConsole(){ setBottomVisible(true); showTab('console'); const inp=$('#consoleInput'); if(inp) inp.focus(); }
function conRunSource(source, filename, modeLabel){
 return apiPost('/api/run',{source:source,filename:filename}).then(j=>{
   if(j.output) conPrint(j.output.replace(/\s+$/,''),'c-out');
   if(j.error) conPrint('NovaError: '+j.error,'c-err');
   conPrint('Process finished with exit code '+(j.error?1:0),'c-done');
   { const ip=document.getElementById('imagePreview'); if(ip && ip.dataset.render==='1') hideImagePreview(); }
   return j;
 }).catch(e=>{ conPrint('Console backend error: '+e,'c-err'); });
}
async function runProgram(){
 const src=editor.value; const name=state.active||'main.nova';
 showTab('run'); const out=$('#runOutput'); out.textContent='Running '+name+' ...\n';
 const vm=vmPayload();
 restartConsoleClean();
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
  { const ip=document.getElementById('imagePreview'); if(ip && ip.dataset.render==='1') hideImagePreview(); }
  $('#sbReady').textContent=j.error?'Finished with errors':'Ready';
  updateProblems(j.error);
 }catch(e){out.textContent='Backend error: '+e; conPrint('Backend error: '+e,'c-err');}
 $('#btnRun').disabled=false;
}
async function startDebug(){
 const src=editor.value; const name=state.active||'main.nova';
 showTab('debug'); $('#debugToolbar').classList.remove('hidden');
 const vm=vmPayload();
 restartConsoleClean();
 conCommand('nova debug '+name+'  '+vm.options+' -Xmx'+vm.heap_mb+'m -agentlib:jdwp=transport=dt_socket,server=y,suspend='+(vm.suspend?'y':'n')+',address='+vm.port);
 conEcho(src);
 showConsole();
 $('#debugStatus').textContent='Launching VM '+vm.options+' heap='+vm.heap_mb+'MB port='+vm.port+' ...';
 conPrint('Connected to Nova VM (port '+vm.port+', heap '+vm.heap_mb+'MB, debugger '+vm.debugger+')','c-sys');
 state.debug.on=true;
 try{const j=await apiPost('/api/debug/start',{source:src,filename:name,vm:vm,breakpoints:state.bps});
  renderDebugOutput(j); applySnapshot(j.snapshot);
  { const ip=document.getElementById('imagePreview'); if(ip && ip.dataset.render==='1') hideImagePreview(); }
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
 if(window.__novaConsoleInit) return; window.__novaConsoleInit=true;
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
}

function updateProblems(err){
 // runtime errors from Run: merge into Problems pane (does not clobber live syntax diagnostics)
 if(err){ state._runError=err; } else { state._runError=null; }
 renderProblemsPane();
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
  { const ip=document.getElementById('imagePreview'); if(ip && ip.dataset.render==='1') hideImagePreview(); }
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
var _bs=document.getElementById('btnSettings'); if(_bs) _bs.onclick=openSettings;
$('#btnSettingsCancel').onclick=()=>$('#modalSettings').classList.add('hidden');
$('#btnSettingsOk').onclick=()=>{
 state.vm.options=$('#setVmOptions').value; state.vm.heap_mb=+$('#setVmHeap').value||512; state.vm.stack=+$('#setVmStack').value||256; state.vm.port=$('#setVmPort').value;
 state.vm.trace=$('#setVmTrace').checked; state.vm.strict=$('#setVmStrict').checked; state.vm.suspend=$('#setVmSuspend').checked; state.vm.debugger=$('#setVmDebugger').value;
 writeVmToUI(); readVmFromUI(); $('#modalSettings').classList.add('hidden'); logOut('VM settings applied: '+state.vm.options+' heap='+state.vm.heap_mb+'MB');
};

// ---- theme editor ----
function openThemeEditor(){
 const cur=state.customThemes[state.theme]||THEMES[state.theme]||THEMES.darcula;
 const fields=['bg','panel','fg','kw','str','num','com','cls','fn','accent','panel2','border','hover','selection','dim'];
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

// ---- code completion popup (Math members + built-in functions) ----
const NOVA_MATH_CONSTANTS=['PI','E','TAU','INF','NAN','SQRT2','SQRT1_2','LN2','LN10','LOG2E','LOG10E'];
const NOVA_MATH_FUNCTIONS=['min','max','abs','random','sin','cos','tan','asin','acos','atan','atan2','sinh','cosh','tanh','asinh','acosh','atanh','exp','expm1','log','ln','log2','log10','log1p','pow','sqrt','cbrt','fabs','floor','ceil','trunc','round','sign','hypot','dist','fmod','remainder','copysign','fma','degrees','radians','factorial','gcd','lcm','isqrt','comb','perm','isnan','isinf','isfinite','isclose','ldexp','clamp','lerp'];
const NOVA_BUILTINS=['print','println','len','str','toString','int','float','bool','type','input','readLine','range','clock','exit','assert','push','keys','values','delay','task','spawn','alo'];
const NOVA_RENDER_METHODS=['canvas','create','surface','use','color','clear','pixel','getPixel','rect','fillRect','roundRect','roundedRect','circle','ellipse','ring','line','polyline','polygon','triangle','arc','linearGradient','radialGradient','toWindow','save'];
const NOVA_RENDER_PROPS=['width','height','active'];
const NOVA_RENDER_MEMBERS=NOVA_RENDER_METHODS.concat(NOVA_RENDER_PROPS);
const NOVA_KEYWORDS=['fn','class','interface','extends','implements','public','private','protected','static','return','let','var','const','new','this','super','if','else','for','while','foreach','in','break','continue','switch','case','default','try','catch','finally','throw','import','as','true','false','null','void','int','float','double','long','bool','string','char','var'];
let __compItems=[],__compSel=0,__compCtx=null;
function ncEsc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function ensureCompletionPopup(){
 let el=document.getElementById('novaComplete');
 if(el) return el;
 el=document.createElement('div'); el.id='novaComplete'; el.className='nova-complete hidden'; el.setAttribute('role','listbox');
 document.body.appendChild(el);
 el.addEventListener('mousedown',function(e){ e.preventDefault(); });
 el.addEventListener('click',function(e){ const it=e.target.closest('.nc-item'); if(!it) return; const i=parseInt(it.getAttribute('data-i'),10); if(!isNaN(i)&&__compItems[i]) acceptCompletion(__compItems[i]); });
 el.addEventListener('mouseover',function(e){ const it=e.target.closest('.nc-item'); if(!it) return; const i=parseInt(it.getAttribute('data-i'),10); if(!isNaN(i)&&i!==__compSel){ __compSel=i; markCompletionSel(); } });
 return el;
}
function completionIcon(kind){ return kind==='constant'?'◆':kind==='keyword'?'◇':kind==='object'?'◈':'▷'; }
function renderCompletionPopup(){
 const el=ensureCompletionPopup();
 el.innerHTML=__compItems.map(function(it,i){
   const ic=completionIcon(it.kind);
   return '<div class="nc-item'+(i===__compSel?' sel':'')+'" data-i="'+i+'"><span class="nc-ic '+it.kind+'">'+ic+'</span><span class="nc-name">'+ncEsc(it.label)+'</span><span class="nc-detail">'+ncEsc(it.detail||'')+'</span></div>';
 }).join('');
}
function positionCompletionPopup(){
 const pop=ensureCompletionPopup();
 pop.classList.remove('hidden');
 const pos=editor.selectionStart||0;
 const before=editor.value.slice(0,pos);
 const lines=before.split('\n');
 const line=lines.length-1;
 let col=lines[lines.length-1].replace(/\t/g,'    ').length;
 const wr=editor.getBoundingClientRect();
 const cs=getComputedStyle(editor);
 const padL=parseFloat(cs.paddingLeft)||6, padT=parseFloat(cs.paddingTop)||12;
 const lh=parseFloat(cs.lineHeight)||21;
 const chW=(typeof _charWidth==='function')?_charWidth():8.06;
 let x=wr.left+padL+col*chW-editor.scrollLeft;
 let y=wr.top+padT+(line+1)*lh-editor.scrollTop+2;
 const pr=pop.getBoundingClientRect();
 if(x+pr.width>window.innerWidth-8) x=window.innerWidth-8-pr.width;
 if(y+pr.height>window.innerHeight-8) y=wr.top+padT+line*lh-editor.scrollTop-pr.height-2;
 pop.style.left=Math.max(8,x)+'px'; pop.style.top=Math.max(8,y)+'px';
}
function showCompletions(items){
 __compItems=items; __compSel=0;
 renderCompletionPopup(); positionCompletionPopup();
}
function markCompletionSel(){
 const el=document.getElementById('novaComplete'); if(!el) return;
 el.querySelectorAll('.nc-item').forEach(function(n,i){ n.classList.toggle('sel',i===__compSel); });
 const sel=el.querySelector('.nc-item.sel'); if(sel&&sel.scrollIntoView) sel.scrollIntoView({block:'nearest'});
}
function hideCompletions(){
 const el=document.getElementById('novaComplete'); if(el) el.classList.add('hidden');
 __compCtx=null; __compItems=[]; __compSel=0;
}
function updateCompletions(){
 const pos=editor.selectionStart||0;
 if(pos!==editor.selectionEnd){ hideCompletions(); return; }
 const before=editor.value.slice(0,pos);
 const lineStart=before.lastIndexOf('\n')+1;
 const lineText=before.slice(lineStart);
 if(lineText.indexOf('//')>=0){ hideCompletions(); return; }
 const lineStartText=editor.value.slice(lineStart, (editor.value.indexOf('\n',pos)<0?editor.value.length:editor.value.indexOf('\n',pos)));
 const allQuotes=(lineStartText.match(/(^|[^\\])"/g)||[]).length;
 if(allQuotes%2===1){ hideCompletions(); return; }
 const mMember=before.match(/\b(?:Math|math|Render|render)\.([A-Za-z_][A-Za-z0-9_]*)?$/);
 if(mMember){
   const q=mMember[1]||'';
   const ql=q.toLowerCase();
   const items=[];
   if(mMember[0][0].toLowerCase()==='r'){
     NOVA_RENDER_PROPS.forEach(function(n){ if(n.toLowerCase().indexOf(ql)===0) items.push({label:n,kind:'constant',detail:'Render.'+n,insertText:n}); });
     NOVA_RENDER_METHODS.forEach(function(n){ if(n.toLowerCase().indexOf(ql)===0) items.push({label:n,kind:'function',detail:'Render.'+n+'()',insertText:n}); });
   } else {
     NOVA_MATH_FUNCTIONS.forEach(function(n){ if(n.toLowerCase().indexOf(ql)===0) items.push({label:n,kind:'function',detail:'Math.'+n+'()',insertText:n}); });
     NOVA_MATH_CONSTANTS.forEach(function(n){ if(n.toLowerCase().indexOf(ql)===0) items.push({label:n,kind:'constant',detail:'Math.'+n,insertText:n}); });
   }
   items.sort(function(a,b){ return a.label.toLowerCase().localeCompare(b.label.toLowerCase()); });
   if(!items.length){ hideCompletions(); return; }
   __compCtx={kind:'member',start:pos-q.length,query:q};
   showCompletions(items);
   return;
 }
 const mId=before.match(/[A-Za-z_][A-Za-z0-9_]*$/);
 if(!mId){ hideCompletions(); return; }
 const q=mId[0], ql=q.toLowerCase();
 const items=[], seen={};
 function add(it){ const k=it.label+'|'+it.kind; if(seen[k])return; seen[k]=1; items.push(it); }
 const mathish=(ql==='math')||(ql.length>=3&&'math'.indexOf(ql)===0);
 const renderish=(ql==='render')||(ql.length>=3&&'render'.indexOf(ql)===0);
 if(mathish){
   add({label:'Math',kind:'object',detail:'math library',insertText:'Math.'});
   NOVA_MATH_FUNCTIONS.forEach(function(n){ add({label:n,kind:'function',detail:'Math.'+n+'()',insertText:n}); });
   NOVA_MATH_CONSTANTS.forEach(function(n){ add({label:n,kind:'constant',detail:'Math.'+n,insertText:'Math.'+n}); });
 } else if(renderish){
   add({label:'Render',kind:'object',detail:'2D render library',insertText:'Render.'});
   NOVA_RENDER_PROPS.forEach(function(n){ add({label:n,kind:'constant',detail:'Render.'+n,insertText:'Render.'+n}); });
   NOVA_RENDER_METHODS.forEach(function(n){ add({label:n,kind:'function',detail:'Render.'+n+'()',insertText:'Render.'+n}); });
 } else {
   NOVA_MATH_FUNCTIONS.forEach(function(n){ if(n.toLowerCase().indexOf(ql)===0) add({label:n,kind:'function',detail:'Math.'+n+'()',insertText:n}); });
   NOVA_RENDER_METHODS.forEach(function(n){ if(n.toLowerCase().indexOf(ql)===0) add({label:n,kind:'function',detail:'Render.'+n+'()',insertText:'Render.'+n}); });
   NOVA_BUILTINS.forEach(function(n){ if(n.toLowerCase().indexOf(ql)===0) add({label:n,kind:'builtin',detail:'built-in',insertText:n}); });
   NOVA_KEYWORDS.forEach(function(n){ if(n.toLowerCase().indexOf(ql)===0) add({label:n,kind:'keyword',detail:'keyword',insertText:n}); });
   if('math'.indexOf(ql)===0) add({label:'Math',kind:'object',detail:'math library',insertText:'Math.'});
   if('render'.indexOf(ql)===0) add({label:'Render',kind:'object',detail:'2D render library',insertText:'Render.'});
   items.sort(function(a,b){ return a.label.toLowerCase().localeCompare(b.label.toLowerCase()); });
 }
 if(!items.length){ hideCompletions(); return; }
 __compCtx={kind:'general',start:pos-q.length,query:q};
 showCompletions(items);
}
function acceptCompletion(it){
 if(!it||!__compCtx) return;
 const v=editor.value, st=__compCtx.start, en=editor.selectionStart||0;
 let text=it.insertText||it.label, caretOff=text.length;
 if(it.kind==='function'||it.kind==='builtin'){
   const base=(it.insertText&&it.insertText!==it.label)?it.insertText:it.label;
   if(v.slice(en,en+1)==='('){ text=base; caretOff=text.length; }
   else { text=base+'()'; caretOff=base.length+1; }
 } else {
   text=it.insertText||it.label; caretOff=text.length;
 }
 const wasObject=it.kind==='object';
 window.__compSkip=true;
 editor.value=v.slice(0,st)+text+v.slice(en);
 editor.selectionStart=editor.selectionEnd=st+caretOff;
 if(state.active) state.contents[state.active]=editor.value;
 hideCompletions();
 editor.focus();
 editor.dispatchEvent(new Event('input',{bubbles:true}));
 if(wasObject){ window.__compSkip=false; updateCompletions(); }
}
function completionHandleKey(e){
 const el=document.getElementById('novaComplete');
 if(e.ctrlKey && (e.key===' '||e.code==='Space')){ e.preventDefault(); updateCompletions(); return true; }
 if(!el||el.classList.contains('hidden')||!__compItems.length) return false;
 if(e.key==='ArrowDown'){ e.preventDefault(); __compSel=(__compSel+1)%__compItems.length; markCompletionSel(); return true; }
 if(e.key==='ArrowUp'){ e.preventDefault(); __compSel=(__compSel-1+__compItems.length)%__compItems.length; markCompletionSel(); return true; }
 if(e.key==='Enter'||e.key==='Tab'){
   if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||e.isComposing) return false;
   e.preventDefault(); acceptCompletion(__compItems[__compSel]); return true;
 }
 if(e.key==='Escape'){ e.preventDefault(); hideCompletions(); return true; }
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'||e.key==='Home'||e.key==='End'){ hideCompletions(); return false; }
 return false;
}
editor.addEventListener('mousedown', hideCompletions);
editor.addEventListener('scroll', hideCompletions);
editor.addEventListener('blur', function(){ setTimeout(hideCompletions,120); });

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
function openNewClassDialog(){
 const m=$('#modalNewClass'), inp=$('#newClassName');
 if(!m||!inp) return;
 inp.value=''; inp.classList.remove('invalid');
 m.classList.remove('hidden');
 setTimeout(function(){ inp.focus(); inp.select(); },0);
}
function createNewClass(){
 const m=$('#modalNewClass'), inp=$('#newClassName');
 if(!m||!inp) return;
 const name=(inp.value||'').trim();
 if(!/^[A-Za-z_][A-Za-z0-9_]*$/.test(name)){
   inp.classList.add('invalid'); inp.focus();
   logOut('Class name must start with a letter or _ and use letters, digits or _ only.');
   return;
 }
 const path=name+'.nova';
 m.classList.add('hidden');
 if(state.files.includes(path)){ openFile(path); logOut('Class file already exists: '+path); return; }
 const content='public class '+name+' {\n\n    public '+name+'() {\n    }\n\n    public static void main(String[] args) {\n        '+name+' obj = new '+name+'();\n    }\n}\n';
 state.contents[path]=content;
 if(!state.files.includes(path)) state.files.push(path);
 if(!state.tabs.includes(path)) state.tabs.push(path);
 state.active=path; editor.value=content; highlight(); renderProject(); renderTabs(); renderCrumbs();
 saveTabFile(path).then(function(ok){ if(ok && typeof scheduleCheck==='function') scheduleCheck(); });
}
$('#btnNew').onclick=openNewClassDialog;
if($('#btnNewClassOk')) $('#btnNewClassOk').onclick=createNewClass;
if($('#btnNewClassCancel')) $('#btnNewClassCancel').onclick=function(){ $('#modalNewClass').classList.add('hidden'); };
if($('#newClassName')){
 $('#newClassName').addEventListener('keydown',function(e){
   if(e.key==='Enter'){ e.preventDefault(); createNewClass(); }
   else if(e.key==='Escape'){ e.preventDefault(); $('#modalNewClass').classList.add('hidden'); }
 });
}
$('#btnCollapseAll').onclick=()=>{$$('#projectTree .dir').forEach(d=>d.classList.remove('open')); $('#projectTree ol').forEach(o=>o.style.display='none');};
$$('.rt-tabs button').forEach(b=>b.onclick=()=>{$$('.rt-tabs button').forEach(x=>x.classList.toggle('active',x===b)); $$('.rt-pane').forEach(p=>p.classList.toggle('active',p.id==='rt-'+b.dataset.rt));});
editor.addEventListener('input',()=>{highlight(); if(state.active)state.contents[state.active]=editor.value; scheduleCheck(); if(window.__compSkip){window.__compSkip=false;} else if(typeof updateCompletions==='function')updateCompletions();});
editor.addEventListener('scroll',syncScroll);
editor.addEventListener('click',updateStatus);
editor.addEventListener('keyup',updateStatus);
document.addEventListener('keydown',(e)=>{
 if(e.key==='F5'&&!e.shiftKey){e.preventDefault(); runProgram();}
 if(e.key==='F9'){e.preventDefault(); dbgStep('resume');}
 if(e.key==='F8'){e.preventDefault(); dbgStep('over');}
 if(e.key==='F7'){e.preventDefault(); dbgStep('into');}
 if(e.shiftKey&&e.key==='F5'){e.preventDefault(); startDebug();}
 if(e.key==='s'&&(e.ctrlKey||e.metaKey)){e.preventDefault(); if(state.active)saveTabFile(state.active);}
 if(e.shiftKey&&(e.ctrlKey||e.metaKey)&&(e.key==='F'||e.key==='f')){e.preventDefault(); applyFormat();}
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
 if(window.__novaBooted) return; window.__novaBooted=true;
 try{const vm=JSON.parse(localStorage.getItem('novaVm')||'null'); if(vm)state.vm=Object.assign(state.vm,vm);}catch(e){}
 try{const ct=JSON.parse(localStorage.getItem('novaCustomTheme')||'null'); if(ct)state.customThemes.custom=ct;}catch(e){}
 writeVmToUI();
 const savedTheme=localStorage.getItem('novaTheme')||'darcula';
 const _st=THEMES[savedTheme]?savedTheme:'darcula'; $('#themeSelect').value=_st; if(THEME_LABELS[_st]){var _tl=document.querySelector('#themeBtn .jb-dd-label'); if(_tl)_tl.textContent=THEME_LABELS[_st]; document.querySelectorAll('#themeMenu button').forEach(function(b){ b.classList.toggle('sel', b.dataset.val===_st); });} applyTheme(_st);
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
 function setPaths(){ if(cp)cp.textContent=state.projectRoot||''; if(p)p.textContent=state.projectRoot||''; } try{ syncProjectChip(); }catch(e){}
 setPaths();
 var openB=document.getElementById('pmOpen'); if(openB) openB.onclick=function(){ close(); logOut('Choosing folder...');
  function done(res){ if(!res||res.cancelled)return; if(res.files){ state.files=res.files; state.projectDirs=res.dirs||[]; state.projectRoot=res.root; state.projectName=res.name; state.tabs=[]; state.contents={}; state.savedContents={}; state.active=null; syncProjectChip(); renderTabs(); loadFiles().then(function(){ logOut('Opened project '+(res.name||'')+' ('+state.files.length+' files)'); try{refreshGit();}catch(e){} }); } else if(res.error){ logOut('Could not open folder: '+res.error); } }
  if(window.pywebview && pywebview.api && pywebview.api.open_folder){ pywebview.api.open_folder().then(done).catch(function(e){ logOut('Open failed: '+e); }); }
  else if(window.showDirectoryPicker){ showDirectoryPicker().then(function(h){ return h.resolve(); }).then(function(p){ return openProjectFolder((p&&p[0])||''); }).catch(function(){}); }
  else { var fp=prompt('Project folder path (absolute):',''); if(fp) openProjectFolder(fp); }
 };
 var cloneB=document.getElementById('pmClone'); if(cloneB) cloneB.onclick=function(){ close(); var url=prompt('Clone Repository — Git URL:','https://github.com/'); if(url){ logOut('Cloning '+url+' … (git clone runs in a terminal; paste the URL into your git client)'); } };
 var homeB=document.getElementById('pmHome'); if(homeB) homeB.onclick=function(){ close(); logOut('Nova Home: welcome screen (coming soon in Nova IDE).'); };
})();


// ---- Git tool window ----
let gitState={repo:false,branch:'',files:[],log:[],branches:[],remote:'',ahead:0,behind:0};
function gitBadge(f){ var c=f.x==='?'?'?':(f.y&&f.y!==' '&&f.y!=='?'?f.y:(f.x==='A'?'A':(f.x==='U'||f.y==='U'?'U':(f.x||'M')))); return '<span class="git-badge gb-'+c+'">'+c+'</span>'; }
function gitIgnored(p){ return /(^|\/)\.git\//.test(p) || p==='dist/NovaIDE.exe' || /^(build|dist)\//.test(p); }
function gitVisibleFiles(){ return (gitState.files||[]).filter(function(f){ return !gitIgnored(f.path); }); }
async function gitApi(body){ var r=await fetch('/api/git',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}); return r.json(); }
function gitLogPrint(s,cls){
 var el=document.getElementById('gitLogOut'); if(!el) return;
 s=String(s);
 if(el.getAttribute('data-last')===s) return;
 el.setAttribute('data-last',s);
 el.textContent += s+'\n';
 var lines=el.textContent.split('\n');
 if(lines.length>400) el.textContent=lines.slice(lines.length-400).join('\n');
 el.scrollTop=el.scrollHeight;
}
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
   var b=document.getElementById('btnGitInit2'); if(b) b.onclick=function(e){ e.stopPropagation(); gitInit(); };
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
async function refreshGit(force){
 if(window.__gitRefreshPromise && !force) return window.__gitRefreshPromise;
 var now=Date.now();
 if(!force && window.__gitRefreshAt && (now-window.__gitRefreshAt)<600) return;
 window.__gitRefreshAt=now;
 window.__gitRefreshPromise=(async function(){
  try{ var j=await gitApi({action:'status'}); gitState=Object.assign(gitState,j); renderGit(); decorateTreeGit(); updateBranchUI(); }
  catch(e){ var b=document.getElementById('gitBody'); if(b) b.innerHTML='<div class="git-empty">Git backend unavailable: '+esc(''+e)+'</div>'; }
  finally{ window.__gitRefreshPromise=null; }
 })();
 return window.__gitRefreshPromise;
}
function updateBranchUI(){
 var name=gitState.branch||'main';
 var bl=document.getElementById('branchLabel'); if(bl) bl.textContent=name;
 var sl=document.getElementById('sbBranchLabel'); if(sl) sl.textContent=name;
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
async function gitInit(){
 if(window.__gitInitRunning||window.__gitInited) return;
 window.__gitInitRunning=true;
 gitLogPrint('$ git init','');
 try{ var j=await gitApi({action:'init'});
   gitLogPrint((j&&j.stdout)||(j&&j.stderr)||(j&&j.ok?'Initialized':'Failed'),'');
   if(j&&j.ok) window.__gitInited=true;
 }catch(e){ gitLogPrint('git init failed: '+e,''); }
 finally{ window.__gitInitRunning=false; }
 await refreshGit();
}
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
 if(sg && !sg.dataset.gitBound){ sg.dataset.gitBound='1'; sg.addEventListener('click',function(e){ e.stopPropagation(); var g=document.getElementById('gitTool'); if(!g) return; if(g.classList.contains('hidden-pane')){ setLeftTool('git'); refreshGit(true); } else setLeftTool('project'); },true); }
 var bb=document.getElementById('branchBtn');
 if(bb && !bb.dataset.gitBound){ bb.dataset.gitBound='1'; bb.addEventListener('click',function(e){ e.stopPropagation(); setLeftTool('git'); refreshGit(true); },true); }
 var sp=document.getElementById('stripeProject');
 if(sp) sp.addEventListener('click',function(){ var g=document.getElementById('gitTool'); if(g&&!g.classList.contains('hidden-pane')){ window.__novaHandled=true; setLeftTool('project'); var lt=document.getElementById('leftTool'); if(lt) lt.classList.remove('collapsed'); this.classList.add('active'); } });
 var rf=document.getElementById('btnGitRefresh'); if(rf) rf.onclick=refreshGit;
 var pm=document.getElementById('pmGitInit'); if(pm) pm.addEventListener('click',function(e){ e.stopPropagation(); e.preventDefault(); var m=document.getElementById('projMenu'); if(m) m.classList.add('hidden'); setLeftTool('git'); gitInit(); },true);
 refreshGit();
})();


// ---- macOS window buttons ----
(function initMacBtns(){
 function api(){ return (window.pywebview && window.pywebview.api) ? window.pywebview.api : null; }
 function call(m){ var a=api(); if(a && typeof a[m]==='function'){ try{ a[m](); return true; }catch(e){} } return false; }
 var c=document.getElementById('macClose'), mn=document.getElementById('macMin'), mx=document.getElementById('macMax');
 if(c) c.onclick=function(){ if(!call('window_close')){ if(window.close) window.close(); } };
 if(mn) mn.onclick=function(){ call('window_minimize'); };
 if(mx) mx.onclick=function(){ call('window_maximize'); };
})();

// ---- component resizing (drag handles) ----
(function initResize(){
 function clamp(n,a,b){return Math.max(a,Math.min(b,n));}
 function load(k,d){try{var v=+localStorage.getItem(k);return v>0?v:d;}catch(e){return d;}}
 function save(k,v){try{localStorage.setItem(k,String(Math.round(v)));}catch(e){}}
 function applyLeft(w){ var l=document.getElementById('leftTool'),g=document.getElementById('gitTool'); var x=clamp(w,170,560);
   [l,g].forEach(function(el){ if(el&&!el.classList.contains('hidden-pane')){ el.style.flexBasis=x+'px'; el.style.width=x+'px'; }});
   if(l){l.style.flexBasis=x+'px';l.style.width=x+'px';} if(g){g.style.flexBasis=x+'px';g.style.width=x+'px';} }
 function applyRight(w){ var r=document.getElementById('rightTool'); var x=clamp(w,180,560); if(r){r.style.flexBasis=x+'px';r.style.width=x+'px';} }
 function applyBottom(hgt){ var b=document.getElementById('bottomArea'); var main=document.getElementById('center'); var maxH=main?Math.max(120,main.clientHeight-140):600; var x=clamp(hgt,90,maxH); if(b){b.style.flex='0 0 '+x+'px';b.style.height=x+'px';b.style.flexBasis=x+'px';} }
 // restore
 applyLeft(load('novaLeftW',272)); applyRight(load('novaRightW',284)); applyBottom(load('novaBottomH',190));
 function drag(handle, mode, onMove, done){
   if(!handle) return;
   handle.addEventListener('mousedown',function(e){
     e.preventDefault(); handle.classList.add('drag');
     document.body.classList.add('rz-active'); document.body.classList.add(mode==='col'?'rz-active-col':'rz-active-row');
     var sx=e.clientX, sy=e.clientY;
     function mv(ev){
       if(mode==='col-left') onMove(ev.clientX-sx);
       else if(mode==='col-right') onMove(sx-ev.clientX);
       else if(mode==='row') onMove(sy-ev.clientY);
     }
     function up(){ document.removeEventListener('mousemove',mv); document.removeEventListener('mouseup',up); handle.classList.remove('drag'); document.body.classList.remove('rz-active','rz-active-col','rz-active-row'); done&&done(); }
     document.addEventListener('mousemove',mv); document.addEventListener('mouseup',up);
   });
 }
 var l=document.getElementById('leftTool'), l2=document.getElementById('resizeLeft');
 drag(l2,'col-left',function(dx){ applyLeft(load('novaLeftW',272)+dx); },function(){ var el=document.getElementById('leftTool'); if(el) save('novaLeftW',el.getBoundingClientRect().width); });
 var l22=document.getElementById('resizeLeft2');
 drag(l22,'col-left',function(dx){ applyLeft(load('novaLeftW',272)+dx); },function(){ var el=document.getElementById('gitTool'); if(el&&!el.classList.contains('hidden-pane')) save('novaLeftW',el.getBoundingClientRect().width); else { var a=document.getElementById('leftTool'); if(a) save('novaLeftW',a.getBoundingClientRect().width);} });
 var rEl=document.getElementById('rightTool');
 drag(document.getElementById('resizeRight'),'col-right',function(dx){ applyRight(load('novaRightW',284)+dx); },function(){ if(rEl) save('novaRightW',rEl.getBoundingClientRect().width); });
 drag(document.getElementById('resizeBottom'),'row',function(dy){ applyBottom(load('novaBottomH',190)+dy); },function(){ var b=document.getElementById('bottomArea'); if(b) save('novaBottomH',b.getBoundingClientRect().height); });
 // double-click to reset
 [['resizeLeft','novaLeftW',272],['resizeLeft2','novaLeftW',272],['resizeRight','novaRightW',284],['resizeBottom','novaBottomH',190]].forEach(function(t){
   var el=document.getElementById(t[0]); if(!el) return;
   el.addEventListener('dblclick',function(){ save(t[1],t[2]); if(t[0]==='resizeBottom') applyBottom(t[2]); else if(t[0]==='resizeRight') applyRight(t[2]); else applyLeft(t[2]); });
 });
})();
// ---- Search Everywhere popup ----
(function initSearchEverywhere(){
 var popup=document.getElementById('searchPopup'); if(!popup) return;
 var input=document.getElementById('seInput'), resBox=document.getElementById('seResults');
 var hint=document.getElementById('seHint'), cmdHint=document.getElementById('seCmdHint');
 var footPath=document.getElementById('seFootPath');
 var btn=document.getElementById('stripeSearch');
 var idx=null, mode='all', selIdx=0, rows=[];
 var actions=[
  {name:'Run', sub:'Run current file', run:function(){ if(typeof runProgram==='function') runProgram(); }},
  {name:'Debug', sub:'Debug current file', run:function(){ if(typeof startDebug==='function') startDebug(); }},
  {name:'New File', sub:'Create a new file', run:function(){ var b=document.getElementById('btnNew'); if(b) b.click(); }},
  {name:'Toggle Console', sub:'Toggle bottom console', run:function(){ if(typeof toggleBottomTo==='function') toggleBottomTo('console'); }},
  {name:'Open Settings', sub:'VM / debugger settings', run:function(){ if(typeof openSettings==='function') openSettings(); }}
 ];
 function escH(s){ return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
 function fileIcon(p){ if(typeof novaIcon==='function') return novaIcon(iconForFile(p)); return '<span class="ms-sym">description</span>'; }
 function score(q,name){ if(!q) return 1; q=q.toLowerCase(); name=String(name).toLowerCase(); if(name===q) return 100; if(name.indexOf(q)===0) return 80; var parts=name.split(/[^a-z0-9]+/).filter(Boolean); var s=0; for(var i=0;i<parts.length;i++){ if(parts[i].indexOf(q)===0) s+=20; } if(name.indexOf(q)>=0) s+=Math.max(1,20-name.indexOf(q)); var qi=0; for(var j=0;j<name.length&&qi<q.length;j++){ if(name[j]===q[qi]) qi++; } if(qi===q.length) s+=5; return s; }
 function buildRows(q){
   var out=[]; if(!idx) return out;
   function push(kind,name,sub,iconFn,path,act){ var sc=score(q,name)+(q?score(q,sub||''):0); if(q&&sc<=0&&name.toLowerCase().indexOf(q.toLowerCase())<0) return; out.push({kind:kind,name:name,sub:sub||'',icon:iconFn,path:path||'',act:act||null,score:sc}); }
   var wantAll=(mode==='all');
   if(wantAll||mode==='classes'){ (idx.classes||[]).forEach(function(c){ push('class',c.name,c.file,function(){return '<span class="ms-sym">class</span>';},c.file); }); }
   if(wantAll||mode==='files'){ (idx.files||[]).forEach(function(f){ push('file',f.split('/').pop(),f,function(){return fileIcon(f);},f); }); }
   if(wantAll||mode==='symbols'){ (idx.symbols||[]).forEach(function(sy){ push('symbol',sy.name,sy.file,function(){return '<span class="ms-sym">functions</span>';},sy.file); }); }
   if(wantAll||mode==='actions'){ actions.forEach(function(a){ push('action',a.name,a.sub,function(){return '<span class="ms-sym">bolt</span>';},'',a); }); }
   out.sort(function(a,b){return b.score-a.score;}); return out.slice(0,120);
 }
 function textRows(q,cb){
   if(!q){cb([]);return;}
   var files=(state.files||[]).filter(function(f){return /\.(nova|py|js|css|html|md)$/i.test(f);}).slice(0,60);
   var results=[]; var pending=files.length;
   function done(){results.sort(function(a,b){return b.score-a.score;});cb(results.slice(0,120));}
   if(!pending){cb([]);return;}
   files.forEach(function(f){
     var txt=(state.contents&&state.contents[f])||'';
     var finished=false;
     function fin(){ if(finished) return; finished=true; if(--pending<=0) done(); }
     function handle(t){ var lines=String(t).split('\n'); for(var li=0;li<lines.length;li++){ if(lines[li].toLowerCase().indexOf(q.toLowerCase())>=0){ results.push({kind:'text',name:lines[li].trim().slice(0,90)||q,sub:f+':'+(li+1),icon:function(){return '<span class="ms-sym">text_fields</span>';},path:f,score:score(q,lines[li])}); } } fin(); }
     if(txt){ handle(txt); } else fetch('/api/file?path='+encodeURIComponent(f)).then(function(r){return r.json();}).then(function(j){handle(j.content||'');}).catch(function(){fin();});
   });
 }
 function paint(list){
   rows=list; selIdx=0; var q=input.value||'';
   if(!rows.length){ resBox.innerHTML='<div class="se-empty">'+(q?'No results for '+escH(q):'Type to search')+'</div>'; footPath.textContent=''; return; }
   resBox.innerHTML=rows.map(function(r,i){ return '<div class="se-row'+(i===0?' sel':'')+'" data-i="'+i+'"><span class="se-ic">'+r.icon()+'</span><span class="se-name">'+escH(r.name)+'</span>'+(r.sub?'<span class="se-sub">'+escH(r.sub)+'</span>':'')+'</div>'; }).join('');
   resBox.querySelectorAll('.se-row').forEach(function(el){ el.onclick=function(){ choose(+el.dataset.i); }; el.onmouseenter=function(){ select(+el.dataset.i); }; });
   var p0=rows[0].path||''; footPath.textContent=p0?('E:\\nova ide\\'+p0.replace(/\//g,'\\')):'';
   resBox.scrollTop=0;
 }
 function render(){
   var q=input.value||''; var slash=q.charAt(0)==='/';
   hint.classList.toggle('hidden',slash||!!q); cmdHint.classList.toggle('hidden',!slash);
   if(mode==='text'&&q&&!slash){ textRows(q,paint); } else paint(buildRows(slash?'':q));
 }
 function select(i){ selIdx=Math.max(0,Math.min(rows.length-1,i)); resBox.querySelectorAll('.se-row').forEach(function(el,j){ el.classList.toggle('sel',j===selIdx); }); var r=rows[selIdx]; if(r&&r.path) footPath.textContent='E:\\nova ide\\'+r.path.replace(/\//g,'\\'); var el=resBox.querySelectorAll('.se-row')[selIdx]; if(el) el.scrollIntoView({block:'nearest'}); }
 function choose(i){ var r=rows[i!=null?i:selIdx]; if(!r) return; closePopup(); if(r.act&&r.act.run){ r.act.run(); return; } if(r.path&&typeof openFile==='function'){ openFile(r.path); } }
 function openPopup(){ popup.classList.remove('hidden'); if(!idx){ fetch('/api/search').then(function(r){return r.json();}).then(function(j){idx=j;render();}).catch(function(){idx={classes:[],symbols:[],files:state.files||[]};render();}); } else render(); setTimeout(function(){input.focus();input.select();},30); }
 function closePopup(){ popup.classList.add('hidden'); }
 if(btn) btn.onclick=function(e){ e.stopPropagation(); popup.classList.contains('hidden')?openPopup():closePopup(); };
 popup.addEventListener('click',function(e){ e.stopPropagation(); });
 document.addEventListener('click',function(){ closePopup(); });
 document.querySelectorAll('#seTabs .se-tab').forEach(function(t){ t.onclick=function(){ mode=t.dataset.se; document.querySelectorAll('#seTabs .se-tab').forEach(function(x){x.classList.toggle('active',x===t);}); render(); input.focus(); }; });
 var fbtn=document.getElementById('seFilterBtn'); if(fbtn) fbtn.onclick=function(){ input.focus(); };
 var br=document.getElementById('seOpenRight'); if(br) br.onclick=function(){ choose(); };
 input.addEventListener('input',render);
 input.addEventListener('keydown',function(e){
  if(e.key==='ArrowDown'){e.preventDefault();select(selIdx+1);}
  else if(e.key==='ArrowUp'){e.preventDefault();select(selIdx-1);}
  else if(e.key==='Enter'){e.preventDefault();choose();}
  else if(e.key==='Escape'){closePopup();}
 });
 document.addEventListener('keydown',function(e){
  if(e.ctrlKey&&e.altKey&&e.shiftKey&&(e.key==='E'||e.key==='e')){ e.preventDefault(); popup.classList.contains('hidden')?openPopup():closePopup(); }
 });
})();

// ---- Build .exe / .dll ----
async function buildExport(fmt){
 var src=(typeof editor!=="undefined"?editor.value:""); var name=(typeof state!=="undefined"&&state.active)||"main.nova";
 if(typeof restartConsoleClean==="function") restartConsoleClean(); else if(typeof conClear==="function") conClear();
 if(typeof showConsole==="function") showConsole();
 if(typeof conCommand==="function") conCommand("nova build "+name+" --"+fmt);
 if(typeof conPrint==="function") conPrint("Building "+(fmt==="exe"?".exe (PyInstaller)":".dll (native wrapper)")+" for "+name+" ...","c-out");
 try{
   var r=await fetch("/api/build",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({source:src,filename:name,format:fmt})});
   var j=await r.json();
   if(j.ok){
     if(typeof conPrint==="function") conPrint("Build succeeded: "+j.name+" ("+Math.round((j.size||0)/1024)+" KB)","c-out");
     if(typeof conPrint==="function") conPrint("Output: "+j.path,"c-sys");
     if(j.python&&typeof conPrint==="function") conPrint("Bundled Python: "+j.python,"c-done");
     if(typeof logOut==="function") logOut("Built "+j.name+" -> "+j.path);
   } else {
     if(typeof conPrint==="function") conPrint("Build failed: "+(j.error||"unknown error"),"c-err");
     if(j.python&&typeof conPrint==="function") conPrint("Bundled Python fallback: "+j.python,"c-done");
   }
 }catch(e){ if(typeof conPrint==="function") conPrint("Build error: "+e,"c-err"); }
}
(function initBuild(){
 var b=document.getElementById("btnBuild"), m=document.getElementById("buildMenu");
 if(b&&m){ b.onclick=function(e){ e.stopPropagation(); m.classList.toggle("hidden"); }; document.addEventListener("click",function(){ m.classList.add("hidden"); }); m.addEventListener("click",function(e){ e.stopPropagation(); }); }
 var ex=document.getElementById("btnBuildExe"); if(ex) ex.onclick=function(){ if(m) m.classList.add("hidden"); buildExport("exe"); };
 var dl=document.getElementById("btnBuildDll"); if(dl) dl.onclick=function(){ if(m) m.classList.add("hidden"); buildExport("dll"); };
})();
;(function initDelayedTip(){
 if(window.__novaTipInit) return; window.__novaTipInit=true;
 var tip=document.createElement('div'); tip.id='novaTip'; document.body.appendChild(tip);
 var timer=null, cur=null;
 function cfgName(){ try{ var el=document.getElementById('runConfigBtn'); if(el){ var l=el.querySelector('.jb-dd-label'); if(l) return l.textContent.trim(); } }catch(e){} return 'Main'; }
 function labelFor(el){
   var t=el.getAttribute('data-tip')||el.getAttribute('title')||'';
   t=t.replace(/\s*\([^)]*\)\s*$/, String.fromCharCode(39)+String.fromCharCode(39)).trim();
   if(el.id==='btnRun') t='Run '+String.fromCharCode(39)+cfgName()+String.fromCharCode(39);
   if(el.id==='btnDebug') t='Debug '+String.fromCharCode(39)+cfgName()+String.fromCharCode(39);
   var key=el.getAttribute('data-tip-key')||'';
   if(!key){ var m=(el.getAttribute('title')||'').match(/\(([^)]+)\)\s*$/); if(m) key=m[1]; }
   return {text:t,key:key};
 }
 function show(el){
   var c=labelFor(el); if(!c.text) return;
   tip.innerHTML='';
   tip.appendChild(document.createTextNode(c.text));
   if(c.key){ var s=document.createElement('span'); s.className='tip-key'; s.textContent=c.key; tip.appendChild(s); }
   tip.classList.add('show');
   var r=el.getBoundingClientRect();
   var x=r.left+r.width/2, y=r.bottom+8;
   tip.style.left='0px'; tip.style.top='0px';
   var tw=tip.offsetWidth, th=tip.offsetHeight;
   var left=Math.max(6,Math.min(window.innerWidth-tw-6, x-tw/2));
   var top=y+th>window.innerHeight-6 ? Math.max(6, r.top-th-8) : y;
   tip.style.left='0px'; tip.style.top='0px';
   tip.style.left=left+'px'; tip.style.top=top+'px';
 }
 function hide(){ if(timer){clearTimeout(timer);timer=null;} tip.classList.remove('show'); cur=null; }
 document.addEventListener('mouseover',function(e){
   var el=e.target.closest ? e.target.closest('[data-tip],[title]') : null;
   if(!el || el===cur) return;
   if(cur) hide();
   cur=el;
   timer=setTimeout(function(){ show(el); }, 1000);
 }, true);
 document.addEventListener('mouseout',function(e){
   if(cur && (!e.relatedTarget || !cur.contains(e.relatedTarget))) hide();
 }, true);
 document.addEventListener('click',hide,true);
 window.addEventListener('blur',hide);
})();

// ---- Discord Rich Presence (frontend) ----
function rpcLoad(){ try{ var c0=JSON.parse(localStorage.getItem('novaRpc')||'null'); if(c0&&c0.state==='Editing {file}'){c0.state='{file}';} return c0||{enabled:false,app_id:'',details:'Coding in Nova IDE',state:'{file}',large_key:'nova_logo',large_text:'Nova IDE',small_key:'nova_icon',small_text:'Nova language',btn1_label:'Nova on GitHub',btn1_url:'https://github.com/endorphine01/coding-language',btn2_label:'',btn2_url:''}; }catch(e){ return {}; } }
function rpcSave(c){ try{ localStorage.setItem('novaRpc', JSON.stringify(c)); }catch(e){} }
function rpcFill(){
 var c=rpcLoad();
 function set(id,v){ var el=document.getElementById(id); if(el) el.value=v||''; }
 var en=document.getElementById('rpcEnabled'); if(en) en.checked=!!c.enabled;
 set('rpcAppId',c.app_id); set('rpcDetails',c.details); set('rpcState',c.state);
 set('rpcLargeKey',c.large_key); set('rpcLargeText',c.large_text); set('rpcSmallKey',c.small_key); set('rpcSmallText',c.small_text);
 set('rpcBtn1Label',c.btn1_label); set('rpcBtn1Url',c.btn1_url); set('rpcBtn2Label',c.btn2_label); set('rpcBtn2Url',c.btn2_url);
}
function rpcRead(){
 function get(id){ var el=document.getElementById(id); return el?el.value.trim():''; }
 var en=document.getElementById('rpcEnabled');
 return {enabled: en?en.checked:false, app_id:get('rpcAppId'), details:get('rpcDetails'), state:get('rpcState'), large_key:get('rpcLargeKey'), large_text:get('rpcLargeText'), small_key:get('rpcSmallKey'), small_text:get('rpcSmallText'), btn1_label:get('rpcBtn1Label'), btn1_url:get('rpcBtn1Url'), btn2_label:get('rpcBtn2Label'), btn2_url:get('rpcBtn2Url')};
}
function rpcStatus(txt){ var el=document.getElementById('rpcStatus'); if(el) el.textContent=txt||''; }
function rpcPush(){
 var c=rpcLoad();
 if(!c.enabled){ fetch('/api/rpc',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'disconnect'})}).catch(function(){}); rpcStatus('Discord RPC off'); return; }
 var file=(window.state&&state.active)||'no file open';
 var fname=String(file).split('/').pop().split(String.fromCharCode(92)).pop();
 var body={app_id:c.app_id, details:c.details||'', state:(c.state||'').replace('{file}',fname), large_key:c.large_key||'', large_text:c.large_text||'', small_key:c.small_key||'', small_text:c.small_text||'', btn1_label:c.btn1_label||'', btn1_url:c.btn1_url||'', btn2_label:c.btn2_label||'', btn2_url:c.btn2_url||''};
 fetch('/api/rpc',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json();}).then(function(j){ rpcStatus(j.ok?'Discord RPC connected':'Discord RPC: '+(j.error||'failed')); }).catch(function(e){ rpcStatus('Discord RPC backend error: '+e); });
}
function rpcApplyFromSettings(){ var c=rpcRead(); rpcSave(c); rpcPush(); }
(function initRpc(){
 rpcFill();
 var ok=document.getElementById('btnSettingsOk'); if(ok){ ok.addEventListener('click',function(){ rpcApplyFromSettings(); }); }
 var ap=document.getElementById('btnSettingsApply'); if(ap){ ap.onclick=function(){ rpcApplyFromSettings(); }; }
 setInterval(function(){ if(rpcLoad().enabled) rpcPush(); }, 15000);
 rpcPush();
})();


// ---- tab right-click menu: Save / Close / Delete ----
function tabIsDirty(p){ if(!state.savedContents) return false; if(state.contents[p]===undefined) return false; var cur=(p===state.active)?editor.value:state.contents[p]; return (state.savedContents[p]||'')!==cur; }
function saveTabFile(p){
  if(!p) return Promise.resolve(false);
  if(p===state.active) state.contents[p]=editor.value;
  var content=state.contents[p]||'';
  return fetch('/api/file/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({path:p,content:content})})
    .then(function(r){return r.json();})
    .then(function(j){
      if(j&&j.ok){
        if(!state.savedContents) state.savedContents={};
        state.savedContents[p]=content;
        if(!state.files.includes(p)) state.files.push(p);
        renderTabs(); renderProject();
        try{logOut('Saved '+p);}catch(e){}
        return true;
      }
      logOut('Save failed: '+((j&&j.error)||'unknown error')); return false;
    })
    .catch(function(e){ logOut('Save failed: '+e); return false; });
}
function deleteTabFile(p){
  if(!p) return;
  var name=p.split('/').pop();
  if(!confirm('Delete "'+name+'" from disk?\n\n'+p+'\n\nThis cannot be undone.')) return;
  fetch('/api/file/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({path:p})})
    .then(function(r){return r.json();})
    .then(function(j){
      if(j&&j.ok){
        delete state.contents[p];
        if(state.savedContents) delete state.savedContents[p];
        state.files=state.files.filter(function(f){return f!==p;});
        logOut('Deleted '+p);
        closeTab(p); renderTabs(); renderProject();
        if(typeof refreshGit==='function') try{refreshGit();}catch(e){}
      } else {
        logOut('Delete failed: '+((j&&j.error)||'unknown error'));
      }
    })
    .catch(function(e){ logOut('Delete failed: '+e); });
}
function closeTabWithPrompt(p){
  if(!tabIsDirty(p)){ closeTab(p); return; }
  var name=p.split('/').pop();
  var choice=confirm('Save changes to "'+name+'" before closing?\n\nOK = Save and close\nCancel = Discard changes and close');
  if(choice){ saveTabFile(p).then(function(ok){ if(ok) closeTab(p); }); }
  else { if(state.savedContents&&state.savedContents[p]!==undefined) state.contents[p]=state.savedContents[p]; closeTab(p); }
}
var _tabCtxEl=null;
function closeTabCtx(){ if(_tabCtxEl){ _tabCtxEl.remove(); _tabCtxEl=null; } }
function showTabCtxMenu(x,y,p){
  closeTabCtx();
  var dirty=tabIsDirty(p);
  var m=document.createElement('div'); m.className='tab-ctx'; m.id='tabCtxMenu';
  var head=document.createElement('div'); head.style.cssText='padding:4px 10px 2px;color:#8b9097;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:260px';
  head.textContent=p; m.appendChild(head);
  function item(label,key,cls,fn,disabled){
    var b=document.createElement('button'); if(cls) b.className=cls; b.disabled=!!disabled;
    b.innerHTML='<span></span>'+(key?'<span class="tab-ctx-key"></span>':'');
    b.firstChild.textContent=label; if(key) b.lastChild.textContent=key;
    b.onclick=function(e){ e.stopPropagation(); closeTabCtx(); if(fn)fn(); };
    return b;
  }
  var sep=document.createElement('div'); sep.className='tab-ctx-sep';
  m.appendChild(item('Save', 'Ctrl+S', '', function(){ saveTabFile(p); }, false));
  m.appendChild(sep);
  m.appendChild(item('Close', '', '', function(){ closeTabWithPrompt(p); }, false));
  m.appendChild(item('Close Others', '', '', function(){
    var others=(state.tabs||[]).filter(function(t){return t!==p;});
    others.forEach(function(t){ if(t===p) return; if(!tabIsDirty(t)) closeTab(t); });
    renderTabs();
  }, false));
  m.appendChild(sep.cloneNode());
  m.appendChild(item('Delete File', '', 'danger', function(){ deleteTabFile(p); }, false));
  document.body.appendChild(m); _tabCtxEl=m;
  var mw=m.offsetWidth||200, mh=m.offsetHeight||170;
  m.style.left=Math.min(x, window.innerWidth-mw-8)+'px';
  m.style.top=Math.min(y, window.innerHeight-mh-8)+'px';
  var stop=function(e){ if(!m.contains(e.target)) closeTabCtx(); };
  setTimeout(function(){ document.addEventListener('pointerdown',stop); },0);
  var esc=function(e){ if(e.key==='Escape'){ closeTabCtx(); document.removeEventListener('keydown',esc); } };
  document.addEventListener('keydown',esc);
  m.addEventListener('pointerdown',function(e){ e.stopPropagation(); });
}
function initTabCtxMenu(){
  var bar=document.getElementById('editorTabs'); if(!bar||bar.dataset.ctxBound) return; bar.dataset.ctxBound='1';
  bar.addEventListener('contextmenu',function(e){
    var t=e.target.closest?e.target.closest('.tab'):null; if(!t) return;
    var path=null;
    var tabs=bar.querySelectorAll('.tab');
    var idx=Array.prototype.indexOf.call(tabs,t);
    var names=(state.tabs||[]).slice(); if(state.active&&!names.includes(state.active)) names.push(state.active);
    path=names[idx];
    if(!path) return;
    e.preventDefault(); e.stopPropagation();
    if(state.active!==path) openFile(path);
    showTabCtxMenu(e.clientX,e.clientY,path);
  });
}
initTabCtxMenu();
