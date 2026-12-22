import {many,label,generate} from './render.mjs'

const wall=`<defs>
  <radialGradient id="bg" cx=".5" cy=".34"><stop stop-color="#492649"/><stop offset="1" stop-color="#100d20"/></radialGradient>
  <linearGradient id="sound"><stop stop-color="#7963ff"/><stop offset=".48" stop-color="#ff9bf3"/><stop offset="1" stop-color="#ec2078"/></linearGradient>
</defs>
<rect width="100%" height="100%" fill="url(#bg)"/>
<g stroke="url(#sound)" fill="none" stroke-width="3">
${many(60,i=>`<path d="M-40 ${170+i*10} C460 ${300+i*19} 120 ${1270-i*9} 825 ${1070+i*4} S1370 ${280-i*6} 1740 ${870-i*12}"/>`)}
</g>
<rect x="310" y="342" width="1040" height="275" rx="95" fill="#130e20"/>
${label(830,535,188,'PODCAST','#fff5e5',800)}
<g stroke="#ff7dbe" stroke-width="7" stroke-linecap="round">
${many(37,i=>{let h=6+44*Math.pow(Math.sin(i*.71),4); return `<path d="M${470+i*20} ${285-h}v${2*h}"/>`})}
</g>`
const live=`<rect width="100%" height="100%" fill="#280a1c"/>
<rect x="12" y="12" width="1256" height="296" fill="none" stroke="#ff478a" stroke-width="22" rx="61"/>
<circle cx="206" cy="160" r="67" fill="#ff3366"/>${label(732,231,198,'NO AR','#ffd4de')}`

// Alternating heartwood and fine pores, sampled in metres by the desk.
let seed=9
const rand=()=>((seed=seed*16807%2147483647)/2147483647)
const wood=`<rect width="100%" height="100%" fill="#75422e"/>
${many(950,i=>`<path d="M-10 ${i-140}q138 ${7*Math.sin(i/12)} 200 ${3*Math.sin(i/17)}t260 0t240 0" stroke="${rand()>.5?'#3b1e17':'#bf7042'}" opacity="${rand()*.58}" stroke-width="${rand()*3}" fill="none"/>`)}`

await generate('s10',{wall:[1660,2048,wall],live:[1280,320,live],walnut:[640,640,wood]})
