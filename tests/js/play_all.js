/* Plays every lesson of the path in one direction (argument: 'en' = learns English, 'luo' = learns Dholuo) and reports anomalies. */
(async (d)=>{
  const out={units:0,ex:0,types:{},anom:[],perStage:{},lens:{}};
  ctx={av:'🦁',name:'T'}; mkP(d, d==='en'?'A':'C'); S.set.openAll=true;
  const us=PATH.filter(u=>d==='en'||!['A','B','B2'].includes(u.stage));
  for(const u of us){
    if(u.kind==='D'){go('dlg',{u,n:1}); for(let i=0;i<u.ids.length;i++){ctx.n++;render()} }
    if(u.kind==='ST'){go('story',{u,tr:true})}
    const q=sessionFor(u); out.lens[u.stage]=(out.lens[u.stage]||[]).concat([q.length]); if(!q.length){out.anom.push('empty '+u.id);continue}
    startSession(u,q); out.units++; let g=0;
    while(view==='ses'&&g++<400){ const ex=cur(); out.ex++; out.types[ex.t]=(out.types[ex.t]||0)+1; const wrong=Math.random()<.15;
      if(ex.t==='pick'){ const st=ex.st;
        if(st.opts.length<2) out.anom.push('few opts '+u.id+' '+ex.it.id+' '+ex.mode);
        if(!val(ex.it,st.b)) out.anom.push('empty ans '+u.id+' '+ex.it.id+' '+ex.mode);
        if(['t','n','p'].includes(st.a)&&!val(ex.it,st.a)) out.anom.push('empty prompt '+u.id+' '+ex.it.id+' '+ex.mode);
        let i=st.opts.findIndex(o=>val(o,st.b)===val(ex.it,st.b)); if(wrong) i=(i+1)%st.opts.length; X.pick(i); clearTimeout(ses.timer); exDone(val(st.opts[i],st.b)===val(ex.it,st.b)); }
      else if(ex.t==='q'){ X.q(ex.st.opts.indexOf(ex.a)); clearTimeout(ses.timer); exDone(true); }
      else if(ex.t==='arr'){ const st=ex.st; if(!st.parts.length||st.parts.some(x=>!x)) out.anom.push('arr empty '+u.id+' '+ex.it.id);
        if(st.tiles.length<st.parts.length) out.anom.push('arr tiles '+ex.it.id);
        const used=new Set(); for(const part of st.parts){ const k=st.tiles.findIndex((t,j)=>t===part&&!used.has(j)); if(k<0){out.anom.push('arr missing tile '+ex.it.id+' '+part);break;} used.add(k); X.arrIn(k); }
        clearTimeout(ses.timer); if(view==='ses'&&cur()===ex) exDone(true); }
      else if(ex.t==='match'){ const st=ex.st; st.L.forEach((it,i)=>{X.mL(i); X.mR(st.R.findIndex(r=>r.id===it.id))}); clearTimeout(ses.timer); if(view==='ses'&&cur()===ex) exDone(true); }
      else if(ex.t==='type'){ $('tin').value=tText(ex.it); X.type(); }
      else if(ex.t==='say'){ X.sayNext(); }
      else if(ex.t==='ch'){ const opts=ex.kind==='first'?ex.opts.map(o=>({v:o.id})):ex.opts; if(opts.length<2) out.anom.push('ch few '+u.id+' '+ex.kind);
        const i=opts.findIndex(o=>o.v===ex.ans); if(i<0) out.anom.push('ch no ans '+u.id); if(new Set(opts.map(o=>o.v)).size!==opts.length) out.anom.push('ch dup '+u.id+' '+ex.kind);
        X.ch(i); clearTimeout(ses.timer); exDone(true); }
      else if(ex.t==='find'){ const n=ex.cells.filter(c=>c===ex.l).length; if(n<1) out.anom.push('find none '+u.id);
        ex.cells.forEach((c,i)=>{ if(c===ex.l) X.find(i); }); clearTimeout(ses.timer); if(view==='ses'&&cur()===ex) exDone(true); }
      else if(ex.t==='blend'){ ex.vs.forEach(v=>X.blend(v)); if(!sylItem(ex.c+ex.vs[0])) out.anom.push('blend syl missing '+ex.c+ex.vs[0]); exDone(true,false); }
      else if(ex.t==='kb'){ const tg=LG(luoOf(ex.it)); if(tg.some(g=>!ex.keys.includes(g))) out.anom.push('kb key missing '+u.id+' '+luoOf(ex.it)); tg.forEach(g=>X.kb(g)); clearTimeout(ses.timer); if(view==='ses'&&cur()===ex) exDone(true); }
      else if(ex.t==='tf'){ X.tf(ex.truth); clearTimeout(ses.timer); exDone(true); }
      else if(ex.t==='write'){ const L=ex.shape?hwLayout(ex.shape):hwLayout(ex.text); if(!L.strokes.length) out.anom.push('write no strokes '+u.id+' '+ex.text);
        [...(ex.text||'')].forEach(c=>{ if(!ex.shape && c!==' ' && !HW[c]) out.anom.push('no glyph '+JSON.stringify(c)+' in '+ex.text); }); exDone(true,false); }
      else exDone(true,false);
    }
    if(view!=='res') out.anom.push('not finished '+u.id+' view='+view);
  }
  Object.keys(out.lens).forEach(k=>{const a=out.lens[k];out.lens[k]=Math.min(...a)+'-'+Math.max(...a)});
  const st={}; PATH.forEach(u=>st[u.stage]=(st[u.stage]||0)+1); out.perStage=st;
  return JSON.stringify(out);
})
