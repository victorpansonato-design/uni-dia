import { chromium } from 'playwright-core'
import { createServer } from 'node:http'
import { readFile, writeFile } from 'node:fs/promises'
import { join, resolve, sep, extname } from 'node:path'

const base=import.meta.dirname
const delivery=resolve(process.argv[2])
const types={'.html':'text/html','.js':'application/javascript','.wasm':'application/wasm','.json':'application/json','.ktx2':'image/ktx2'}
const server=createServer(async (req,res)=>{
  try{
    if (req.method==='POST' && ['/high','/low'].includes(req.url)){
      const chunks=[]
      for await(const chunk of req) chunks.push(chunk)
      await writeFile(join(base,'..',req.url.slice(1)+'.rgba'),Buffer.concat(chunks))
      res.end('ok')
      return
    }
    const file=req.url==='/'?'/index.html':req.url
    const root=file.startsWith('/assets/')?delivery:base
    const path=resolve(root,'.'+file.replace(/^\/assets\//,'/'))
    if(!path.startsWith(root+sep)) throw Error()
    const data=await readFile(file==='/fixture.json'?join(base,'../fixture.json'):path)
    res.setHeader('Content-Type',types[extname(path)]||'application/octet-stream')
    res.end(data)
  }catch{res.writeHead(404).end()}
})
await new Promise(done=>server.listen(0,'127.0.0.1',done))
let browser
try{
  browser=await chromium.launch({channel:'chrome',headless:true,args:['--renderer-process-limit=1','--num-raster-threads=2','--enable-webgl']})
  const page=await browser.newPage()
  page.on('console',m=>console.log(m.text()))
  page.on('pageerror',error=>console.error(error))
  await page.goto('http://127.0.0.1:'+server.address().port)
  await page.waitForFunction(()=>window.done===true,null,{timeout:30000})
}finally{
  await browser?.close()
  server.closeAllConnections()
  server.close()
}
