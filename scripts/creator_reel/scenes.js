// Scene layer for the creator reel (scenes 1-9). Loaded by page.html; only active when CFG.stl (a timeline from style.json "timelines") is set.
// Everything is a pure function of t. Logos and meme are still driven by render() in page.html (the old code), through a synthetic test_timeline.
let TT={},SCN={};
function cardEl(id,x,y,w,h,canvas){const K=CFG.card;if(canvas){h=phoneH(w);const c=document.createElement('div');c.className='abs';c.id=id;c.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;box-shadow:${K.shadow_base};z-index:5;opacity:0;visibility:hidden`;const cv=phoneBuild(c,w,h);document.body.appendChild(c);return{c,cv,ring:null}}const c=document.createElement('div');c.className='abs';c.id=id;c.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;border-radius:${K.radius}px;overflow:hidden;box-shadow:${K.shadow_base};z-index:5;opacity:0;visibility:hidden`;
  let cv=null;if(canvas){cv=document.createElement('canvas');cv.width=w;cv.height=h;cv.style.cssText='position:absolute;left:0;top:0;width:100%;height:100%;display:block';c.appendChild(cv)}
  const ring=document.createElement('div');ring.style.cssText=`position:absolute;left:0;top:0;right:0;bottom:0;border:${K.edge_px}px solid ${K.edge_color};border-radius:${K.radius}px;box-sizing:border-box`;c.appendChild(ring);document.body.appendChild(c);return{c,cv,ring}}
function measureText(txt,font,html){const m=document.createElement('span');m.style.cssText=`position:absolute;visibility:hidden;white-space:nowrap;font:${font}`;if(html)m.innerHTML=txt;else m.textContent=txt;document.body.appendChild(m);const w=m.getBoundingClientRect().width;m.remove();return w}
function mkLabel(id,lines,x,cx,y,tilt,serif,unitGroup){
  const L=CFG.label,fs=L.font_size,lw=Math.max(...lines.map(l=>measureText(l,`800 ${fs}px ${serif}`)));
  const w=Math.round(lw+2*L.pad_x+(x!=null?0:16)),h=Math.round(fs*L.line_height*lines.length+2*L.pad_y+4);
  const lp=paper(id,w,h,L.rip,L.paper,'0 8px 14px rgba(0,0,0,.35)');
  const left=x!=null?x:cx-w/2;lp.wrap.style.left=left+'px';lp.wrap.style.top=y+'px';lp.wrap.style.opacity=0;lp.wrap.style.visibility='hidden';
  const lt=document.createElement('div');lt.className='abs';lt.style.cssText=`left:0;top:0;width:${w}px;height:${h}px;display:flex;align-items:center;justify-content:center;font:800 ${fs}px/${L.line_height} ${serif};color:${L.ink};text-align:center;white-space:nowrap`;
  lt.innerHTML=lines.join('<br>');lp.paper.appendChild(lt);
  const E={el:lp.wrap,kind:'label',unit:id,group:unitGroup||null,fs,margin:true,tilt,w,h};EL[id]=E;return E}
function mkTitle(name,def,serif){
  const T=CFG.title,strips=def.strips,fsz=def.font_size,sh=Math.round(fsz*1.25+2*T.pad_y),pw=def.width,step=sh-T.strip_overlap,totalH=sh+(strips.length-1)*step;
  const Cx=def.cx||CFG.center_x,Cy=def.cy||T.centre_y,top0=Cy-totalH/2,list=[];
  strips.forEach((st,si)=>{
    const tw=measureText(st.text,`800 ${fsz}px ${serif}`);if(tw>pw-2*T.pad_x)throw new Error(`title "${st.text}" is ${tw.toFixed(0)} px wide, max ${pw-2*T.pad_x}`);
    const id=`t_${name}_${si}`,tp=paper(id,pw,sh,{...T.rip,seed:T.rip.seed+si+(name==='rules'?7:0)},T.paper,T.shadow);
    const left=Cx-pw/2,top=top0+si*step;tp.wrap.style.left=left+'px';tp.wrap.style.top=top+'px';tp.wrap.style.transformOrigin='0 0';tp.wrap.style.opacity=0;tp.wrap.style.visibility='hidden';
    const txtLeft=Math.round((pw-tw)/2),txt=document.createElement('div');txt.className='abs';txt.style.cssText=`left:${txtLeft}px;top:${T.pad_y}px;white-space:nowrap;font:800 ${fsz}px/${fsz*1.25}px ${serif};color:${T.ink}`;
    const kw=st.key_word?st.text.indexOf(st.key_word):-1;
    const chars=[...st.text].map((ch,i)=>{const sp=document.createElement('span');sp.textContent=ch;if(kw>=0&&i>=kw&&i<kw+st.key_word.length)sp.style.color=T.key_color;if(st.typed)sp.style.visibility='hidden';txt.appendChild(sp);return sp});
    tp.paper.appendChild(txt);let cur=null,ov=null;if(name==='portfolio'){ov=document.createElement('div');ov.style.cssText='position:absolute;left:0;top:0;right:0;bottom:0;background:rgba(0,0,0,0)';tp.paper.appendChild(ov)}
    if(st.typed){cur=document.createElement('span');cur.style.cssText=`position:absolute;top:${T.pad_y+fsz*0.14}px;width:5px;height:${fsz*0.98}px;background:${T.cursor_color};visibility:hidden`;tp.wrap.appendChild(cur)}
    const E={el:tp.wrap,kind:'title',unit:'title_'+name,fs:fsz,margin:true,ov,chars,cur,txtLeft,typed:st.typed,tilt:st.tilt_deg,hw:pw/2,hh:sh/2,px:Cx-left,py:Cy-top};EL[id]=E;list.push(E)});
  TT[name]=list}
function labelW(lines,serif,slack){const L=CFG.label;return Math.round(Math.max(...lines.map(l=>measureText(l,`800 ${L.font_size}px ${serif}`)))+2*L.pad_x+slack)}
async function initS(cfg,serif,sans){
  const S=cfg.stl,Z=cfg.zones;
  for(const [name,def] of Object.entries(cfg.titles))mkTitle(name,def,serif);
  // pill (scene 9): big paper pill + small line
  {const P=cfg.pill,tw=measureText(P.text,`800 ${P.font_size}px ${serif}`),w=Math.round(tw+2*P.pad_x);if(w>875)throw new Error('pill is '+w+' px wide');
    const d=document.createElement('div');d.className='abs';d.id='pill';d.style.cssText=`left:${cfg.center_x-w/2}px;top:${P.y}px;width:${w}px;height:${P.h}px;border-radius:${P.h/2}px;background:${P.fill};box-shadow:0 14px 26px rgba(0,0,0,.4);display:flex;align-items:center;justify-content:center;font:800 ${P.font_size}px/1 ${serif};color:${P.ink};white-space:nowrap;opacity:0;visibility:hidden;z-index:4`;
    d.innerHTML=P.text.replace('“reel”',`<span style="color:${P.accent};margin-left:.28em">“reel”</span>`);document.body.appendChild(d);EL.pill={el:d,kind:'title',unit:'pill',fs:P.font_size,margin:true,w};
    mkLabel('pillsub',[P.sub.text],null,cfg.center_x,P.sub.y,-1.0,serif)}
  // labels
  const LB=cfg.labels2;
  mkLabel('lab_plan',LB.plan.lines,LB.plan.x,null,LB.plan.y,LB.plan.tilt,serif);
  mkLabel('lab_result',LB.result.lines,null,LB.result.cx,LB.result.y,LB.result.tilt,serif);
  mkLabel('lab_solo',LB.solo.lines,LB.solo.x,null,LB.solo.y,LB.solo.tilt,serif,'row');
  mkLabel('lab_row6',LB.scene6.lines,null,LB.scene6.cx,LB.scene6.y,LB.scene6.tilt,serif,'row');
  for(let i=0;i<3;i++)mkLabel('lab_agent'+i,LB['agent'+i].lines,LB['agent'+i].x,null,LB['agent'+i].y,LB['agent'+i].tilt,serif,'row');
  // scene 8 labels: three row labels on two levels (the three lines are too wide for one level), and the big-screen labels
  {const L8=cfg.labels8;L8.row.forEach((tx,i)=>{const P=L8.row_pos[i],w=labelW([tx],serif,16);mkLabel('lab8_row'+i,[tx],null,P.right!=null?P.right-w/2:P.cx,P.y,P.tilt,serif,'row')});
    L8.agent.forEach((a,i)=>mkLabel('lab8_agent'+i,a.lines,a.x,null,a.y,a.tilt,serif,'row'))}
  // cursor: black arrow with a white outline (hot spot = the tip)
  {const Cu=cfg.cursor,k=Cu.height/36,d=document.createElement('div');d.className='abs';d.id='cursor';d.style.cssText=`left:0;top:0;width:${24*k}px;height:${Cu.height}px;z-index:8;opacity:0;visibility:hidden;filter:drop-shadow(0 4px 6px rgba(0,0,0,.45))`;
    d.innerHTML=`<svg width="${24*k}" height="${Cu.height}" viewBox="0 0 24 36"><path d="M2 2 L2 30 L8.6 24.2 L13 34 L17.2 32 L12.8 22.6 L21 22.4 Z" fill="#000" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"/></svg>`;document.body.appendChild(d);EL.cursor={el:d,kind:'cursor',unit:'cursor',fs:40,margin:true}}
  // reel card (his own reel, muted)
  {const R=Z.reel_card,cd=cardEl('reel',R.cx-R.w/2,R.top,R.w,R.h,true);EL.reel={el:cd.c,kind:'card',unit:'reel',fs:CFG.card.text_size,margin:true,cv:cd.cv,last:-1,keys:cfg.reel_keys,big:true,cur:{w:R.w,h:phoneH(R.w),s0:0,s1:1}}}
  // result card with the real numbers
  {const R=Z.result_card,Rs=cfg.result,cd=cardEl('result',R.cx-R.w/2,R.top,R.w,R.h,false);cd.c.style.background='#14171C';
    const rows=Rs.rows.map(([a,b],i)=>`<div style="position:absolute;left:44px;right:44px;top:${28+i*((R.h-56)/Rs.rows.length)}px;height:${(R.h-56)/Rs.rows.length}px;display:flex;align-items:center;justify-content:space-between;font:800 ${Rs.font_size}px/1 ${sans};color:#F2F4F7;${i?'border-top:2px solid rgba(255,255,255,.14)':''}"><span>${a}</span><span style="color:#7EE2A8">${b}</span></div>`).join('');
    cd.c.insertAdjacentHTML('afterbegin',rows);EL.result={el:cd.c,kind:'card',unit:'result',fs:Rs.font_size,margin:true}}
  // row cards double as the big agent screens (one element per agent: it is the same screen leaving its slot)
  for(let i=0;i<3;i++){const E=EL['card'+i];EL['label'+i].tilt=CFG.label.tilts[i];E.big=false;E.keys=cfg.agents[i].keys;E.cur={w:Z.row_cards.w,h:phoneH(Z.row_cards.w),s0:0,s1:1};E.key=''}
  // ---------- scene 7: iPhone-style frosted glass (the blur of the picture behind is added by the compositor, from the glass mask) ----------
  {const G=cfg.glass,gEl=(id,x,y,w,h,radius)=>{const d=document.createElement('div');d.className='abs glass';d.id=id;d.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;border-radius:${radius}px;opacity:0;visibility:hidden;z-index:6;box-shadow:${G.shadow}`;
      const add=(css,cls)=>{const e=document.createElement('div');e.style.cssText='position:absolute;'+css;if(cls)e.className=cls;d.appendChild(e);return e};
      add(`left:0;top:0;right:0;bottom:0;border-radius:${radius}px`,'gmask');
      add(`left:0;top:0;right:0;height:50%;border-radius:${radius}px ${radius}px 0 0;background:linear-gradient(180deg,rgba(255,255,255,${G.spec_alpha}),rgba(255,255,255,0))`);
      add(`left:0;top:0;right:0;bottom:0;border-radius:${radius}px;border:${G.edge_px}px solid rgba(255,255,255,${G.edge_alpha});box-sizing:border-box`);
      add(`left:${G.edge_px}px;top:${G.edge_px}px;right:${G.edge_px}px;bottom:${G.edge_px}px;border-radius:${radius-G.edge_px}px;border:1px solid rgba(255,255,255,${G.inner_edge_alpha});box-sizing:border-box`);
      const body=add('left:0;top:0;right:0;bottom:0');document.body.appendChild(d);return{d,body}};
    // label capsule "3  Calm and sharp" (no icon)
    {const L=G.label,font=`800 ${L.font_size}px ${sans}`,w1=measureText(L.text[0],font),w2=measureText(L.text[1],font),w=Math.round(w1+L.gap_px+w2+2*L.pad_x),h=Math.round(L.font_size+2*L.pad_y);
      const x=L.cx-w/2,y=L.cy-h/2,o=gEl('glass_label',x,y,w,h,h/2);o.body.style.cssText+=`;display:flex;align-items:center;justify-content:center;gap:${L.gap_px}px;font:${font};color:#fff;white-space:nowrap;line-height:1`;
      o.body.innerHTML=`<span>${L.text[0]}</span><span>${L.text[1]}</span>`;EL.glass_label={el:o.d,kind:'label',unit:'glass_label',fs:L.font_size,margin:true,tilt:0,w,h}}
    // card with three toggle rows
    {const C=G.card,F=cfg.facts,Tg=C.toggle,H=C.rows*C.row_h,x=C.cx-C.w/2,o=gEl('glass_card',x,C.top,C.w,H,C.radius);
      const rows=[['Plan approved',`${F.clips} clips, script locked`],['Checks passed',`${F.overlaps} overlaps, face ${F.face_px} px`],['Render done',`${F.length} s, ${cfg.canvas.width} x ${cfg.canvas.height}`]];const tg=[];
      rows.forEach(([a,b],i)=>{const r=document.createElement('div');r.style.cssText=`position:absolute;left:0;right:0;top:${i*C.row_h}px;height:${C.row_h}px;${i?'border-top:1px solid rgba(255,255,255,.14)':''}`;
        r.innerHTML=`<div style="position:absolute;left:${C.pad_x}px;top:0;height:${C.row_h}px;display:flex;flex-direction:column;justify-content:center;gap:6px;font-family:${sans};color:#fff;white-space:nowrap"><div style="font-weight:800;font-size:${C.title_px}px;line-height:1">${a}</div><div style="font-weight:600;font-size:${C.fact_px}px;line-height:1;color:rgba(255,255,255,.72)">${b}</div></div>`;
        const ty=(C.row_h-Tg.h)/2,tr=document.createElement('div');tr.style.cssText=`position:absolute;right:36px;top:${ty}px;width:${Tg.w}px;height:${Tg.h}px;border-radius:${Tg.h/2}px;background:${Tg.off}`;
        const on=document.createElement('div');on.style.cssText=`position:absolute;left:0;top:0;right:0;bottom:0;border-radius:${Tg.h/2}px;background:${Tg.on};opacity:0`;tr.appendChild(on);
        const tap=document.createElement('div');tap.style.cssText=`position:absolute;left:0;top:${(Tg.h-Tg.knob*1.7)/2}px;width:${Tg.knob*1.7}px;height:${Tg.knob*1.7}px;border-radius:50%;background:rgba(255,255,255,.35);opacity:0`;tr.appendChild(tap);
        const kb=document.createElement('div');kb.style.cssText=`position:absolute;left:6px;top:${(Tg.h-Tg.knob)/2}px;width:${Tg.knob}px;height:${Tg.knob}px;border-radius:50%;background:#fff;box-shadow:0 3px 8px rgba(0,0,0,.35)`;tr.appendChild(kb);r.appendChild(tr);o.body.appendChild(r);tg.push({on,kb,tap})});
      EL.glass_card={el:o.d,kind:'card',unit:'glass_card',fs:C.fact_px,margin:true,tilt:0,tg,H}}
    // app switcher: three phones (plan file, result with real numbers, the new cut) and two ghost trails
    {const Sw=G.switcher,w=Sw.front_w,h=phoneH(w);const R=cfg.result,sw=[];
      for(let i=0;i<3;i++){const cd=cardEl('sw'+i,Sw.front_cx-w/2,Sw.cy-h/2,w,h,true);cd.c.style.zIndex=6;EL['sw'+i]={el:cd.c,kind:'card',unit:'switcher',group:'switcher',fs:CFG.card.text_size,margin:true,cv:cd.cv,last:-1};sw.push(EL['sw'+i])}
      const scr=sw[1].el._ph.scr;sw[1].cv.style.display='none';
      const rowsH=R.rows.map(([a,b],i)=>`<div style="position:absolute;left:22px;right:22px;top:${i*(h-2*sw[1].el._ph.pad)/R.rows.length}px;height:${(h-2*sw[1].el._ph.pad)/R.rows.length}px;display:flex;flex-direction:column;justify-content:center;gap:6px;${i?'border-top:1px solid rgba(255,255,255,.14)':''}"><span style="font:600 26px/1 ${sans};color:rgba(255,255,255,.7)">${a}</span><span style="font:800 54px/1 ${sans};color:#7EE2A8">${b}</span></div>`).join('');
      scr.style.background='#14171C';scr.insertAdjacentHTML('beforeend',rowsH);
      for(let k=0;k<2;k++){const gh=document.createElement('div');gh.className='abs';gh.id='ghost'+k;gh.style.cssText=`left:${Sw.front_cx-w/2}px;top:${Sw.cy-h/2}px;width:${w}px;height:${h}px;border-radius:${Math.round(0.12*(w-28))+14}px;background:rgba(215,222,235,${Sw.ghost_alpha});border:2px solid rgba(255,255,255,.25);z-index:5;opacity:0;visibility:hidden`;document.body.appendChild(gh);EL['ghost'+k]={el:gh,kind:'meta',unit:'ghost'+k,fs:40,margin:false}}}
    // received message bubble with the meme as a thumbnail
    {const B=G.bubble,d=document.createElement('div');d.className='abs';d.id='bubble';d.style.cssText=`left:${B.cx-B.w/2}px;top:${B.cy-B.h/2}px;width:${B.w}px;height:${B.h}px;border-radius:${B.radius}px;background:${B.color};box-shadow:0 10px 24px rgba(0,0,0,.35);opacity:0;visibility:hidden;z-index:6`;
      d.innerHTML=`<img src="${cfg.data.meme}" style="position:absolute;left:${B.pad}px;top:${B.pad}px;width:${B.w-2*B.pad}px;height:${B.h-2*B.pad}px;border-radius:${B.thumb_radius}px;object-fit:cover;display:block"><svg width="34" height="30" viewBox="0 0 34 30" style="position:absolute;left:-14px;bottom:0"><path d="M34 0 L34 30 C20 30 8 26 0 30 C10 24 12 12 14 0 Z" fill="${B.color}"/></svg>`;
      document.body.appendChild(d);EL.bubble={el:d,kind:'card',unit:'bubble',fs:40,margin:true,tilt:0}}}
}
function lerp(a,b,u){return a+(b-a)*u}
function animTitle(list,D,t,seed){
  const M=CFG.motion.title,p=ph(t,D.in,M.in_dur,D.out,M.out_dur);let op=0,sc=1,dy=0;
  if(p.phase!=='pre'&&p.phase!=='gone'){const e=ease(M.in_ease,p.uin);op=e;dy=M.slide_px*(1-e);if(p.uout>0){op=1;sc=1-ease(M.out_ease,p.uout)}}
  const id=p.phase==='hold'?idleAt([D.in+0.5,D.out-0.1],t,seed):{r:0,y:0},vis=op>0.001,ts=D.in+0.3,td=0.6,sig={};
  list.forEach((E,si)=>{E.el.style.opacity=op;E.el.style.visibility=vis?'visible':'hidden';
    E.el.style.transform=`translate(0px,${(id.y+dy).toFixed(3)}px) translate(${E.px}px,${E.py}px) scale(${sc.toFixed(5)}) translate(${-E.px}px,${-E.py}px) translate(${E.hw}px,${E.hh}px) rotate(${(E.tilt+id.r).toFixed(4)}deg) translate(${-E.hw}px,${-E.hh}px)`;
    let s=[PHN[p.phase]];
    if(E.typed){const N=E.chars.length,cnt=typedCount(t,N,{type_start:ts,type_dur:td});E.chars.forEach((c,i)=>c.style.visibility=i<cnt?'visible':'hidden');
      const showCur=vis&&p.uout===0&&t>=ts-0.1&&t<ts+td+0.5&&(cnt<N||Math.floor((t-ts)*2.5)%2===0);E.cur.style.visibility=showCur?'visible':'hidden';
      if(showCur){let x=E.txtLeft;if(cnt>0){let w=0;for(let i=0;i<cnt;i++)w+=E.chars[i].offsetWidth;x=E.txtLeft+w+2}E.cur.style.left=x+'px'}s=[PHN[p.phase],cnt,showCur?1:0]}
    sig[E.el.id]={sig:s,phase:p.phase}});return sig}
function animLabel(E,inT,outT,t,idleWin,seed,slide){
  const MR=CFG.motion.row,p=ph(t,inT,MR.label_in_dur,outT,MR.label_out_dur);let op=0,sc=1,sy=0;
  if(p.phase!=='pre'&&p.phase!=='gone'){const e=ease(MR.in_ease,p.uin);sy=(slide||0)*(1-e);sc=MR.label_from_scale+(1-MR.label_from_scale)*e;op=clamp(p.uin/0.3);if(p.uout>0){op=1;sc*=1-ease(MR.label_out_ease,p.uout)}}
  const id=p.phase==='hold'?idleAt(idleWin,t,seed):{r:0,y:0};
  apply(E.el,op,`translate(0px,${(id.y+sy).toFixed(3)}px) rotate(${(E.tilt+id.r).toFixed(4)}deg) scale(${sc.toFixed(5)})`);return{sig:[PHN[p.phase]],phase:p.phase}}
function drawSlice(E,fr,fi,s0,s1,w,h){
  const Pd=E.el._ph.pad,W=Math.max(2,Math.round(w)-2*Pd),H=Math.max(2,Math.round(h)-2*Pd),key=fi+'|'+W+'|'+H+'|'+s0.toFixed(4)+'|'+s1.toFixed(4);if(E.key===key)return;E.key=key;
  if(E.cv.width!==W)E.cv.width=W;if(E.cv.height!==H)E.cv.height=H;
  const im=fr[fi],cx=E.cv.getContext('2d');cx.drawImage(im,0,s0*im.naturalHeight,im.naturalWidth,(s1-s0)*im.naturalHeight,0,0,W,H)}
function phoneAnim(E,t,inT,outT,sign,mc){ // turned in, eases to the front, slow sway, one glint along the rim, far side shaded; returns the 3D part of the transform
  const Ph=CFG.phone,P=E.el._ph,e=ease('out_soft',clamp((t-inT)/Ph.yaw_enter_dur));let yaw=sign*Ph.yaw_enter_deg*(1-e),pitch=0;
  const env=sstep(inT+Ph.yaw_enter_dur,inT+Ph.yaw_enter_dur+0.4,t)*(outT==null?1:1-sstep(outT-0.2,outT,t)),ph0=2*Math.PI*(t-inT)/Ph.sway_period_s+sign,A=lerp(Ph.yaw_sway_deg,Ph.zoom_sway_deg,mc||0);
  yaw+=env*A*Math.sin(ph0);pitch=env*Ph.pitch_sway_deg*Math.sin(ph0+1.3);
  const u=(t-(inT+Ph.glint_delay))/Ph.glint_dur;if(u>0&&u<1){P.glint.style.opacity=(0.9*Math.sin(Math.PI*u)).toFixed(3);P.glint.style.backgroundPosition=(100-100*u).toFixed(2)+'% 0'}else P.glint.style.opacity=0;
  const a=Ph.far_shade_max*clamp(Math.abs(yaw)/Ph.yaw_enter_deg);P.shade.style.opacity=1;P.shade.style.background=`linear-gradient(${yaw>0?'270deg':'90deg'},rgba(0,0,0,${a.toFixed(3)}),rgba(0,0,0,0) 75%)`;
  return ` perspective(${Ph.focal_px}px) rotateY(${yaw.toFixed(3)}deg) rotateX(${pitch.toFixed(3)}deg)`}
function riseSimple(E,S,M,t,frames,seed,drift,sign){ // card that rises from behind the person, holds (idle sway), sinks back
  const p=ph(t,S.in,M.in_dur,S.out,M.out_dur),r=riseCard(p,M),id=p.phase==='hold'?idleAt([S.in+M.in_dur,S.out],t,seed||2.1):{r:0,y:0};
  const hu=drift?clamp((t-(S.in+M.in_dur))/(S.out-(S.in+M.in_dur))):0,dsc=1+(drift||0)*hu;apply(E.el,r.op,`translate(0px,${(r.ty+id.y).toFixed(3)}px) rotate(${id.r.toFixed(4)}deg) scale(${dsc.toFixed(5)})`+(E.el._ph&&r.op>0?phoneAnim(E,t,S.in,S.out,sign||1,0):''));let fi=-1;
  if(frames){fi=Math.max(0,Math.min(frames.length-1,Math.floor(Math.max(0,t-S.in)*CFG.media.frame_fps)));drawFrame(E,frames,fi)}return{sig:[PHN[p.phase],fi],phase:p.phase}}
function renderS(t){
  const out=render(t),S=CFG.stl,MO=CFG.motion,Z=CFG.zones;
  // titles
  for(const [name,list] of Object.entries(TT)){const D=S.titles&&S.titles[name]||{in:9999,out:10000};Object.assign(out,animTitle(list,D,t,name==='rules'?0.9:0.3))}
  // pill
  {const P=S.pill||{in:9999,out:10000},M=MO.title,p=ph(t,P.in,M.in_dur,P.out,M.out_dur);let op=0,sc=1,dy=0;
    if(p.phase!=='pre'&&p.phase!=='gone'){const e=ease(M.in_ease,p.uin);op=e;dy=M.slide_px*(1-e);if(p.uout>0){op=1;sc=1-ease(M.out_ease,p.uout)}}
    const id=p.phase==='hold'?idleAt([P.in+0.5,P.out-0.1],t,1.3):{r:0,y:0};apply(EL.pill.el,op,`translate(0px,${(dy+id.y).toFixed(3)}px) rotate(${(-1.2+id.r).toFixed(4)}deg) scale(${sc.toFixed(5)})`);
    out.pill={sig:[PHN[p.phase]],phase:p.phase};out.pillsub=animLabel(EL.pillsub,P.in+0.15,P.out,t,[P.in+0.6,P.out-0.1],2.2)}
  // reel (scene 1), plan (scene 2a), result (scene 2b)
  out.reel=riseSimple(EL.reel,S.reel||{in:9999,out:10000},MO.card,t,CLIPFR['reel-playing'],2.1,MO.card.drift_scale,1);
  out.plan=riseSimple(EL.plan,S.plan||{in:9999,out:10000},MO.card,t,CLIPFR['plan-file'],null,null,-1);
  {const Pl=S.plan;out.lab_plan=Pl?animLabel(EL.lab_plan,Pl.label.in,Pl.label.out,t,[Pl.label.in+0.4,Pl.label.out-0.1],3.3):animLabel(EL.lab_plan,9999,10000,t)}
  out.result=riseSimple(EL.result,S.result||{in:9999,out:10000},MO.card,t,null);
  {const Rs=S.result;out.lab_result=Rs?animLabel(EL.lab_result,Rs.label.in,Rs.label.out,t,[Rs.label.in+0.4,Rs.label.out-0.1],4.4):animLabel(EL.lab_result,9999,10000,t)}
  // phone screens: row slots, shuffle (the same screen grows, tilts and lands behind the head), solo big screen
  const R0=Z.row_cards,span=3*R0.w+2*R0.gap,x0=CFG.center_x-span/2,BG=Z.big,SH=CFG.shuffle,MR=MO.row;
  const rowCfg=[S.row,S.row6,S.row8].filter(c=>c&&t>=c.in-0.01&&t<=c.out+0.7)[0]||null,solo=S.solo&&t>=S.solo.in-0.01&&t<=S.solo.out+0.5?S.solo:null;
  const A=(rowCfg&&rowCfg.agents_key)?CFG[rowCfg.agents_key]:(S.agents_key?CFG[S.agents_key]:CFG.agents);
  let dimEnv=0;if(rowCfg&&rowCfg.shuffles){const g0=rowCfg.shuffles[0].grow,sl=rowCfg.shuffles[rowCfg.shuffles.length-1];dimEnv=sstep(g0,g0+0.2,t)*(1-sstep(sl.shrink,sl.shrink+0.3,t))}
  for(let i=0;i<3;i++){
    const E=EL['card'+i],ag=A[i],fr=CLIPFR[ag.clip],Hr=phoneH(R0.w),Hb=phoneH(BG.w),slot={cx:x0+i*(R0.w+R0.gap)+R0.w/2,cy:R0.y+Hr/2,w:R0.w,h:Hr},big={cx:BG.cx,cy:BG.top+Hb/2,w:BG.w,h:Hb};
    let op=0,ty=0,m=0,phase='pre',clipT=0,idl={r:0,y:0},inRef=9999,outRef=null;
    if(solo&&solo.agent===i){const M=MO.card,p=ph(t,solo.in,M.in_dur,solo.out,M.out_dur),r=riseCard(p,M);op=r.op;ty=r.ty;m=1;phase=p.phase;inRef=solo.in;outRef=solo.out;clipT=ag.key_t+(t-(solo.in+solo.out)/2);if(p.phase==='hold')idl=idleAt([solo.in+M.in_dur,solo.out],t,3.7+i)}
    else if(rowCfg){const inT=rowCfg.in+i*MR.stagger,outT=rowCfg.out+i*MR.out_stagger,p=ph(t,inT,MR.in_dur,outT,MR.out_dur),r=riseCard(p,MR);op=r.op;ty=r.ty;phase=p.phase;clipT=t-inT;inRef=inT;outRef=outT;
      const sh=(rowCfg.shuffles||[]).find(s=>s.agent===i);
      if(sh){const gd=SH.grow_dur,sd=SH.shrink_dur;
        if(t>=sh.grow&&t<sh.grow+gd)m=ease('overshoot_small',(t-sh.grow)/gd);else if(t>=sh.grow+gd&&t<sh.shrink)m=1;else if(t>=sh.shrink&&t<sh.shrink+sd)m=1-ease('in_out',(t-sh.shrink)/sd);
        clipT=ag.key_t+(t-(sh.grow+gd+(sh.shrink-sh.grow-gd)/2));
        if(m>=0.999&&t<sh.shrink)idl=idleAt([sh.grow+gd,sh.shrink],t,3.7+i);}
      if(m===0&&p.phase==='hold'){idl=idleAt(rowCfg.idle,t,3.1+i);idl.r=0}}   // the row spans 874 of the 875 px between the side margins, so slot cards only sway up and down
    const mc=clamp(m,0,1);if(rowCfg&&!solo&&dimEnv>0&&m<1)op*=1-(1-SH.dim_to)*dimEnv*(1-mc);
    const w=lerp(slot.w,big.w,m),h=lerp(slot.h,big.h,m),cx=lerp(slot.cx,big.cx,m),cy=lerp(slot.cy,big.cy,m),tilt=ag.tilt_deg*mc;
    const s0=0,s1=1;
    const fi=Math.max(0,Math.min(fr.length-1,Math.floor(Math.max(0,clipT)*CFG.media.frame_fps)));
    E.el.style.left=(cx-w/2)+'px';E.el.style.top=(cy-h/2)+'px';E.el.style.width=w+'px';E.el.style.height=h+'px';E.el.style.zIndex=m>0.001?7:5;
    apply(E.el,op,`translate(0px,${(ty+idl.y).toFixed(3)}px) rotate(${(tilt+idl.r).toFixed(4)}deg)`+(op>0?phoneAnim(E,t,inRef,outRef,[1,-1,1][i],mc):''));
    if(op>0.001)drawSlice(E,fr,fi,s0,s1,w,h);
    E.keys=ag.keys;E.clipT=clipT;E.big=m>0.001;E.cur={w:E.el.offsetWidth,h:E.el.offsetHeight,s0,s1};
    out['card'+i]={sig:[PHN[phase],Math.round(m*1000),fi],phase:m>0.001&&m<0.999?'in':phase};
    // labels: row labels above the slots, one agent label beside the big screen
    const lw=rowCfg&&rowCfg.label_window,sh2=rowCfg&&rowCfg.shuffles&&rowCfg.shuffles.find(s=>s.agent===i),s8=!!(S.labels8||(rowCfg&&rowCfg.labels8));
    for(const [id,on] of [['label'+i,!s8],['lab8_row'+i,s8]])out[id]=on&&lw&&!solo?animLabel(EL[id],lw[0]+i*MR.stagger+MR.label_delay,lw[1],t,rowCfg.idle,4.1+i):animLabel(EL[id],9999,10000,t);
    for(const [id,on] of [['lab_agent'+i,!s8],['lab8_agent'+i,s8]])out[id]=on&&sh2?animLabel(EL[id],sh2.grow+0.3,sh2.shrink,t,[sh2.grow+0.7,sh2.shrink-0.1],5.1+i,28):animLabel(EL[id],9999,10000,t);
  }
  out.lab_solo=S.solo?animLabel(EL.lab_solo,S.solo.label.in,S.solo.label.out,t,[S.solo.label.in+0.4,S.solo.label.out-0.1],6.2):animLabel(EL.lab_solo,9999,10000,t);
  out.lab_row6=S.row6?animLabel(EL.lab_row6,S.row6.label.in,S.row6.label.out,t,[S.row6.label.in+0.4,S.row6.label.out-0.1],7.3):animLabel(EL.lab_row6,9999,10000,t);
  // ---------- scene 7 ----------
  {const Gs=S.glass;
    out.glass_label=Gs?animLabel(EL.glass_label,Gs.label.in,Gs.label.out,t,[Gs.label.in+0.5,Gs.label.out-0.1],8.8):animLabel(EL.glass_label,9999,10000,t);
    out.glass_card=Gs?animLabel(EL.glass_card,Gs.card.in,Gs.card.out,t,[Gs.card.in+0.5,Gs.card.out-0.1],9.9):animLabel(EL.glass_card,9999,10000,t);
    {const E=EL.glass_card,T=CFG.glass.card.toggle,tgs=Gs?Gs.card.toggles:[9999,9999,9999],sg=[];E.tg.forEach((o,i)=>{const f=ease('out_soft',clamp((t-tgs[i])/T.flip_dur)),tu=clamp((t-tgs[i])/T.tap_dur);
        o.on.style.opacity=f;o.kb.style.left=(6+f*(T.w-T.knob-12))+'px';o.tap.style.left=(6+f*(T.w-T.knob-12)-(T.knob*0.7)/2)+'px';o.tap.style.opacity=t>=tgs[i]&&tu<1?0.9*(1-tu):0;o.tap.style.transform=`scale(${(0.8+0.5*tu).toFixed(3)})`;sg.push(Math.round(f*50),Math.round(tu*20))});
      if(out.glass_card)out.glass_card.sig=out.glass_card.sig.concat(sg)}
    // app switcher
    {const Sw=CFG.glass.switcher,D=Gs?Gs.switcher:{in:9999,swipe:9999,out:10000},w=Sw.front_w,h=phoneH(w),pitch=Sw.front_cx-Sw.left_cx,slot=[Sw.left_cx,Sw.front_cx,Sw.right_cx],scl=[Sw.side_scale,1,Sw.side_scale];
      const sAt=(tt)=>ease('in_out',clamp((tt-D.swipe)/Sw.swipe_dur));
      const state=(i,tt)=>{const s=sAt(tt);if(i===0)return{x:lerp(slot[0],slot[0]-pitch,s),sc:lerp(scl[0],0.72,s),op:1-clamp(s*4)};if(i===1)return{x:lerp(slot[1],slot[0],s),sc:lerp(1,scl[0],s),op:1};return{x:lerp(slot[2],slot[1],s),sc:lerp(scl[2],1,s),op:1}};
      const frames=[CLIPFR['plan-file'],null,CLIPFR['repo-render']];
      for(let i=0;i<3;i++){const E=EL['sw'+i],p=ph(t,D.in+i*0.05,0.28,D.out+i*0.03,0.18),st=state(i,t);let op=0,pop=1;
        if(p.phase!=='pre'&&p.phase!=='gone'){const e=ease('overshoot_small',p.uin);pop=0.7+0.3*e;op=clamp(p.uin/0.4)*st.op;if(p.uout>0){const eo=ease('in_soft',p.uout);pop*=1-eo;op*=1-clamp(p.uout/0.8)}}
        apply(E.el,op,`translate(${(st.x-Sw.front_cx).toFixed(2)}px,0px) scale(${(st.sc*pop).toFixed(4)})`);
        let fi=-1;if(frames[i]&&op>0.001){fi=Math.max(0,Math.min(frames[i].length-1,Math.floor(Math.max(0,t-D.in)*CFG.media.frame_fps)));drawSlice(E,frames[i],fi,0,1,w,h)}
        out['sw'+i]={sig:[PHN[p.phase],Math.round(st.x),Math.round(st.sc*100),fi],phase:p.phase}}
      // ghost trails behind the two phones that move to the front and to the left (22 percent)
      [[2,1],[1,2]].forEach(([ph0,k],gi)=>{const lag=Sw.ghost_lag_s*(gi+1),tt=t-lag,s=sAt(tt),G=EL['ghost'+gi],st=state(ph0,tt),on=Gs&&t>=D.swipe&&t<D.swipe+Sw.swipe_dur+lag+0.05,gate=(1-Math.abs(2*s-1)**2);
        apply(G.el,on?Math.max(0,gate):0,`translate(${(st.x-Sw.front_cx).toFixed(2)}px,0px) scale(${st.sc.toFixed(4)})`);out['ghost'+gi]={sig:[on?Math.round(st.x):-1,on?Math.round(gate*50):0],phase:on?'hold':'gone'}})}
    out.bubble=Gs?animLabel(EL.bubble,Gs.bubble.in,Gs.bubble.out,t,[Gs.bubble.in+0.4,Gs.bubble.out-0.1],11.1):animLabel(EL.bubble,9999,10000,t)}
  // scene 9: the Portfolio box (serif title box) is hovered and pressed by a cursor
  {const Pf=S.portfolio,Cu=CFG.cursor,E=TT.portfolio&&TT.portfolio[0],C=EL.cursor;
    if(E){let lift=0,sc=1,dim=0;if(Pf){lift=Cu.hover_lift_px*sstep(Pf.land,Pf.land+0.12,t);const pu=sstep(Pf.press,Pf.press+0.06,t);sc=1-(1-Cu.press_scale)*pu;dim=Cu.press_dim*pu}
      E.el.style.filter=`drop-shadow(0 ${(14+lift*1.4).toFixed(2)}px ${(26+lift*1.8).toFixed(2)}px rgba(0,0,0,${(0.38+lift*0.012).toFixed(3)}))`;
      E.el.style.transform+=` translate(${E.hw}px,${E.hh}px) scale(${sc.toFixed(4)}) translate(${-E.hw}px,${-E.hh}px) translate(0px,${(-lift).toFixed(2)}px)`;E.ov.style.background=`rgba(0,0,0,${dim.toFixed(3)})`;
      if(out[E.el.id])out[E.el.id].sig.push(Math.round(lift*10),Math.round(sc*1000))}
    if(C){const D=S.titles&&S.titles.portfolio||{in:9999,out:10000},p=ph(t,D.in,Cu.glide_dur,D.out,0.1);let op=0,sc=1,x=Cu.start[0],y=Cu.start[1];
      if(p.phase!=='pre'&&p.phase!=='gone'){const u=ease('out_soft',clamp((t-D.in)/Cu.glide_dur)),c=Cu.control,P0=Cu.start,P1=Cu.land_tip;x=(1-u)*(1-u)*P0[0]+2*(1-u)*u*c[0]+u*u*P1[0];y=(1-u)*(1-u)*P0[1]+2*(1-u)*u*c[1]+u*u*P1[1];op=clamp((t-D.in)/Cu.fade_in);if(p.uout>0){op=1;sc=1-ease('in_soft',p.uout)}}
      const k=Cu.height/36;C.el.style.left=(x-2*k)+'px';C.el.style.top=(y-2*k)+'px';C.el.style.transformOrigin=`${2*k}px ${2*k}px`;apply(C.el,op,`scale(${sc.toFixed(4)})`);out.cursor={sig:[PHN[p.phase],Math.round(x),Math.round(y)],phase:p.phase}}}
  return out}
