// Lõi SLM bản JS, dịch từ stage3/vn_time.py, slm_core.py, slm_app.search. Luật và prompt nằm ở data.js.
(function(g){const D=typeof module!='undefined'?require('./data.js'):g.D0;
const strip=s=>{let o='';for(const c of s.normalize('NFC').split('')){const d=c.normalize('NFD')[0];o+=d=='đ'?'d':d=='Đ'?'D':d}return o};
const C={},rx=(k,t,f)=>{const i=strip(t)===t?1:0,n=k+i+(f||'');const r=C[n]||(C[n]=new RegExp(D.rx[k][i],'iu'+(f||'')));r.lastIndex=0;return r};
const iso=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
const add=(d,n)=>new Date(d.getFullYear(),d.getMonth(),d.getDate()+n);
const WDN={hai:0,ba:1,tu:2,nam:3,sau:4,bay:5,2:0,3:1,4:2,5:3,6:4,7:5},wd=d=>(d.getDay()+6)%7;
function resolve(x,t){if(!x)return null;let s=strip(x).toLowerCase().replace(/^(sang|trua|chieu|toi|dem|khuya) /,'').replace(/^(ngay|mung|mong) (?=\d)/,'');
 if(s=='nay'||s=='hom nay')return iso(t);if(s=='mai'||s=='ngay mai')return iso(add(t,1));if(s=='ngay mot'||s=='ngay kia')return iso(add(t,2));
 let m=s.match(/^(\d+)[/-](\d+)(?:[/-](\d+))?$/)||s.match(/^(\d+) thang (\d+)()$/);
 if(m){let y=m[3]?+m[3]:t.getFullYear();if(y<100)y+=2000;const mk=y=>{const d=new Date(y,m[2]-1,+m[1]);return d.getMonth()==m[2]-1&&d.getDate()==+m[1]?d:null};let d=mk(y);if(!d)return null;if(!m[3]&&d<add(t,0))d=mk(y+1);return d&&iso(d)}
 m=s.match(/^(?:thu ?(\w+)|chu nhat|cn)(.*)$/);
 if(m){const w=m[1]?WDN[m[1]]:6;if(w===undefined)return null;if(/tuan (sau|toi)/.test(s))return iso(add(t,7+w-wd(t)));return iso(add(t,((w-wd(t))%7+7)%7))}return null}
function parse(text,today,wantRest){text=text.normalize('NFC');today=today||new Date();let t=null,dt=null,part=null,rest=text;const m=rx('TIME',text).exec(text);
 if(m){const G=m.groups;let h=+G.h,mi=+(G.m||G.m2||0);if(G.ruoi||G.ruoi2)mi=30;if(G.kem){h--;mi=60-+G.k}part=G.part||null;let end=m.index+m[0].length;
  if(part&&/^\s(?:nay|mai)(?![\p{L}\p{N}_])/iu.test(text.slice(end)))end-=part.length;
  rest=text.slice(0,m.index)+'\0'.repeat(end-m.index)+text.slice(end);if(h<=24&&mi<60)t=[h,mi]}
 for(const d of rest.matchAll(rx('DATE',text,'g'))){const s=d[0];if(s=='Mai'&&d.index>0)continue;if(['mốt','mot'].includes(s.toLowerCase()))continue;dt=s;rest=rest.slice(0,d.index)+'\0'.repeat(s.length)+rest.slice(d.index+s.length);break}
 let time=null;if(t){if(!part&&dt){const p=rx('PART0',text).exec(dt);part=p&&p[0]}if(!part){const p=rx('PARTZ',text).exec(rest);part=p&&p[1]}
  let h=t[0];const p=strip(part||'').toLowerCase();if((p=='chieu'||p=='toi')&&h<12||p=='trua'&&h<4)h+=12;else if(p=='dem'||p=='khuya')h=h==12?0:h>=7&&h<12?h+12:h;time=(h%24)+':'+String(t[1]).padStart(2,'0')}
 let date=resolve(dt,today);if(time&&time.startsWith('0:')&&date&&['dem','khuya'].includes(strip(part||'').toLowerCase())){const[a,b,c]=date.split('-').map(Number);date=iso(new Date(a,b-1,c+1))}
 const o={time,date_text:dt,date};if(wantRest)o.rest=rest;return o}
const lead=t=>rx('LEAD',t).test(t),asks=t=>rx('Q',t).test(t);
function isNote(t,w){const p=strip(t).toLowerCase();if(lead(t)&&!/^\s*(ghi chu|note) (nao|ve|co|cua|hom|gi)\b/.test(p))return!/(\?|(?<!\w)(khong|chua|gi|dau|nhi|nao))\s*$/.test(p);return!!(w.time||w.date_text)&&!asks(t)}
function titleOf(t,rest){let s=rx('KEEP',t).test(t)?rest:rest.replace(rx('LEAD',t),'');
 s=s.replace(/(?:(?<![\p{L}\p{N}_])(?:lúc|vào|khoảng|trước|ngày|buổi|đến hạn|vao|luc|truoc|khoang)\s*)?\0+/gu,' ').replace(/\s+/g,' ').replace(/^[\s,:;.\-]*(?:(?:là|nhớ|thì|la|nho)\s+)?|[\s,:;.\-]+$/gu,'').replace(/\s+,/g,',');return s?s[0].toUpperCase()+s.slice(1):t}
function note(t,today,ty){const{rest,...w}=parse(t,today,true);if(/nhac|bao thuc/.test(strip(t).toLowerCase().slice(0,25)))ty='reminder';else if(!ty)ty=w.time?'event':'todo';return{route:'note',type:ty,title:titleOf(t,rest),...w,raw:t}}
function interpret(t,o,today){const w=parse(t,today),n=isNote(t,w),L=lead(t),hard=o.includes('ask_expert')&&!(L||w.time);
 if(n&&!hard&&(o.includes('search_notes')||o.includes('ask_expert')||L))return note(t,today);
 if(o.includes('ask_expert'))return{route:'expert',question:t};
 if(o.includes('search_notes')){const m=o.match(/"query"\s*:\s*\\?"([^"\\]+)/);return{route:'search',query:m?m[1]:t}}
 if(/^[^\p{L}\p{N}_]{0,3}"?type"?[^\p{L}\p{N}_]/u.test(o)||o.includes('"title"')){const m=o.match(/"type"\s*:\s*"(event|reminder|todo)/);return note(t,today,m&&m[1])}
 let a=o.replace(/\*\*|^#+ /g,'').trim();if(a.length>1&&a[0]=='"'&&a.endsWith('"'))a=a.slice(1,-1);return{route:'chat',answer:a}}
function messages(t,h){const m=[{role:'system',content:D.system}],p=([u,a])=>m.push({role:'user',content:u},{role:'assistant',content:a});D.shots.forEach(p);(h||[]).slice(-3).forEach(p);m.push({role:'user',content:t});return m}
const isFact=t=>t.length<110&&rx('FACT',t).test(t)&&!rx('NOT',t).test(t);
const STOP=new Set(D.stop),words=s=>strip(s).toLowerCase().match(/[\p{L}\p{N}_]+/gu)||[];
function search(t,notes,today){const low=strip(t).toLowerCase(),d=parse(t,today).date;let r=null;
 if(/tuan (nay|sau|toi)|cuoi tuan/.test(low)&&!d){const a=add(today,-wd(today)+(/tuan (sau|toi)/.test(low)?7:0));r=[iso(add(a,low.includes('cuoi tuan')?5:0)),iso(add(a,6))]}
 else if(low.includes('thang nay')){const x=iso(today).slice(0,8);r=[x+'01',x+'31']}
 let kw=words(t).filter(w=>!STOP.has(w)&&w.length>1);if(d||r)kw=kw.filter(w=>!['hai','ba','tu','nam','sau','bay','nhat','chu','cuoi'].includes(w));let out=[];
 for(const n of notes){if(n.done&&!low.includes('xong'))continue;if(d&&n.date!=d)continue;if(r&&!(n.date&&r[0]<=n.date&&n.date<=r[1]))continue;if(low.includes('hom qua')&&n.created.slice(0,10)!=iso(add(today,-1)))continue;
  const nw=new Set(words(n.raw+' '+n.title)),s=kw.filter(w=>nw.has(w)).length;if(kw.length&&!s)continue;out.push([s,n])}
 if(kw.length&&out.length){const top=Math.max(...out.map(x=>x[0]));out=out.filter(x=>x[0]>=Math.max(1,top*.6))}
 const k=n=>(n.date||'9')+(n.time||'99:99').padStart(5,'0');out.sort((a,b)=>b[0]-a[0]||(k(a[1])<k(b[1])?-1:1));return out.slice(0,12).map(x=>x[1])}
const full=(t,notes,today)=>{const kw=[...new Set(words(t).filter(w=>!STOP.has(w)&&w.length>1))];return t.length<70&&kw.length>1?search(t,notes,today).filter(n=>{const s=new Set(words(n.raw));return kw.every(w=>s.has(w))}):[]};
const X={strip,parse,interpret,note,messages,isFact,search,full,iso};if(typeof module!='undefined')module.exports=X;else g.Core=X})(typeof window!='undefined'?window:globalThis);
