// Gọi app khác. Việc vô hại (mở app, đèn pin, hẹn giờ) làm luôn; việc gửi đi cho người khác thì risk:1, phải hỏi trước.
(function(g){const C=typeof module!='undefined'?require('./core.js'):g.Core,W='(?![\\p{L}\\p{N}_])',r=s=>new RegExp(s,'iu');
const PRE=r('^(?:(?:hãy|làm ơn|giúp(?: (?:mình|tao|tôi|tui|em))?|mày|bạn|nhờ|ê) )+'),POST=r('(?: (?:đi|lên|ra|nhé|nha|giúp|dùm|giùm|hộ|với|cho (?:mình|tao|tôi|tui)|giúp (?:mình|tao|tôi)))+$');
const HOME='đèn(?! pin)|điều hòa|máy lạnh|quạt|ti ?vi|tv|loa|rèm|máy bơm|ổ cắm|bình nóng lạnh|robot hút bụi|cửa cuốn';
function parse(t,now){t=t.normalize('NFC').trim().replace(/[.!?]+$/,'').replace(PRE,'').replace(POST,'').trim();let m;const w=C.parse(t,now||new Date());
 if(m=t.match(r('^(bật|mở|tắt) (?:cái )?đèn pin$')))return{k:'torch',on:!/^tắt/iu.test(m[1])};
 if(m=t.match(r('^(?:hẹn giờ|đếm ngược|đặt (?:hẹn giờ|đồng hồ đếm ngược|timer))(?: trong)? (\\d+) (giây|phút|tiếng|giờ)(?: (rưỡi))?(?: (?:để |cho )?(.+))?$'))){const u=/giây/iu.test(m[2])?1:/phút/iu.test(m[2])?60:3600;return{k:'timer',sec:Math.round((+m[1]+(m[3]?.5:0))*u),label:m[4]||'',say:m[1]+' '+m[2]+(m[3]?' rưỡi':'')}}
 if(m=t.match(r('^(?:gửi|viết|soạn)(?: (?:một|cái))? (?:e-?mail|mail|thư điện tử)(?: (?:cho|tới|đến) (.+?))?(?:\\s*[:,]\\s*| (?:về(?: việc)?|nói(?: là| rằng)?|là|rằng|báo(?: là)?|xin|hỏi|để) )(.+)$')))if(!(w.time||w.date_text)||!r('(?:trước|lúc|vào|nhớ) ').test(t))return{k:'mail',risk:1,to:(m[1]||'').trim(),body:/ xin /iu.test(t)&&!/xin/iu.test(m[2])?'xin '+m[2]:m[2]};
 if(m=t.match(r('^(?:nhắn(?: tin)?|gửi tin nhắn|gửi sms) (?:cho|tới) (.+?)(?:\\s*[:,]\\s*| (?:là|rằng|nói(?: là)?|báo(?: là)?|bảo) )(.+)$')))return{k:'sms',risk:1,to:m[1].trim(),body:m[2]};
 if(w.time||w.date_text)return null;
 if(m=t.match(r('^(?:gọi điện(?: thoại)?|gọi)(?: (?:cho|tới))? (.{2,40})$'))){const x=m[1].trim();if(!r('^(?:là|món|đồ|tên|xe|grab|lại|nhau|ship|dậy)'+W).test(x))return{k:'call',risk:1,to:x}}
 if(m=t.match(r('^(bật|mở|tắt|tăng|giảm|chỉnh) .*?('+HOME+')'+W+'.*$')))return{k:'home',what:t};
 if(m=t.match(r('^(?:mở|phát|bật|nghe|xem)(?: (?:bài hát|bài|nhạc|video|clip|phim))+ ?(.*?)(?: trên youtube)?$'))||(m=t.match(r('^(?:mở|tìm) (.+) trên youtube$'))))return{k:'youtube',q:(m[1]||'nhạc hay').trim()};
 if(r('^(?:check|kiểm tra|xem|đọc|mở|coi)(?: (?:giúp|hộ))? (?:hộp thư|thư|e-?mail|mail|gmail)(?: mới)?$').test(t))return{k:'app',name:'Gmail',note:'Mình chưa đọc được nội dung thư nên mở Gmail cho bạn xem.'};
 if(m=t.match(r('^(?:mở|vào|bật|khởi động)(?: (?:app|ứng dụng))? (.{2,30})$'))){const x=m[1].trim();if(!r('^(?:lại|cửa|mắt|lòng|hàng|tiệm|quán|công ty|tài khoản|lời|bài|file|máy|sách|họp|ghi chú|việc|chai|nắp)'+W).test(x))return{k:'app',name:x}}
 return null}
const X={parse};if(typeof module!='undefined')module.exports=X;else g.Act=X})(typeof window!='undefined'?window:globalThis);
