const fs=require('fs'),vm=require('vm'),assert=require('assert/strict')
const dir=__dirname+'/web/';
const html=fs.readFileSync(dir+'index.html','utf8')
const els={},frames=[],events={},requests=[]
class Elem{
  style={setProperty(k,v){this[k]=v}}
  attrs={}; children=[]; local={};
  classList={values:new Set(),toggle(k,flag){if(flag)this.values.add(k);else this.values.delete(k)},add(k){this.values.add(k)}}
  setAttribute(k,v){this.attrs[k]=v}
  append(el){this.children.push(el); if(el.id)els['#'+el.id]=el}
  replaceChildren(){this.children.forEach(el=>delete els['#'+el.id]);this.children=[]}
  querySelector(s){assert(this.innerHTML.includes(s.slice(1)));return this.local[s]??=new Elem()}
  click(){return this.onclick()}
  getBoundingClientRect(){return {left:100,width:600}}
}
for(let [,id] of html.matchAll(/\sid="([^"]+)"/g))els['#'+id]=new Elem()
els['.paper']=new Elem();els['#shareRoom use']=new Elem()
const nav=[...html.matchAll(/data-lesson="/g)].map(()=>new Elem())
const document={querySelector(s){assert(els[s],s);return els[s]},querySelectorAll(s){assert.equal(s,'nav button');return nav},createElement(){return new Elem()},addEventListener(k,f){events[k]=f},body:new Elem()}
class AudioContext{
 currentTime=.913
 async resume(){}
 async decodeAudioData(buf){
  assert.equal(buf.slice(0,4).toString(),'RIFF');assert.equal(buf.readUInt16LE(22),1);assert.equal(buf.readUInt16LE(34),16)
  let hz=buf.readUInt32LE(24),n=buf.readUInt32LE(40)/2; assert.equal(buf.length,44+2*n)
  let samples=Float32Array.from({length:n},(_,i)=>buf.readInt16LE(44+i*2)/32768)
  assert(samples.some(x=>Math.abs(x)>.01))
  return {duration:n/hz,samples,name:buf.name}
 }
 createGain(){return {connect(){},gain:{setTargetAtTime(v){this.value=v},linearRampToValueAtTime(v){this.value=v},setValueAtTime(v){this.value=v}}}}
 createBufferSource(){return {connect(v){return v},start(t,off,dur){this.begin=t;this.offset=off;this.dur=dur},stop(t){this.stopAt=t}}}
}
let fail=false
const location=new URL('https://example.invalid/room?utm=abc'),window={AudioContext,addEventListener(k,f){events[k]=f}},history={replaceState(a,b,v){location.hash=v}},navigator={clipboard:{async writeText(t){navigator.copied=t}}}
const context=vm.createContext({document,location,URL,window,navigator,history,requestAnimationFrame(f){frames.push(f)},async fetch(url){requests.push(url);const raw=fs.readFileSync(dir+url);raw.name=url;return {ok:!fail,arrayBuffer:()=>raw}},setTimeout(){},clearTimeout(){},assert,console,frames,events,requests,next:()=>new Promise(r=>setImmediate(r)),setFail(v){fail=v}})
for(let p of ['score.js','player.js'])vm.runInContext(fs.readFileSync(dir+p,'utf8'),context,{filename:p})
const test=vm.runInContext(`
(async()=>{
 const tick=(dt)=>{ctx.currentTime+=dt;frames.splice(0).forEach(f=>f())}
 function near(a,b){assert(Math.abs(a-b)<.00001,a+' vs '+b)}
 function check(){
   assert.equal($('#message').textContent,'')
   assert(running&&!starting)
   assert.equal(tracks.length,lesson.voices.length)
   assert(tracks.every(t=>t.src.loop===loop&&t.src.begin===tracks[0].src.begin&&t.src.buffer.duration===lesson.duration&&t.src.loopEnd===lesson.duration))
   assert(tracks.every(t=>t.volume.gain.value===(audible(t.id)?1:0)))
   assert.equal(heads.length, lesson.voices.reduce((n,[id])=>n+notes[index][id].length,0))
 }
 assert.equal(index,0);assert.equal(buttons.length,4);assert.equal(requests.length,0)
 assert.equal($('#title').textContent,'Hold one pitch')
 setFail(true);play.click();await next();assert(!running&&!starting);assert($('#message').textContent.includes('retry'));setFail(false)
 play.click();play.click();await next();assert(!running&&!starting)
 play.click();await next();check()
 for(let i=0;i<4;i++){
   buttons[i].click();await next();check();assert.equal(index,i)
   assert.equal($('#variant').hidden,i!==3)
   assert.equal($('#rows').children.length,lesson.voices.length)
   assert.equal($('#title').textContent,lesson.title)
   assert.equal($('#length').textContent,i===2?'0:04.5':'0:04')
   tick(lesson.duration+.28);near(current(),.255);near(slider.value,.255)
   for(let [id] of lesson.voices){
     const row=$('#part'+id),mute=row.querySelector('.mute'),soloBtn=row.querySelector('.solo')
     mute.click();check();assert(!audible(id));assert.equal(mute.attrs['aria-pressed'],'true')
     soloBtn.click();check();assert(audible(id));assert.equal(tracks.filter(t=>t.volume.gain.value).length,1)
     soloBtn.click();check();assert(audible(id))
     mute.click();check();
   }
   assert(!tracks.some(t=>audible(t.id)));assert($('#tip').textContent.includes('All voices'))
   $('#all').click();check();assert(tracks.every(t=>audible(t.id)))
   play.click();assert(!running);const pos=current();tick(1.2);near(current(),pos)
   play.click();await next();check();near(tracks[0].src.offset,pos)
   slider.value=1.3;slider.oninput();await next();check();tick(.025);near(current(),1.3)
   $('#part'+lesson.voices[0][0]).querySelector('.lane').onclick({clientX:286});await next();check();tick(.025);near(current(),i===2?.5:lesson.duration*.31)
   $('#restartButton').click();await next();check();near(current(),0)
   for(let frame=0;frame<=90;frame++)near(timeAt(position(lesson.duration*frame/90)/100),lesson.duration*frame/90)
   let peak=0
   for(let k=0;k<tracks[0].src.buffer.samples.length;k++)peak=Math.max(peak,Math.abs(tracks.reduce((sum,t)=>sum+t.src.buffer.samples[k],0)))
   assert(peak<1);console.log(i+1,lesson.title,heads.length,'notes, mix peak',peak.toFixed(3))
   await $('#shareRoom').click();assert.equal(navigator.copied,'https://example.invalid/room'+(i?'#'+lesson.hash:''))
   if(i===3){
    const lead=()=>tracks.find(t=>t.id===0).src.buffer
    $('#part0').querySelector('.solo').click()
    let orig=lead();$('#even').click();await next();check();assert(lead()!==orig);assert(lead().name.endsWith('-even.wav'))
    assert.equal(solo,0);assert(heads.some(n=>n.release===3.94))
    const tail=b=>b.samples.slice(-6000).reduce((s,x)=>s+x*x,0)
    console.log('Tail energy shaped vs even',tail(orig),tail(lead()));assert(tail(lead())>tail(orig))
    $('#shaped').click();await next();check();assert.equal(lead(),orig);assert(!heads.some(n=>n.release===3.94))
   }
   $('#loop').click();await next();check();assert.equal(loop,false)
   tick(lesson.duration+.1);assert(!running);near(current(),0);assert.equal(tracks.length,0);assert.equal(play.title,'Play')
   $('#loop').click();play.click();await next();check()
 }
 buttons[0].click();buttons[1].click();buttons[2].click();await next();check();assert.equal(index,2)
 location.hash='#phrasing';events.hashchange();await next();check();assert.equal(index,3)
 location.hash='#other';events.hashchange();await next();check();assert.equal(index,0)
 assert.equal(new Set(requests).size,14)
 console.log('PASS')
})()`,context)
test.catch(e=>{console.error(e);process.exitCode=1})
