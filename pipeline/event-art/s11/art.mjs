import {many,label,generate} from '../s10/render.mjs'

// Isometric city blocks. Matching perspective on the printed wall and the game.
function tower(x,y,w,h,floors,glass){
 const a=w/2
 const windows=many(floors,i=>many(4,j=>`<rect x="${w*(.08+j*.23)}" y="${h*(i+.16)/floors}" width="${w*.15}" height="${h*.54/floors}" rx="1" fill="${(i+j*3)%5?'#103757':'#ffdb7f'}"/>`))
 return `<g transform="translate(${x} ${y-h})">
 <g transform="skewY(26.565) translate(${-w} ${a})"><rect width="${w}" height="${h}" fill="${glass}"/>${windows}</g>
 <g transform="scale(-1 1) skewY(26.565) translate(${-w} ${a})"><rect width="${w}" height="${h}" fill="#248491"/>${windows}</g>
 <path fill="#d4ffea" d="M0 ${-a}L${w} 0L0 ${a}L${-w} 0Z"/>
 <path fill="#5294a6" d="M0 ${-.67*a}L${.67*w} 0L0 ${.67*a}L${-.67*w} 0Z"/>
 </g>`
}
const scene=`<path d="M0 268L-300 118V86L0 -64L300 86V118Z" fill="#0e4651"/>
 <path d="M0 236L-300 86L0 -64L300 86Z" fill="#3dc29b"/>
 <path d="M-174 139L126 -11M177 139L-123 -11" stroke="#153452" stroke-width="34"/>
 <path d="M-174 139L126 -11M177 139L-123 -11" stroke="#c3ffff" stroke-width="3" stroke-dasharray="14 8"/>
 ${tower(-38,23,65,250,9,'#45dbae')}
 ${tower(46,46,53,188,6,'#fff7ca')}
 ${tower(-160,94,54,108,4,'#ff9d69')}
 ${tower(152,90,49,144,5,'#5dc6ef')}
 ${tower(-12,169,72,98,3,'#f6c978')}
 ${[-210,-95,91,233].map(x=>`<g transform="translate(${x} ${196-Math.abs(x)/2})"><path d="M0 0v-28" stroke="#143a4c" stroke-width="6"/><ellipse cy="-34" rx="16" ry="26" fill="#008964"/><ellipse cx="-5" cy="-42" rx="12" ry="21" fill="#79ed9d"/></g>`).join('')}`
const bg=`<defs>
 <radialGradient id="b" cx=".62" cy=".45" r=".65"><stop stop-color="#175461"/><stop offset="1" stop-color="#08132a"/></radialGradient></defs>
 <rect width="100%" height="100%" fill="url(#b)"/>`
const wall=`${bg}
 <g opacity=".57" stroke="#66f0ca" stroke-width="2">
 ${many(7,i=>tower(140+i*234,1250+(i%2)*122,147,780-Math.sin(i*.55)*438,12,'#063846'))}
 </g>
 <path d="M-40 895L125 712L378 763L675 599L1090 623L1420 506L1431 563L1660 216" stroke="#38ecab" fill="none" stroke-width="16"/>
 <g transform="translate(830 414)">
 ${label(-342,47,194,'CEO','white',800)}
 ${label(226,43,83,'por 5 minutos','#81ffcd',600)}
 </g>`
const game=`${bg}
 <g transform="translate(283 397) scale(.855)">${scene}</g>
 <path d="M48 102H1232" stroke="#3c666f" stroke-width="2"/>
 ${label(46,73,52,'CEO','#45ecac',800,'start')}
 ${label(196,73,42,'/  Simulação','white',500,'start','Inter')}
 ${label(1232,73,41,'Orçamento fictício','#9dc3cb',600,'end','Inter')}
 
 ${label(588,202,63,'Mais pedidos!','white',700,'start')}
 ${label(588,280,63,'Onde investir?','#78ffc7',700,'start')}
 ${['Contratar pessoal','Ampliar a fábrica','Repor o estoque'].map((v,i)=>`
 <g transform="translate(588 ${333+116*i})">
 <rect width="644" height="95" rx="20" fill="${i?'#142f46':'#153f39'}" stroke="${i?'#476278':'#45ecac'}" stroke-width="3"/>
 <circle cx="51" cy="48" r="33" fill="${['#38eea9','#ffba65','#86aaff'][i]}"/>
 ${label(51,63,42,'ABC'[i],'#051629')}
 ${label(109,65,51,v,'white',600,'start','Inter')}
 </g>`).join('')}`
await generate('s11',{wall:[1660,2048,wall],game:[1280,720,game]})
