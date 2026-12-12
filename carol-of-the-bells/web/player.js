/* global grids, tops, data */
const $ = s => document.querySelector(s),
  all = s => Array.from(document.querySelectorAll(s))
const labs = all('nav button'),
  parts = all('.parts button'),
  sheets = all('svg g.system'),
  play = $('#play'),
  seek = $('#time'),
  pointer = $('#pointer')
const guide = ['Keep three short Gs evenly spaced. Place a soft “ts” on beat 1 and the “and” of beat 2.', 'Sing the arc alone, then in tenths. Turn together on D3 and F4 in bar 7.', 'Listen for B-natural rising to C. Keep the vowels aligned as the bass comes in at bar 11.']
let group = 0,
  solo = -1,
  ctx, buffers = [],
  sources = [],
  gain = [],
  offset = 0,
  start = 0,
  running = false,
  repeat = true,
  nodes = []
const seconds = 7.5

// The sample blocks skip long runs of silence. Restore them in a zeroed buffer.
function prepare() {
  if (ctx) return
  ctx = new AudioContext()
  data.forEach((text, k) => {
    const arr = new Uint8Array(1080000)
    for (const [at, chunk] of text) {
      const block = atob(chunk);
      for (let i = 0; i < block.length; i++) arr[at + i] = block.charCodeAt(i)
    }
    let v = new Int16Array(arr.buffer),
      buf = ctx.createBuffer(1, v.length, 24000),
      ch = buf.getChannelData(0)
    for (let i = 0; i < ch.length; i++) ch[i] = v[i] / 32768
    buffers.push(buf)
    let f = ctx.createGain();
    f.connect(ctx.destination);
    gain.push(f)
  })
}

function pressed(el, flag) {
  el.setAttribute('aria-pressed', flag ? 'true' : 'false')
}

function setMix() {
  gain.forEach((node, k) => {
    let level = solo === -1 ? (.66 * [1, 1, .96, 1, 1.9][k]) : (k === solo ? (k === 4 ? 2.6 : 1.1) : 0)
    node.gain.setTargetAtTime(level, ctx.currentTime, .01)
  })
  parts.forEach((a, k) => pressed(a, k === solo));
  pressed($('#all'), solo === -1)
  sheets[group].querySelectorAll('g.staff').forEach(el => el.classList.toggle('dim', solo !== -1 && solo !== Number(el.dataset.part)))
  $('#help').textContent = solo < 0 ? 'Select a part name to hear it alone. Choose All parts to bring the ensemble back.' : 'Solo · ' + parts[solo].textContent + '. The other parts stay in place. Choose All parts to hear them again.'
}

function now() {
  return running ? Math.max(0, ctx.currentTime - start) : offset
}

function stop() {
  offset = now() % seconds;
  running = false;
  sources.forEach(s => s.stop());
  sources = [];
  play.innerHTML = 'Play'
}

// Start all five tracks on the same AudioContext clock.
function begin() {
  prepare();
  ctx.resume();
  if (running) stop()
  let when = ctx.currentTime + .02;
  start = when - offset
  sources = buffers.map((buf, k) => {
    let src = ctx.createBufferSource();
    src.buffer = buf;
    src.connect(gain[k])
    src.loop = repeat;
    src.loopStart = group * seconds;
    src.loopEnd = (group + 1) * seconds
    if (repeat) src.start(when, group * seconds + offset)
    else src.start(when, group * seconds + offset, seconds - offset)
    return src
  })
  setMix();
  running = true;
  play.textContent = 'Pause'
}

function jump(v) {
  const was = running;
  stop();
  offset = v;
  if (was) begin();
  paint()
}

function choose(k) {
  const was = running;
  stop();
  group = k;
  solo = -1;
  offset = 0
  labs.forEach((el, j) => pressed(el, j === k))
  sheets.forEach((el, j) => el.style.display = j === k ? '' : 'none')
  $('svg').setAttribute('viewBox', '-400 ' + tops[group] + ' 23200 8800')
  pointer.setAttribute('y', tops[group] + 400)
  nodes = Array.from(sheets[k].querySelectorAll('g.note'))
  parts.forEach((el, i) => {
    el.disabled = !sheets[k].querySelector('g.staff[data-part="' + i + '"] .note');
    el.title = el.disabled ? 'Rest throughout this exercise' : 'Solo ' + el.textContent
  })
  $('#cue').textContent = guide[k];
  setMix();
  if (was) begin();
  paint()
}

// Interpolate through actual notehead positions in the engraved SVG.
function paint() {
  let sec = now()
  if (!repeat && sec >= seconds) {
    stop();
    offset = sec = 0
  }
  sec %= seconds
  let beat = sec / .625,
    seq = grids[group],
    next = seq.findIndex(([v]) => v > beat)
  let [a, x] = seq[next - 1], [b, y] = seq[next]
  let mark = x + (y - x) * (beat - a) / (b - a)
  pointer.setAttribute('x', mark)
  const area = $('.score')
  if (area.scrollWidth > area.clientWidth) {
    const natural = $('.parts').offsetWidth + (mark + 400) / 23200 * $('.music').offsetWidth
    area.scrollLeft = Math.max(0, natural - area.clientWidth * .61)
  }
  seek.value = sec
  nodes.forEach(el => el.classList.toggle('played', beat >= Number(el.dataset.from) && beat < Number(el.dataset.to)))
  $('#bar').textContent = 'Bar ' + (group * 4 + 1 + Math.floor(beat / 3)) + '  ·  Beat ' + (Math.floor(beat % 3) + 1)
}
labs.forEach((el, k) => el.onclick = () => choose(k))
parts.forEach((el, k) => el.onclick = () => {
  solo = k === solo ? -1 : k;
  setMix()
  if (solo >= 0) {
    let first = Math.min(...nodes.filter(e => +e.closest('.staff').dataset.part === solo).map(e => +e.dataset.from))
    if (now() % seconds < first * .625) jump(first * .625)
  }
})
$('#all').onclick = () => {
  solo = -1;
  setMix()
}
play.onclick = () => running ? stop() : begin()
$('#again').onclick = () => jump(0)
$('#loop').onclick = () => {
  repeat = !repeat;
  pressed($('#loop'), repeat);
  jump(now() % seconds)
}
seek.oninput = () => jump(+seek.value)
document.addEventListener('keydown', e => {
  if (e.code === 'Space' && e.target === document.body) {
    e.preventDefault();
    play.click()
  }
})

function tick() {
  if (running) paint();
  requestAnimationFrame(tick)
}
choose(0);
play.disabled = false;
tick()
