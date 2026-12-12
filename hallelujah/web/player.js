/* global notes */
'use strict';

const $ = s => document.querySelector(s);
const buttons = [...document.querySelectorAll('nav button')];
const icon = name => '<svg aria-hidden="true"><use href="#' + name + '"/></svg>';
const pressed = (button, value) => button.setAttribute('aria-pressed',String(value));
const lessons = [
  {
    hash:'harmony', title:'Hold one pitch', duration:4,
    cue:'Sing B♭3 on “oo” as the chord changes. Mute the upper part and fill it in yourself.',
    tip:'B♭ is the fifth of E♭ major and the minor third of G minor. Listen for the change in color.',
    voices:[[1,'Upper','red'],[2,'Lead','amber'],[3,'Bass','green']]
  },
  {
    hash:'handoff', title:'Pass the lead', duration:4,
    cue:'Follow the bass in groups of three. Sing a short “ah” on count 4 of each bar.',
    tip:'Scott to Avi · Keep the lead connected while the shorter replies fall between bass notes.',
    voices:[[2,'Lead','amber'],[0,'High reply','red'],[1,'Low reply','blue'],[3,'Bass','green']]
  },
  {
    hash:'timing', title:'Time the pickup', duration:4.5,
    cue:'Start on D4 just ahead of the chord. Pass lightly through E♭4 and land on F4 with the bass.',
    tip:'Avi to Kirstin · The first half-second is stretched on the chart to show the pickup.',
    voices:[[0,'Lead','amber'],[2,'Harmony','red'],[3,'Bass','green']]
  },
  {
    hash:'phrasing', title:'Shape the release', duration:4,
    cue:'Compare the two lead takes. Swell on F4, taper G4 and leave room for a breath.',
    tip:'Kirstin to Mitch · Solo the lead to hear the difference.',
    voices:[[0,'Lead','amber'],[1,'Harmony','red'],[3,'Bass','green']]
  }
];
const slider = $('#time'), play = $('#playButton');
const pitch = m => ['C','D♭','D','E♭','E','F','G♭','G','A♭','A','B♭','B'][m%12] + (Math.floor(m/12)-1);
let index=0, lesson=lessons[0], offset=0, loop=true, solo=null, even=false;
const muted = new Set();
let ctx, running=false, starting=false, runId=0, zero=0, tracks=[], heads=[];
const audioFiles=new Map();

// All voices of one pass use a shared audio clock and identical loop endpoints.
function loadTrack(key) {
  if (!audioFiles.has(key)) {
    const req = fetch('./audio/'+key+'.wav').then(resp => {
      if (!resp.ok) throw Error('Audio unavailable');
      return resp.arrayBuffer();
    }).then(data => ctx.decodeAudioData(data)).catch(err => {
      audioFiles.delete(key);
      throw err;
    });
    audioFiles.set(key, req);
  }
  return audioFiles.get(key);
}
function audible(id) { return solo===null ? !muted.has(id) : solo===id; }
function current() {
  if (!running) return offset;
  const sec = Math.max(0,ctx.currentTime-zero);
  return loop ? sec % lesson.duration : Math.min(sec,lesson.duration);
}
function playLabel() {
  const on = running || starting;
  play.innerHTML=icon(on?'pause':'play');
  play.title=on?'Pause':'Play';
  play.setAttribute('aria-label',play.title);
  play.setAttribute('aria-busy',String(starting));
}
function stop() {
  offset=current();
  ++runId;
  running=starting=false;
  tracks.forEach(({src,volume})=>{
    const t=ctx.currentTime;
    volume.gain.setTargetAtTime(0,t,.004);
    src.stop(t+.022);
  });
  tracks=[];
  playLabel();
}
async function begin() {
  const ticket=++runId;
  if (offset>=lesson.duration-.001) offset=0;
  starting=true;
  playLabel();
  $('#message').textContent='';
  try {
    if (!ctx) ctx=new (window.AudioContext || window.webkitAudioContext)();
    const ready=ctx.resume();
    const parts=lesson.voices.map(([id])=>({id,key:(index+1)+'-'+(even && id===0?'even':id)}));
    const [buffers]=await Promise.all([Promise.all(parts.map(v=>loadTrack(v.key))),ready]);
    if (runId!==ticket) return;
    const at=ctx.currentTime+.025;
    zero=at-offset;
    parts.forEach(({id},k)=>{
      const src=ctx.createBufferSource(), volume=ctx.createGain();
      src.buffer=buffers[k];
      src.loop=loop;
      src.loopStart=0;
      src.loopEnd=lesson.duration;
      src.connect(volume).connect(ctx.destination);
      volume.gain.setValueAtTime(0,at);
      volume.gain.linearRampToValueAtTime(audible(id)?1:0,at+.007);
      if(loop) src.start(at,offset);
      else src.start(at,offset,lesson.duration-offset);
      tracks.push({src,volume,id});
    });
    starting=false;
    running=true;
    playLabel();
    const animate=()=>{
      if (ticket!==runId) return;
      if (!loop && current()>=lesson.duration) {stop();offset=0;}
      paint();
      if (running) requestAnimationFrame(animate);
    };
    animate();
  } catch(e) {
    if(ticket!==runId) return;
    stop();
    $('#message').textContent='Couldn’t start the audio. Check your connection and press Play to retry.';
  }
}
function replayAt(seconds) {
  const active=running||starting;
  stop();
  offset=Math.max(0,Math.min(seconds,lesson.duration));
  paint();
  if(active) begin();
}
function mix() {
  tracks.forEach(({id,volume})=>volume.gain.setTargetAtTime(audible(id)?1:0,ctx.currentTime,.012));
  lesson.voices.forEach(([id,name])=>{
    const row=$('#part'+id), mute=row.querySelector('.mute');
    row.classList.toggle('off',!audible(id));
    pressed(row.querySelector('.solo'),solo===id);
    pressed(mute,muted.has(id));
    mute.title=(muted.has(id)?'Unmute ':'Mute ')+name.toLowerCase();
    mute.setAttribute('aria-label',mute.title);
    mute.innerHTML=icon(muted.has(id)?'silent':'sound');
  });
  $('#all').classList.toggle('mixed',!!muted.size||solo!==null);
  $('#tip').textContent=muted.size===lesson.voices.length && solo===null ?
    'All voices are muted. Choose Full mix to hear the ensemble.' : lesson.tip;
}

// Give the brief pickup enough horizontal space to read both notes.
function position(t) {
  if (index===2) return t<=.5 ? t*62 : 31+(t-.5)*69/4;
  return t*100/lesson.duration;
}
function timeAt(ratio) {
  if (index===2) return ratio<=.31 ? ratio/.62 : .5+(ratio-.31)*4/.69;
  return ratio*lesson.duration;
}
function drawMarkers() {
  const anchors=[
    [[0,2,'E♭ major'],[2,4,'G minor']],
    Array.from({length:12},(_,j)=>[j/3,(j+1)/3,j%6+1]),
    [[0,.5,'Pickup'],[.5,2.5,'Land'],[2.5,4.5,'Release']],
    [[0,2,'Start'],[2,4,even?'Hold':'Taper']]
  ][index];
  $('#markers').innerHTML=anchors.map(([start,end,text],k)=>
    '<span class="'+(index===1 && k%3?'light':'')+'" style="left:'+position(start)+'%;width:'+
    (position(end)-position(start))+'%">'+text+'</span>').join('');
  return anchors;
}
function staffNote(el,midi) {
  const distance={58:-25,55:-15,50:0,39:30,43:20}[midi];
  el.classList.add('tone');
  if (distance<=0) el.classList.add('down');
  const ledger=midi===39;
  el.innerHTML='<span class="head '+(ledger?'ledger':'')+'" style="top:calc(50% + '+(distance-7)+'px)">'+
    (ledger?'<b></b>':'')+'<i style="top:'+(distance%10?3:-2)+'px"></i></span>'+
    '<span class="sustain"><b>'+pitch(midi)+'</b><i></i></span>';
}
function draw() {
  $('.paper').className='paper '+(index===0?'staff':'roll');
  const markers=drawMarkers();
  heads=[];
  $('#rows').replaceChildren();
  lesson.voices.forEach(([id,name,color])=>{
    const row=document.createElement('div');
    row.id='part'+id;
    row.className='part '+color;
    row.innerHTML='<div class="mix"><strong>'+name+'</strong><div>'+
      '<button class="solo" aria-label="Solo '+name.toLowerCase()+'">Solo</button>'+
      '<button class="mute"></button></div></div><div class="lane"></div>';
    $('#rows').append(row);
    const lane=row.querySelector('.lane');
    row.querySelector('.solo').onclick=()=>{
      solo=solo===id?null:id;
      if(solo!==null) muted.delete(id);
      mix();
    };
    row.querySelector('.mute').onclick=()=>{
      solo=null;
      if(muted.has(id)) muted.delete(id); else muted.add(id);
      mix();
    };
    lane.onclick=e=>{
      const box=lane.getBoundingClientRect();
      replayAt(timeAt((e.clientX-box.left)/box.width));
    };
    lane.innerHTML=index===0?'<div class="lines"></div>':
      markers.map(([t],k)=>'<i class="tick '+(k%3===0 || index!==1?'major':'')+'" style="left:'+position(t)+'%"></i>').join('');
    const pitches=notes[index][id].map(n=>n[2]);
    const center=(Math.max(...pitches)+Math.min(...pitches))/2;
    const spread=Math.min(6,36/Math.max(1,Math.max(...pitches)-Math.min(...pitches)));
    notes[index][id].forEach(([t,release,m])=>{
      if(even && id===0 && m===67) release=3.94;
      const el=document.createElement('span'), width=position(release)-position(t);
      el.style.left=position(t)+'%';
      el.style.width='calc('+width+'% - 1px)';
      el.title=pitch(m)+' · '+t.toFixed(2)+' s';
      if(index===0) staffNote(el,m);
      else {
        el.className='block'+(width<10?' tiny':'');
        el.style.top='calc(50% + '+((center-m)*spread)+'px)';
        el.innerHTML=pitch(m).slice(0,-1)+'<span class="octave">'+pitch(m).slice(-1)+'</span>';
        el.setAttribute('aria-label',pitch(m));
      }
      lane.append(el);
      heads.push({el,t,release});
    });
  });
  $('#variant').hidden=index!==3;
  pressed($('#even'),even);
  pressed($('#shaped'),!even);
  mix();
  paint();
}
function clock(s) {return '0:0'+Math.floor(s);}
function paint() {
  const t=current();
  const fraction=t/lesson.duration;
  $('#cursor').style.left=position(t)+'%';
  slider.value=t;
  slider.style.setProperty('--progress',fraction*100+'%');
  $('#current').textContent=clock(t);
  heads.forEach(n=>n.el.classList.toggle('active',t>=n.t && t<n.release));
}
function selectLesson(i) {
  const active=running||starting;
  stop();
  index=i;
  lesson=lessons[index];
  solo=null;
  even=false;
  muted.clear();
  offset=0;
  $('#title').textContent=lesson.title;
  $('#cue').textContent=lesson.cue;
  $('#length').textContent=clock(lesson.duration)+(lesson.duration%1?'.5':'');
  $('#message').textContent='';
  slider.max=lesson.duration;
  buttons.forEach((b,j)=>pressed(b,j===index));
  draw();
  if(active) begin();
}
buttons.forEach((btn,i)=>btn.onclick=()=>{
  if(index===i) return;
  selectLesson(i);
  history.replaceState(null,'','#'+lessons[i].hash);
});
function fromHash() {
  selectLesson(Math.max(0,lessons.findIndex(l=>'#'+l.hash===location.hash)));
}
window.addEventListener('hashchange',fromHash);
$('#all').onclick=()=>{solo=null;muted.clear();mix();};
play.onclick=()=>{if (starting||running) {stop();paint();} else begin();};
$('#restartButton').onclick=()=>replayAt(0);
slider.oninput=()=>replayAt(+slider.value);
$('#loop').onclick=()=>{
  const t=current();
  loop=!loop;
  pressed($('#loop'),loop);
  replayAt(t);
};
function delivery(flat) {
  if (even===flat) return;
  const active=running||starting;
  stop();offset=0;
  even=flat;
  draw();
  if(active) begin();
}
$('#even').onclick=()=>delivery(true);
$('#shaped').onclick=()=>delivery(false);
document.addEventListener('keydown',e=>{
  if(e.code==='Space' && e.target===document.body) {e.preventDefault();if(!e.repeat)play.click();}
});
let shareTimeout;
$('#shareRoom').onclick=async()=>{
  const link=new URL(location.href);
  link.search='';
  link.hash=index?lesson.hash:'';
  try {
    await navigator.clipboard.writeText(link.href);
    $('#message').textContent='Practice link copied.';
    $('#shareRoom use').setAttribute('href','#check');
    clearTimeout(shareTimeout);
    shareTimeout=setTimeout(()=>{
      if($('#message').textContent==='Practice link copied.') $('#message').textContent='';
      $('#shareRoom use').setAttribute('href','#share');
    },2400);
  } catch {
    if(navigator.share) {
      try {await navigator.share({title:document.title,url:link.href});return;}
      catch(e) {if(e.name==='AbortError')return;}
    }
    $('#message').textContent='Copy this practice link — '+link.href;
  }
};
fromHash();
