// Run each art.mjs with node from the project root.
import {chromium} from 'playwright'
import {readFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'

export const many = (n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('')
export const label = (x,y,size,value,color='white',weight=700,anchor='middle',family='Sora') =>
  `<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="${family}" font-weight="${weight}" font-size="${size}" fill="${color}">${value}</text>`
export async function generate(id,art) {
  const {name,number,accent}=JSON.parse(readFileSync('data/event.plan.json')).stands.find(e=>e.id===id)
  const browser=await chromium.launch({channel:process.env.BROWSER_CHANNEL || 'chrome',args:['--disable-gpu','--renderer-process-limit=1']})
  try {
    const page=await browser.newPage({viewport:{width:2010,height:320}})
    const path=file=>'assets/event/'+id+'/'+file+'.png'
    const model=pathToFileURL(resolve('assets/event/_modelo/header.html'))
    model.search=new URLSearchParams({name,n:number,accent:accent.slice(1)})
    await page.goto(model.href)
    await page.waitForSelector('body[data-ready]')
    await page.screenshot({path:path('header')})
    for(const [file,[width,height,svg]] of Object.entries(art)){
      await page.setViewportSize({width,height})
      await page.setContent(`<!doctype html><meta charset="utf-8">
        <style>body{margin:0;overflow:hidden}${['Inter','Sora'].map(f=>
        '@font-face{font-family:'+f+';src:url("../../../.work/fonts/'+f+'.ttf");font-weight:100 800}').join('')}</style>
        <svg viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg">${svg}</svg>`)
      await page.evaluate(()=>document.fonts.ready)
      await page.screenshot({path:path(file)})
    }
  } finally {await browser.close()}
}
