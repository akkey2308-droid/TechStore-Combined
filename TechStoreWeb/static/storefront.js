/* Automatic storefront motion and the public shopping assistant. */
(()=>{
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
  const revealObserver=new IntersectionObserver(entries=>entries.forEach(entry=>{if(entry.isIntersecting){entry.target.classList.add('reveal-visible');entry.target.classList.remove('reveal-pending');revealObserver.unobserve(entry.target)}}),{threshold:.06});
  function revealSections(){if(reduced.matches)return;document.querySelectorAll('#app .campaign-group, #app > .section, #app .benefits').forEach(el=>{if(el.dataset.reveal)return;el.dataset.reveal='1';el.classList.add('reveal-pending');revealObserver.observe(el)})}
  new MutationObserver(revealSections).observe(document.querySelector('#app'),{childList:true});
  revealSections();
  let heroPaused=false;
  function moveCarousel(section,step){
    const pages=[...section.querySelectorAll('.carousel-page')];if(pages.length<2)return;
    const current=Math.max(0,pages.findIndex(page=>!page.hidden)),next=(current+step+pages.length)%pages.length;
    pages[current].hidden=true;pages[next].hidden=false;
    pages[next].classList.remove('slide-enter');void pages[next].offsetWidth;pages[next].classList.add('slide-enter');
    section.querySelector('.carousel-progress span').textContent=next+1;
  }
  document.addEventListener('click',event=>{
    const button=event.target.closest('[data-carousel]');
    if(button){const section=button.closest('.product-carousel');if(button.dataset.carousel==='pause'){
      const paused=section.dataset.paused==='true';section.dataset.paused=String(!paused);button.textContent=paused?'Ⅱ':'▶';button.setAttribute('aria-label',paused?'Tạm dừng tự chuyển':'Tiếp tục tự chuyển');
    }else moveCarousel(section,button.dataset.carousel==='next'?1:-1)}
    if(event.target.closest('[data-banner]')){const hero=document.querySelector('.hero-copy');if(hero){hero.classList.remove('banner-enter');void hero.offsetWidth;hero.classList.add('banner-enter')}}
    if(event.target.closest('#heroPause')){heroPaused=!heroPaused;const b=document.querySelector('#heroPause');b.textContent=heroPaused?'▶':'Ⅱ';b.setAttribute('aria-label',heroPaused?'Tiếp tục banner':'Tạm dừng banner')}
  });
  new MutationObserver(()=>{const dots=document.querySelector('.hero-dots');if(dots&&!document.querySelector('#heroPause')){const b=document.createElement('button');b.id='heroPause';b.textContent='Ⅱ';b.setAttribute('aria-label','Tạm dừng banner');dots.append(b)}}).observe(document.querySelector('#app'),{childList:true});
  setInterval(()=>{
    if(document.hidden||reduced.matches)return;
    const hero=document.querySelector('.hero');
    if(hero&&!heroPaused&&!hero.matches(':hover,:focus-within')){
      const buttons=[...hero.querySelectorAll('[data-banner]')],current=buttons.findIndex(b=>b.classList.contains('active'));
      buttons[(current+1)%buttons.length]?.click();
    }
  },6000);
  setInterval(()=>{if(document.hidden||reduced.matches)return;document.querySelectorAll('.product-carousel').forEach(section=>{if(section.dataset.paused!=='true'&&!section.matches(':hover,:focus-within'))moveCarousel(section,1)})},8000);

  const widget=document.createElement('div');widget.className='chat-widget';
  widget.innerHTML=`<button class="chat-launcher" id="chatLauncher" aria-controls="customerChat" aria-expanded="false"><span>✦</span> Tư vấn mua hàng</button><section id="customerChat" class="customer-chat" aria-label="Trợ lý mua sắm TechStore" hidden><header class="chat-heading"><div><strong>✦ TechStore Assistant</strong><small>Tư vấn sản phẩm & mua hàng</small></div><button id="chatClose" aria-label="Đóng trò chuyện">×</button></header><div id="chatMessages" class="chat-messages" role="log" aria-live="polite"></div><div class="chat-suggestions"><button data-question="Tư vấn laptop cho học tập">Laptop học tập</button><button data-question="Phí vận chuyển thế nào?">Phí giao hàng</button><button id="chatClear">Xóa hội thoại</button></div><form id="chatForm" class="chat-input"><input id="chatInput" maxlength="1500" placeholder="Bạn cần tìm sản phẩm nào?" aria-label="Nội dung tin nhắn" required autocomplete="off"><button id="chatSend" aria-label="Gửi tin nhắn">Gửi</button></form><p class="chat-disclosure">AI có thể nhầm. Kiểm tra giá tại trang sản phẩm. Tin nhắn được xử lý qua Gemini; không gửi mật khẩu/OTP.</p></section>`;
  document.body.append(widget);
  const panel=widget.querySelector('#customerChat'),launcher=widget.querySelector('#chatLauncher'),messages=widget.querySelector('#chatMessages'),input=widget.querySelector('#chatInput'),sendButton=widget.querySelector('#chatSend');
  let history=[],busy=false;
  try{const saved=JSON.parse(sessionStorage.getItem('tech-chat')||'[]');if(Array.isArray(saved))history=saved.filter(h=>['user','assistant'].includes(h.role)&&typeof h.content==='string'&&h.content.length<=6000).slice(-8)}catch{}
  function bubble(text,role){
    const node=document.createElement('div');node.className='chat-bubble '+role;
    // Only known internal product/order paths become links. Everything else stays plain text.
    const pattern=/\/product\/[a-f0-9]{24}|\/orders\b/g;let cursor=0;
    for(const match of text.matchAll(pattern)){node.append(document.createTextNode(text.slice(cursor,match.index)));const a=document.createElement('a');a.href=match[0];a.textContent=match[0].startsWith('/product/')?'Xem sản phẩm':'Xem đơn hàng';node.append(a);cursor=match.index+match[0].length}
    node.append(document.createTextNode(text.slice(cursor)));messages.append(node);messages.scrollTop=messages.scrollHeight;return node;
  }
  function welcome(){bubble('Chào bạn! Mình có thể giúp tìm sản phẩm, tư vấn theo ngân sách và hướng dẫn đặt hàng. Bạn đang cần thiết bị gì?','assistant')}
  if(history.length)history.forEach(h=>bubble(h.content,h.role));else welcome();
  function toggle(open){panel.hidden=!open;launcher.hidden=open;launcher.setAttribute('aria-expanded',String(open));if(open)input.focus();else launcher.focus()}
  launcher.onclick=()=>toggle(true);widget.querySelector('#chatClose').onclick=()=>toggle(false);
  widget.addEventListener('keydown',e=>{if(e.key==='Escape')toggle(false)});
  async function send(message){if(busy||!message.trim())return;busy=true;sendButton.disabled=true;input.disabled=true;bubble(message,'user');const pending=bubble('Đang tìm thông tin cho bạn…','assistant typing');
    try{const result=await api('/chat',{message,history:history.slice(-8)});pending.remove();bubble(result.answer,'assistant');if(result.notice)bubble(result.notice,'notice');history.push({role:'user',content:message},{role:'assistant',content:result.answer});history=history.slice(-8);sessionStorage.setItem('tech-chat',JSON.stringify(history))}
    catch(error){pending.remove();bubble(error.message,'notice');input.value=message}
    finally{busy=false;sendButton.disabled=false;input.disabled=false;input.focus()}
  }
  widget.querySelector('#chatForm').onsubmit=e=>{e.preventDefault();const value=input.value.trim();input.value='';send(value)};
  widget.querySelectorAll('[data-question]').forEach(b=>b.onclick=()=>send(b.dataset.question));
  widget.querySelector('#chatClear').onclick=()=>{if(busy)return;history=[];sessionStorage.removeItem('tech-chat');messages.replaceChildren();welcome()};
})();
