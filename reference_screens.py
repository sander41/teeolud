# Reference screens for Teeolud: fixed sample data covering every state.
import os, pathlib
HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path(os.environ.get('TEEOLUD_APP', HERE.parent / 'index.html')).resolve()
APP_URL = APP.as_uri()
OUT = pathlib.Path(os.environ.get('TEEOLUD_OUT', HERE / 'out')); OUT.mkdir(exist_ok=True)
LEAFLET_DIR = os.environ.get('TEEOLUD_LEAFLET')   # optional local leaflet/dist folder (offline)
FONT_DIR = os.environ.get('TEEOLUD_FONTS')        # optional local @fontsource/nunito/files folder (offline)
import asyncio, time, json, math, sys
from playwright.async_api import async_playwright
def to3301(lat, lon):
    a=6378137.0; f=1/298.257222101; e=math.sqrt(2*f-f*f)
    p1,p2,p0,l0=map(math.radians,(59.33333333333334,58.0,57.51755393055556,24.0))
    m=lambda p: math.cos(p)/math.sqrt(1-(e*math.sin(p))**2)
    t=lambda p: math.tan(math.pi/4-p/2)/((1-e*math.sin(p))/(1+e*math.sin(p)))**(e/2)
    n=(math.log(m(p1))-math.log(m(p2)))/(math.log(t(p1))-math.log(t(p2)))
    F=m(p1)/(n*t(p1)**n); r0=a*F*t(p0)**n
    la,lo=math.radians(lat),math.radians(lon); r=a*F*t(la)**n; th=n*(lo-l0)
    return {'x':500000+r*math.sin(th),'y':6375000+r0-r*math.cos(th)}
ROUTE=[[24.55,59.0],[24.460277,58.925554],[25.398987,59.171017],[26.435833,59.364999],[26.72,58.38]]
def on(k,fr):
    A,B=ROUTE[k],ROUTE[k+1]; return to3301(A[1]+(B[1]-A[1])*fr, A[0]+(B[0]-A[0])*fr)
INIT = """
class FakeUtt { constructor(t){ this.text=t; this.volume=1; } }
window.SpeechSynthesisUtterance = FakeUtt;
Object.defineProperty(window, 'speechSynthesis', { value: { getVoices(){ return [{lang:'et-EE', name:'Test'}]; }, speak(){}, cancel(){}, addEventListener(){} }});
"""
CHECK = """(() => { const out=[]; const vw=innerWidth, vh=innerHeight;
  document.querySelectorAll('#drive *').forEach(e => { if (e.closest('.d-debug') || !e.offsetParent || !e.textContent.trim() || e.children.length) return;
    const r=e.getBoundingClientRect(); const cut=getComputedStyle(e).textOverflow==='ellipsis';
    if (!cut && e.scrollWidth > e.clientWidth+2) out.push('width:'+e.textContent.slice(0,20));
    if (r.right>vw+1||r.bottom>vh+1) out.push('offscreen:'+e.textContent.slice(0,20));
    const p=e.closest('.d-band,.d-line,.d-sign'); if (p) { const q=p.getBoundingClientRect(); if (r.bottom>q.bottom+1||r.top<q.top-1) out.push('clipped:'+e.textContent.slice(0,20)); }
  }); return out; })()"""
async def main():
    now=int(time.time()*1000); old=now-2*3600*1000
    def st(name,k,fr,rt,status,prec='NO_PRECIPITATION',mt=None):
        return {'attributes':{'site_name':name,'road_status':status,'road_temp':rt,'air_temp':rt-1,'precipitation_type':prec,'precipitation_intensity':0.3 if prec!='NO_PRECIPITATION' else 0,'measurement_time':mt or now},'geometry':on(k,fr)}
    STATIONS=[st('Orgita',0,0.5,-1.2,'MOIST'), st('Kose-Risti',1,0.2,1.5,'WET'), st('Tõrenurme',1,0.6,4.5,'DRY'),
              st('Kärevere',2,0.3,3.0,'DRY',mt=old), st('Kõrkküla-Väike-Maarja',2,0.8,-3.4,'WET_AND_CHEMICAL','SNOW'), st('Sõmeru',3,0.5,0.8,'MOIST_AND_CHEMICAL')]
    def sg(i,k,fr,ang,w,lim,km): return {'attributes':{'objectid':i,'road_nr':2,'road_name':'Tallinna-Tartu','road_km':km,'angle':ang,'speed_limit':lim,'warning':w,'data_retrieved_at':now,'last_import_successful':1},'geometry':on(k,fr)}
    SIGNS=[sg(1,0,0.3,212,None,70,12.0), sg(2,0,0.3002,212,'slipperyRoad',None,12.0), sg(3,0,0.3,32,'roadworks',50,12.0),
           sg(4,1,0.1,63,None,90,30.1), sg(5,1,0.1002,63,'animalsOnRoad',None,30.1)]
    WAZE=[{'attributes':{'objectid':1,'waze_id':'a','alert_type':'HAZARD_ON_ROAD_POT_HOLE','published_at':now},'geometry':on(1,0.05)}]
    ACC=[{'attributes':{'objectid':9,'importance':'H','created_at':now},'geometry':on(0,0.8)}]
    REP=[{'attributes':{'objectid':5,'worktype_code':'T1007_ROADKILL_SMALL'},'geometry':on(1,0.5)}]
    async with async_playwright() as p:
        b=await p.chromium.launch()
        async def handle(route):
            u=route.request.url
            if u.startswith('file:'): return await route.continue_()
            if 'pelias' in u: return await route.fulfill(json={'features':[{'geometry':{'coordinates':[26.72,58.38]}}]})
            if 'directions' in u: return await route.fulfill(json={'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'LineString','coordinates':ROUTE},'properties':{'summary':{'distance':245000,'duration':10800}}}]})
            if 'vms_traffic_signs' in u: return await route.fulfill(json={'features':SIGNS})
            if '/waze' in u: return await route.fulfill(json={'features':WAZE})
            if 'operative_info' in u: return await route.fulfill(json={'features':ACC if '/MapServer/1/' in u else REP})
            if 'road_cameras' in u: return await route.fulfill(json={'features':[]})
            if 'tarktee' in u: return await route.fulfill(json={'features':STATIONS})
            if FONT_DIR and 'fonts.googleapis.com' in u:
                css=''.join("@font-face{font-family:'Nunito';font-weight:%d;src:url(https://fonts.gstatic.com/local/nunito-%s-%d-normal.woff2) format('woff2');unicode-range:%s}\n"%(w,sub,w,rng) for w in (400,600,700,800) for sub,rng in (('latin','U+0000-00FF,U+2212,U+00B0,U+00B7'),('latin-ext','U+0100-024F,U+1E00-1EFF')))
                return await route.fulfill(body=css, content_type='text/css')
            if FONT_DIR and 'fonts.gstatic.com/local/' in u:
                return await route.fulfill(path=os.path.join(FONT_DIR, u.split('/local/')[1]), content_type='font/woff2')
            if 'fonts.googleapis.com' in u or 'fonts.gstatic.com' in u:
                return await route.continue_()
            if 'unpkg.com/leaflet' in u:
                if LEAFLET_DIR:
                    f = 'leaflet.js' if u.endswith('.js') else 'leaflet.css'
                    return await route.fulfill(path=os.path.join(LEAFLET_DIR, f), content_type='application/javascript' if f.endswith('js') else 'text/css')
                return await route.continue_()
            return await route.fulfill(status=404, body='')
        results=[]; errs=[]
        async def session(w,h,theme):
            ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=2,is_mobile=True,has_touch=True,geolocation={'latitude':59.0,'longitude':24.55},permissions=['geolocation'])
            pg=await ctx.new_page(); await pg.add_init_script(INIT+"try{localStorage.setItem('teeolud-theme','%s')}catch(e){}"%theme)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route('**/*', handle)
            await pg.goto(APP_URL); await pg.wait_for_timeout(700)
            return ctx,pg
        async def shot(pg,name,along=None,js=None):
            if js: await pg.evaluate(js)
            if along is not None: await pg.evaluate(f"teeolud.drive.along={along}; teeolud.evaluate()")
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=f'{OUT}/{name}.png')
            results.append((name, await pg.evaluate(CHECK)))
        # Planning screen
        ctx,pg=await session(375,667,'dark')
        await pg.fill('#dest','Tartu'); await pg.evaluate("document.getElementById('go-btn').click()"); await pg.wait_for_timeout(1500)
        await pg.screenshot(path=f'{OUT}/p1-planning.png')
        await ctx.close()
        for w,h,theme,tag in ((375,667,'dark','375'),(320,490,'dark','320'),(375,667,'light','light')):
            ctx,pg=await session(w,h,theme)
            await pg.evaluate("document.getElementById('sim-toggle').checked=true; document.getElementById('dest').value='Tartu'; document.getElementById('drive-btn').click()")
            await pg.wait_for_timeout(2000)
            await pg.evaluate("teeolud.DRIVE.SIM_STEP_M=0")
            await shot(pg,f'{tag}-A-hazard', 3600)
            if tag=='375': await shot(pg,'375-C-near', 4800)
            await shot(pg,f'{tag}-B-quiet', 30000)
            if tag=='375':
                await shot(pg,'375-D-last', 163000)
                await shot(pg,'375-E-wait-gps', js="teeolud.drive.sim=false; teeolud.drive.lastFixAt=0; teeolud.evaluate()")
                await shot(pg,'375-F-gps-lost', js="teeolud.drive.lastFixAt=Date.now()-600000; teeolud.evaluate()")
            await ctx.close()
        await b.close()
        fails=[(n,x) for n,x in results if x]
        print('LAYOUT', 'PASS' if not fails else 'FAIL', fails); print('JS', 'PASS' if not errs else 'FAIL', errs[:3])
asyncio.run(main())
