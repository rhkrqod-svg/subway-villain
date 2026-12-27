// 선언 전에 쓰는 이름, 어디에도 없는 이름 찾기: node --expose-internals lint.js station.html
const acorn=require('internal/deps/acorn/acorn/dist/acorn'),fs=require('fs');const html=fs.readFileSync(process.argv[2],'utf8');
const G=new Set(Object.getOwnPropertyNames(globalThis).concat('window document navigator location localStorage sessionStorage requestAnimationFrame cancelAnimationFrame Image Audio AudioContext webkitAudioContext THREE FontFace getComputedStyle devicePixelRatio innerWidth innerHeight screen matchMedia PointerEvent KeyboardEvent MouseEvent Event HTMLElement alert confirm prompt history parent top self visualViewport caches FileReader Element Node ResizeObserver MutationObserver OfflineAudioContext addEventListener removeEventListener scrollTo open close speechSynthesis XMLSerializer DOMParser supabase firebase arguments undefined NaN Infinity eval'.split(' ')));
let out=0;const re=/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g;let m;
while(m=re.exec(html)){const src=m[1];if(!src.trim()||/application\/json/.test(m[0].slice(0,80)))continue;const base=html.slice(0,m.index+m[0].indexOf('>')+1).split('\n').length-1;let ast;try{ast=acorn.parse(src,{ecmaVersion:2022,locations:true})}catch(e){console.log('문법',base,e.message);continue}
 const top={v:new Map(),up:null,fn:0};let fid=0;
 const pat=(p,f)=>{if(!p)return;if(p.type==='Identifier')f(p);else if(p.type==='ObjectPattern')p.properties.forEach(q=>pat(q.value||q.argument,f));else if(p.type==='ArrayPattern')p.elements.forEach(q=>pat(q,f));else if(p.type==='AssignmentPattern')pat(p.left,f);else if(p.type==='RestElement')pat(p.argument,f)};
 const fnS=s=>{while(!s.isF&&s.up)s=s.up;return s};
 const hoist=(b,s)=>{for(const n of b){if(!n)continue;if(n.type==='FunctionDeclaration')s.v.set(n.id.name,{pos:-1});if(n.type==='ClassDeclaration')s.v.set(n.id.name,{pos:n.end,fn:fnS(s)});if(n.type==='VariableDeclaration'&&n.kind!=='var')for(const d of n.declarations)pat(d.id,i=>s.v.set(i.name,{pos:d.init?d.end:d.start,fn:fnS(s)}))}};
 const vars=(n,s)=>{if(!n||typeof n!=='object')return;if(Array.isArray(n)){n.forEach(q=>vars(q,s));return}if(/Function/.test(n.type||''))return;if(n.type==='VariableDeclaration'&&n.kind==='var')n.declarations.forEach(d=>pat(d.id,i=>s.v.set(i.name,{pos:-1})));for(const k in n)if(k!=='loc'&&n[k]&&typeof n[k]==='object')vars(n[k],s)};
 const use=(n,s)=>{let q=s;while(q){const d=q.v.get(n.name);if(d){if(d.pos>n.start&&d.fn===fnS(s)){out++;console.log('선언 전 사용',base+n.loc.start.line,n.name)}return}q=q.up}if(!G.has(n.name)){out++;console.log('없는 이름',base+n.loc.start.line,n.name)}};
 const W=(n,s)=>{if(!n||typeof n!=='object')return;if(Array.isArray(n)){n.forEach(q=>W(q,s));return}if(!n.type)return;
  switch(n.type){
  case'Identifier':use(n,s);return;
  case'MemberExpression':W(n.object,s);if(n.computed)W(n.property,s);return;
  case'Property':case'PropertyDefinition':case'MethodDefinition':if(n.computed)W(n.key,s);W(n.value,s);return;
  case'LabeledStatement':W(n.body,s);return;case'BreakStatement':case'ContinueStatement':return;
  case'FunctionDeclaration':case'FunctionExpression':case'ArrowFunctionExpression':{const f={v:new Map(),up:s,isF:1};if(n.id&&n.type==='FunctionExpression')f.v.set(n.id.name,{pos:-1});f.v.set('arguments',{pos:-1});n.params.forEach(p=>pat(p,i=>f.v.set(i.name,{pos:-1})));vars(n.body,f);if(n.body.type==='BlockStatement')hoist(n.body.body,f);n.params.forEach(p=>P(p,f));if(n.body.type==='BlockStatement')n.body.body.forEach(b=>W(b,f));else W(n.body,f);return}
  case'BlockStatement':case'StaticBlock':{const b={v:new Map(),up:s};hoist(n.body,b);n.body.forEach(q=>W(q,b));return}
  case'SwitchStatement':{W(n.discriminant,s);const b={v:new Map(),up:s};n.cases.forEach(c=>hoist(c.consequent,b));n.cases.forEach(c=>{W(c.test,b);c.consequent.forEach(q=>W(q,b))});return}
  case'ForStatement':case'ForInStatement':case'ForOfStatement':{const b={v:new Map(),up:s};if(n.type==='ForStatement'){hoist([n.init],b);W(n.init,b);W(n.test,b);W(n.update,b)}else{W(n.right,s);if(n.left.type==='VariableDeclaration')n.left.declarations.forEach(d=>pat(d.id,i=>b.v.set(i.name,{pos:-1})));else W(n.left,b)}W(n.body,b);return}
  case'CatchClause':{const b={v:new Map(),up:s};if(n.param)pat(n.param,i=>b.v.set(i.name,{pos:-1}));W(n.body,b);return}
  case'VariableDeclaration':n.declarations.forEach(d=>{P(d.id,s,1);W(d.init,s)});return;
  case'ClassDeclaration':case'ClassExpression':W(n.superClass,s);n.body.body.forEach(q=>W(q,s));return}
  for(const k in n)if(k!=='loc'&&n[k]&&typeof n[k]==='object')W(n[k],s)};
 const P=(p,s)=>{if(!p)return;if(p.type==='AssignmentPattern'){P(p.left,s);W(p.right,s)}else if(p.type==='ObjectPattern')p.properties.forEach(q=>{if(q.computed)W(q.key,s);P(q.value||q.argument,s)});else if(p.type==='ArrayPattern')p.elements.forEach(q=>P(q,s))};
 top.isF=1;vars(ast.body,top);hoist(ast.body,top);ast.body.forEach(q=>W(q,top))}
console.log('찾은 것',out);
