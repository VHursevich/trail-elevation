const get = id => document.getElementById(id)
const points = data.points.map(([section,distance,east,north,elevation]) =>
  ({section,distance,east,north,elevation}))
const total = points.at(-1).distance
const scaled = (n, denominator) => denominator ? n / denominator : 0
const km = d => (d / 1000).toFixed(2)
const profile = get('profile')
const map = get('map')
const scrub = get('scrub')
scrub.max = points.length - 1
get('totals').textContent = km(total) + ' km  ·  ' + data.gain + ' m ascent'
get('filter').textContent = 'Reversal at ' + data.threshold + ' m'
get('notes').textContent = 'Adding every upward step gives ' + data.raw + ' m. The reversal filter removes ' +
  (data.raw - data.gain).toFixed(1) + ' m of that total.'
get('quality').textContent = [
  points.length + ' points',
  points.at(-1).section + ' sections',
  points.filter(p => p.elevation === null).length + ' missing heights',
  data.untimed + ' untimed steps',
  data.jumps + ' extra breaks'
].join(' · ')

function draw(svg,tag,attributes,text='') {
  const shape = document.createElementNS(svg.namespaceURI,tag)
  for (const [k,v] of Object.entries(attributes)) shape.setAttribute(k,v)
  shape.textContent = text
  svg.append(shape)
  return shape
}

function bounds(key) {
  let min=Infinity, max=-Infinity
  for (const p of points) {
    if (p[key] === null) continue
    min = Math.min(min,p[key])
    max = Math.max(max,p[key])
  }
  return {mid:(min+max)/2,range:max-min}
}

const east = bounds('east')
const north = bounds('north')
const height = bounds('elevation')
const scale = Math.min(314 / Math.max(1,east.range),240 / Math.max(1,north.range))
const span = Math.max(4,height.range * 1.15)
for (const p of points) {
  p.plan = [180+(p.east-east.mid)*scale,144-(p.north-north.mid)*scale]
  p.x = 64+scaled(p.distance,total)*542
  if (p.elevation !== null) p.profile = [p.x,142-(p.elevation-height.mid)*230/span]
}

for (let i=0; i<=4; i++) {
  const y=27+i*57.5, x=64+i*135.5
  draw(profile,'line',{x1:64,x2:606,y1:y,y2:y,class:'grid'})
  draw(profile,'text',{x:55,y:y+5,'text-anchor':'end'},(height.mid+span*(.5-i/4)).toFixed(0))
  draw(profile,'text',{x,y:283,'text-anchor':'middle'},km(total*i/4))
}
const unit = 10 ** Math.floor(Math.log10(100 / scale))
const ruler = [5,2,1].map(multiple => unit*multiple).find(d => d*scale<=100)
draw(map,'path',{d:'M24 276h'+(ruler*scale),class:'path'})
draw(map,'text',{x:32+ruler*scale,y:281},ruler.toFixed(ruler<1?1:0)+' m')

// Separate subpaths at GPX section boundaries and missing measurements.
function paint(svg,key) {
  let path=[]
  function flush() {
    if (!path.length) return
    if (key === 'profile') {
      const area=[[path[0][0],257],...path,[path.at(-1)[0],257]]
      draw(svg,'polygon',{points:area.join(' '),class:'under'})
    }
    draw(svg,'polyline',{points:path.join(' '),class:'path'})
    if (path.length===1) draw(svg,'circle',{cx:path[0][0],cy:path[0][1],r:2,fill:'#156253'})
    path=[]
  }
  let previous
  for (const p of points) {
    if (previous !== p.section || !p[key]) flush()
    if (p[key]) path.push(p[key])
    previous=p.section
  }
  flush()
  const focus=draw(svg,'polyline',{class:'path focus'})
  const dot=draw(svg,'circle',{class:'marker',r:key==='profile'?7:6})
  svg.addEventListener('click',event=>{
    const loc=new DOMPoint(event.clientX,event.clientY).matrixTransform(svg.getScreenCTM().inverse())
    let pick=0, best=Infinity
    points.forEach((p,i)=>{
      const d=key==='plan'? Math.hypot(p.plan[0]-loc.x,p.plan[1]-loc.y) : Math.abs(p.x-loc.x)
      if (d<best) { best=d; pick=i }
    })
    move(pick)
  })
  return (point,selected) => {
    const coords=point[key]
    dot.style.display=coords?'':'none'
    if (coords) {
      dot.setAttribute('cx',coords[0])
      dot.setAttribute('cy',coords[1])
    }
    focus.setAttribute('points',selected.map(p=>p[key]).join(' '))
  }
}
const updateProfile=paint(profile,'profile')
const updateMap=paint(map,'plan')
const guide=draw(profile,'line',{y1:27,y2:257,class:'guide'})
const jumps=[]

function move(index,selection=-1) {
  const point=points[index]
  const rise=data.climbs[selection]
  const selected=rise?points.slice(rise[0],rise[1]+1):[]
  updateMap(point,selected)
  updateProfile(point,selected)
  guide.setAttribute('x1',point.x)
  guide.setAttribute('x2',point.x)
  const elevation=point.elevation===null?'no height':point.elevation.toFixed(1)+' m'
  const reading=km(point.distance)+' km  ·  '+elevation+'  ·  section '+point.section
  get('reading').textContent=reading
  scrub.value=index
  scrub.setAttribute('aria-valuetext',reading)
  jumps.forEach((btn,i)=>btn.setAttribute('aria-pressed',String(i===selection)))
}
scrub.oninput=()=>move(Number(scrub.value))
for (const [index,[a,b,rise]] of data.climbs.entries()) {
  const from=points[a].distance, to=points[b].distance
  const tr=get('climbs').insertRow()
  const btn=document.createElement('button')
  btn.type='button'
  btn.textContent=km(from)
  btn.setAttribute('aria-label','Highlight climb from '+km(from)+' km')
  btn.onclick=()=>move(b,index)
  tr.insertCell().append(btn)
  jumps.push(btn)
  tr.insertCell().textContent=km(to)
  tr.insertCell().textContent=rise.toFixed(1)+' m'
  tr.insertCell().textContent=to===from?'—':(100*rise/(to-from)).toFixed(1)+'%'
}
if (!jumps.length) {
  const td=get('climbs').insertRow().insertCell()
  td.textContent='No qualifying climbs'
  td.colSpan=4
}
move(0)
