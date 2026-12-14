const fs=require('fs'),{spawn}=require('child_process'),delay=ms=>new Promise(r=>setTimeout(r,ms));
const url='http://127.0.0.1:5000/';
const browser=spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--headless=new','--disable-background-networking','--no-first-run','--remote-debugging-port=9461','--user-data-dir='+process.env.TEMP+'/emberdeck'+Date.now(),'--window-size=1440,1080',url],{stdio:'ignore'})
async function run(){
 await delay(3200)
 const tabs=await (await fetch('http://127.0.0.1:9461/json')).json(),ws=new WebSocket(tabs.find(t=>t.url.startsWith(url)).webSocketDebuggerUrl)
 await new Promise(r=>ws.onopen=r);let id=0
 const cmd=(method,params={})=>new Promise(r=>{const n=++id;ws.onmessage=e=>{const a=JSON.parse(e.data);if(a.id===n)r(a.result)};ws.send(JSON.stringify({id:n,method,params}))})
 await cmd('Emulation.setDeviceMetricsOverride',{width:1360,height:1150,deviceScaleFactor:1,mobile:false})
 async function shot(name){await delay(450);fs.writeFileSync('deck/'+name+'.png',Buffer.from((await cmd('Page.captureScreenshot')).data,'base64'))}
 const status=async()=>await (await fetch(url+'status')).json()
 if((await status()).mode!='idle')throw Error('active source')
 await shot('idle')
 for(let name of ['normal','fire','smoke']){
 await fetch(url+'image',{method:'POST',headers:{'X-SmokeSpotter':'1'},body:fs.readFileSync('data/'+name+'.jpg')})
 let s;for(let i=0;i<35;i++){await delay(500);s=await status();if(s.board&&s.updated)break}
 console.log(name,s.state,s.board);fs.writeFileSync('deck/'+name+'.json',JSON.stringify(s));await shot(name)
 }
 await fetch(url+'stop',{method:'POST',headers:{'X-SmokeSpotter':'1'}})
 ws.close()
}
run().finally(()=>browser.kill())
