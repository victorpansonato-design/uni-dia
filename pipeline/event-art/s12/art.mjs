import {many,label,generate} from '../s10/render.mjs'
const colors=['#b71930','#ffc343','#233d94','#126659','#fff4cf','#152449','#6d41ab','#ff8e3d']
const ink=colors[5], cream=colors[4]
const names=['Estátua','Mímica','Rima','Pular','Palmas','Espelho','Roda','Dança']
const faces=[0,1,2,3,0,1,2,3]
const icon=[
 '<circle cy="-27" r="13"/><path d="M0 -8V12L-23 39M0 12L23 39M-30 -30L-18 -7H18L30 -30" fill="none"/>',
 '<path d="M-34 -29Q0 -12 34 -29V-3Q34 32 0 38Q-34 32 -34 -3Z M-23 -2h9M14 -2h9M-13 13Q0 26 13 13" fill="none"/>',
 '<path d="M-27 19H-36V-31H36V19H-6L-27 37ZM-18 -12H18M-18 2H4" fill="none" stroke-width="7"/>',
 '<path d="M-32 -11V-25Q0 -53 32 -25V-11M-32 9Q-26 43 0 43T32 9M-36 -15H-28V10H-36ZM28 -15H36V10H28Z" fill="none" stroke-width="6"/>',
 '<path d="M-29 5L-32 -19M-15 2L-19 -29M-1 0L-5 -34M11 2L9 -24M-28 6Q-23 45 2 34L32 -4Q27 -11 13 6" fill="none"/>',
 '<ellipse cy="-9" rx="27" ry="31" fill="none"/><path d="M0 22v18M-10 -5L0 -17" />',
 many(6,i=>`<g transform="rotate(${i*60})"><circle cy="-31" r="6"/><path d="M-15 -12L0 -18L15 -12" fill="none"/></g>`),
 '<path d="M-17 17V-29L28 -38V8M-17 -16L28 -25" fill="none"/><ellipse cx="-26" cy="22" rx="13" ry="10"/><ellipse cx="19" cy="15" rx="13" ry="10"/>'
]
function stamp(i,x,y,scale,c){
 return `<g transform="translate(${x} ${y}) scale(${scale})" stroke="${c}" fill="${c}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">${icon[i]}</g>`
}
const wheel=`<rect width="100%" height="100%" fill="${ink}"/>
<g transform="translate(512 512)">
${many(8,i=>{
 const c=i%4===1?ink:cream
 return `<g transform="rotate(${i*45})">
 <path d="M0 0L-195.934 -473.026 A512 512 0 0 1 195.934 -473.026Z" fill="${colors[faces[i]]}" stroke="${cream}" stroke-width="4"/>
 <g transform="translate(0 -392) rotate(${i>=3 && i<=5 ? 180 : 0})">
 ${label(0,20,61,names[i],c,750)}</g>
 <g transform="translate(0 -233) rotate(${i>=3 && i<=5 ? 180 : 0})">
 ${stamp(i,0,0,1.36,c)}</g>
 </g>`
})}
</g>
${many(5,i=>`<g transform="translate(${i*256} 1024)"><rect width="256" height="256" fill="${colors[faces[i]]}"/>
${label(128,202,205,'ABCDE'[i],i===1?ink:cream,800)}</g>`)}
${many(8,i=>`<rect x="1024" y="${i*128}" width="256" height="128" fill="${colors[i]}"/>`)}`
const wall=`<rect width="100%" height="100%" fill="#1b2041"/>
 <path d="M0 945Q300 511 609 960T1200 850T1800 865V2048H0Z" fill="#313f84"/>
 <path d="M-55 733Q200 502 201 878T500 817M1460 45Q1220 340 1690 316" fill="none" stroke="#fa4558" stroke-width="68"/>
 <path d="M1396 627q-110 92 0 184q110 92 0 184t0 184" fill="none" stroke="#ffbc34" stroke-width="40" transform="rotate(-21 1396 627)"/>
 ${many(23,i=>`<circle cx="${i*78+17}" cy="${154+Math.sin(i*.52)*41}" r="11" fill="${colors[i%5]}"/>`)}
 ${label(830,366,166,'Professor',cream,800)}
 ${label(830,499,116,'por 1 minuto',colors[1],600)}
 ${stamp(7,179,357,1.62,'#59d6b3')}${stamp(1,1474,494,1.5,cream)}
 ${stamp(3,243,992,2.4,'#ffc343')}${stamp(6,1490,971,2,'#88eed5')}`
await generate('s12',{wall:[1660,2048,wall],wheel:[1280,1280,wheel]})
