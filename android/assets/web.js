// Tìm trên mạng: thời tiết (Open-Meteo), tin tức (Google News RSS), kiến thức (Wikipedia). Không cần khóa API.
// get(url) -> Promise<text>. Chỉ gửi câu hỏi loại này; ghi chú và trò chuyện không bao giờ đi qua đây.
(function(g){const C=typeof module!='undefined'?require('./core.js'):g.Core,E=encodeURIComponent,W='(?![\\p{L}\\p{N}_])',B='(?<![\\p{L}\\p{N}_])';
const r=(s,f)=>new RegExp(s,f||'iu'),ME=r(B+'(?:mình|tao|tui|tôi|em|anh ấy|ghi chú|note)'+W);
const ASK=r('\\?|'+B+'(?:không|chưa|bao nhiêu|mấy|thế nào|ra sao|sao|nhỉ|gì)'+W),EXPL=/^\s*(?:tìm|tra|search|google|kiếm)(?: giúp| thử| cho (?:mình|tao|tôi))*(?: (?:trên |ở )?(?:mạng|google|internet|web))(?: xem| coi| về)?\s*[:,]?\s*|^\s*(?:google|search)\s+/iu;
const TM=r(B+'(?:trời|hôm nay|nay|mai|bây giờ|sáng|trưa|chiều|tối|đêm|cuối tuần|tuần (?:này|sau)|ngày (?:kia|mốt)|thứ (?:hai|ba|tư|năm|sáu|bảy)|chủ nhật|ở|tại)'+W),NT=r(B+'(?:nhắc|ghi chú|note|nhớ|lưu)'+W);
const HAY=r(B+'(?:mưa|nắng|bão|tạnh|trời (?:nóng|lạnh|mát|rét|râm)) hay (?:là )?(?:mưa|nắng|nóng|lạnh|mát|rét|râm|tạnh|không|ko)'+W),DEG=r(B+'(?:mấy|bao nhiêu) độ'+W),NODEG=r(B+'(?:sốt|tủ|máy|điều hòa|nước|rượu|bia|góc|cận|lò|thích|ghét|hơn|uống|ăn)'+W);
const WXQ=r(B+'(?:mưa|nắng|bão|nhiệt độ|lạnh|nóng|rét)'+W),END=r('\\?|'+B+'(?:không|ko|hông|hong|chưa|bao nhiêu độ|mấy độ|thế nào)\\s*(?:nhỉ|vậy|ta|hả|ha)?\\s*\\??$');
// "Tao đang ở Đà Nẵng, mai mưa hay nắng", "cho tao biết...": chữ "tao" ở đây không phải chuyện riêng
const own=t=>t.replace(r(B+'(?:mình|tao|tui|tôi|em)(?: (?:đang|hiện|sống))* (?=(?:ở|tại)'+W+')','giu'),'').replace(r(B+'cho (?:mình|tao|tui|tôi|em) (?:biết|hỏi|xem)'+W),'');
function wx(t){if(r('thời tiết|dự báo mưa').test(t))return true;const s=own(t);if(ME.test(s)||NT.test(s))return false;
 if(NODEG.test(s))return WXQ.test(s)&&r(B+'(?:trời|hôm nay|mai|chiều nay|tối nay|cuối tuần|ngoài trời|ở|tại)'+W).test(s)&&END.test(s)&&!HAY.test(s)&&!DEG.test(s);
 return HAY.test(s)&&(TM.test(s)||s.length<30)||DEG.test(s)&&TM.test(s)||WXQ.test(s)&&TM.test(s)&&END.test(s)}
function kind(t){t=t.normalize('NFC');if(EXPL.test(t))return wx(clean(t))?'weather':'web';if(wx(t))return'weather';
 if(ME.test(t)&&!/^.{0,6}cho (?:mình|tao|tôi|tui) (?:biết|xem)/iu.test(t))return null;
 if(r('tin tức|tin (?:mới|nóng|thời sự)|có tin gì|báo (?:nói|đưa|viết) gì|tỷ giá|tỉ giá|kết quả (?:trận|bóng đá|xổ số|bầu cử)|lịch thi đấu|'+B+'giá (?:vàng|xăng|dầu|đô|usd|yên|bitcoin|cà phê|heo hơi|lúa|bạc|điện|chứng khoán|cổ phiếu)').test(t))return'news';return null}
const clean=t=>t.replace(EXPL,'').replace(/[?!.]+\s*$/,'').trim();
const DROP=r(B+'(?:hay|hiện|sống|kiểm tra|tra|tìm|giúp|tui|em|mày|bạn|ko|hông|hong|hả|ha|tạnh|râm|mát|cho|tao|mình|tôi|biết|xem|hỏi|dự báo|thời tiết|thứ (?:hai|ba|tư|năm|sáu|bảy)|chủ nhật|hôm nay|ngày mai|ngày kia|ngày mốt|mai|nay|sáng|trưa|chiều|tối|đêm|cuối tuần|tuần (?:này|sau)|này|có|mưa|nắng|bão|nóng|lạnh|rét|không|chưa|thế nào|ra sao|sao|nhiệt độ|bao nhiêu|mấy|độ|trời|ngoài|ở|tại|nhỉ|vậy|ta|đang|sẽ|bây giờ|giờ|như|là|gì|lắm|to|lớn)'+W).source;
const place=t=>t.replace(new RegExp(DROP,'giu'),' ').replace(/[^\p{L}\p{N} .'-]/gu,' ').replace(/\s+/g,' ').trim();
const CODE=[[0,'trời quang'],[2,'ít mây'],[3,'nhiều mây'],[48,'có sương mù'],[57,'mưa phùn'],[61,'mưa nhỏ'],[63,'mưa vừa'],[67,'mưa to'],[77,'có tuyết'],[80,'mưa rào nhẹ'],[81,'mưa rào'],[82,'mưa rào rất to'],[86,'mưa tuyết'],[99,'có dông']],code=c=>(CODE.find(x=>c<=x[0])||[0,''])[1];
const R=Math.round,dmy=d=>d.split('-').reverse().slice(0,2).join('/');
const ALIAS={'sai gon':'Ho Chi Minh City','sg':'Ho Chi Minh City','hcm':'Ho Chi Minh City','tphcm':'Ho Chi Minh City','tp hcm':'Ho Chi Minh City','tp.hcm':'Ho Chi Minh City','ho chi minh':'Ho Chi Minh City','hn':'Hanoi','dn':'Da Nang'};
async function weather(t,saved,today,get){let p=place(clean(t.normalize('NFC')))||saved;p=ALIAS[C.strip(p).toLowerCase()]||p;if(!p)return{need:1};
 const geo=async x=>(JSON.parse(await get('https://geocoding-api.open-meteo.com/v1/search?count=5&language=vi&name='+E(x))).results||[]);let L=await geo(p);if(!L.length&&C.strip(p)!==p)L=await geo(C.strip(p));if(!L.length)return{text:'Không tìm thấy nơi tên "'+p+'". Thử nhắn: thời tiết Đà Nẵng'};
 L.sort((a,b)=>(b.population||0)-(a.population||0));const g=L.find(x=>x.country_code=='VN'&&(x.population||0)>=(L[0].population||0)/20)||L[0],d=JSON.parse(await get('https://api.open-meteo.com/v1/forecast?latitude='+g.latitude+'&longitude='+g.longitude+'&current=temperature_2m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=10')),D=d.daily,want=C.parse(t,today).date;
 let days=[want||C.iso(today)];if(/cuối tuần|cuoi tuan/i.test(t))days=D.time.filter(x=>[0,6].includes(new Date(x+'T12:00').getDay())).slice(0,2);else if(/tuần (?:này|sau)|mấy ngày/i.test(t)&&!want)days=D.time.slice(0,7);
 const line=x=>{const i=D.time.indexOf(x);return i<0?null:dmy(x)+': '+code(D.weather_code[i])+', '+R(D.temperature_2m_min[i])+' đến '+R(D.temperature_2m_max[i])+'°C, khả năng mưa '+(D.precipitation_probability_max[i]??'?')+'%'},S=days.map(line).filter(Boolean);
 if(!S.length)return{text:'Chỉ dự báo được 10 ngày tới.'};const now=days[0]==C.iso(today)?'Hiện tại '+R(d.current.temperature_2m)+'°C, '+code(d.current.weather_code)+'.\n':'';return{text:g.name+'\n'+now+S.join('\n'),src:'Open-Meteo',place:g.name}}
const un=s=>s.replace(/<!\[CDATA\[|\]\]>/g,'').replace(/&#(\d+);/g,(_,n)=>String.fromCodePoint(+n)).replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&#39;|&apos;/g,"'").replace(/&amp;/g,'&');
async function news(t,now,get){let q=clean(t).replace(r('^(?:cho (?:mình|tao|tôi|tui) (?:biết|xem) )?(?:có )?(?:tin tức|tin (?:mới|nóng|thời sự))(?: (?:mới nhất|gì|hôm nay|về|nhất))*'),'').replace(r(B+'(?:là |đang )?(?:bao nhiêu|thế nào|ra sao|có gì|gì)(?: mới)?(?: (?:vậy|nhỉ|rồi))?'+W),'').trim();
 const L='hl=vi&gl=VN&ceid=VN:vi',x=await get(q?'https://news.google.com/rss/search?q='+E(q+' when:7d')+'&'+L:'https://news.google.com/rss?'+L),f=(i,k)=>un((i.match(new RegExp('<'+k+'[^>]*>([\\s\\S]*?)</'+k+'>'))||[])[1]||'').trim();
 return(x.match(/<item>[\s\S]*?<\/item>/g)||[]).map(i=>{const s=f(i,'source'),h=(now-new Date(f(i,'pubDate')))/36e5;return{title:f(i,'title').replace(new RegExp(' - '+s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'$'),''),source:s,url:f(i,'link'),h,ago:h<1?'vừa xong':h<24?R(h)+' giờ trước':R(h/24)+' ngày trước'}}).filter(i=>i.title&&i.url.startsWith('https://')).sort((a,b)=>q&&r('^giá|^tỷ giá|^tỉ giá|kết quả').test(q)?a.h-b.h:0).slice(0,5)}
async function wiki(q,get){const kw=C.keywords(q),seen=new Set(),out=[];for(const s of[q,kw.join(' '),kw.join(' OR ')]){const P=(JSON.parse(await get('https://vi.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&generator=search&gsrlimit=5&prop=extracts&exintro=1&explaintext=1&exlimit=5&gsrsearch='+E(s))).query||{}).pages||[];
 for(const p of P.sort((a,b)=>a.index-b.index))if(!seen.has(p.title)&&p.extract){seen.add(p.title);out.push({id:out.length,title:p.title,part:0,links:0,body:p.extract.slice(0,4000)})}if(out.length>=5)break}return{idf:{},docs:out.slice(0,8)}}
// Câu nối: "mày kiểm tra đi", "kết quả đâu" -> tra lại câu hỏi ngay trước. c={last,place}: câu hỏi trước, câu thời tiết đang chờ biết nơi ở
const FOLLOW=/^(?:(?:ừ|ờ|ok|được|vậy|thế|thì|mày|bạn|em|giúp|hãy|tự) )*(?:kiểm tra|tra|tìm|check|xem|coi|search|google)(?: (?:cứu|kiếm|giúp|hộ|thử|dùm|giùm|cho|tao|mình|tôi|tui|đi|xem|coi|nào|luôn|ngay|trên|mạng|lại|nhé|với|google|internet|web|nữa))*$|^(?:có )?(?:kết quả|đáp án|câu trả lời)(?: (?:đâu|sao|thế nào|là gì|gì|rồi|đi|vậy|hả|chưa))*$|^(?:xong chưa|sao rồi|đâu rồi|đâu)$/iu;
function plan(t,c){t=t.normalize('NFC').trim();const f=t.replace(/[.,!?…]+/g,' ').replace(/\s+/g,' ').trim();
 if(FOLLOW.test(f))return c.last?{k:kind(c.last)||(ME.test(own(c.last))?'btn':'web'),q:c.last}:{k:'none'};
 const k=kind(t);if(k)return{k,q:t};
 if(c.place&&f.split(' ').length<=7&&!ASK.test(t)&&!NT.test(t)&&!r(B+'(?:thôi|khỏi)'+W).test(t)&&place(t)){const w=C.parse(t,new Date());if(!w.time&&!w.date_text)return{k:'weather',q:c.place+' ở '+t}}
 return null}
// Model hứa đi tra, hoặc đẩy việc tra cho người dùng: app phải tự tra thay
const PUNT=r(B+'(?:sẽ|để mình|đang) (?:[\\p{L}]+ )?(?:tra cứu|tra|kiểm tra|tìm kiếm|tìm)'+W+'|'+B+'(?:nên|hãy|có thể) (?:[\\p{L}]+ )?(?:kiểm tra|tra cứu|xem|theo dõi) (?:[\\p{L}]+ ){0,3}(?:dự báo|trang|website|nguồn|tin tức|bản tin|ứng dụng|app)'+W+'|không (?:có|thể)(?: [\\p{L}]+){0,3} (?:thời gian thực|cập nhật|truy cập|internet)'+W);
const punt=o=>PUNT.test(o.normalize('NFC')),open=t=>{t=t.normalize('NFC');return(ASK.test(t)||HAY.test(t)||r(B+'(?:ai|đâu|nào|vì sao)'+W).test(t))&&!ME.test(own(t))};
const X={plan,punt,open,kind,clean,place,weather,news,wiki};if(typeof module!='undefined')module.exports=X;else g.Web=X})(typeof window!='undefined'?window:globalThis);
