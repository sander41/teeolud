import os, pathlib
HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path(os.environ.get('TEEOLUD_APP', HERE.parent / 'index.html')).resolve()
APP_URL = APP.as_uri()
OUT = pathlib.Path(os.environ.get('TEEOLUD_OUT', HERE / 'out')); OUT.mkdir(exist_ok=True)
LEAFLET_DIR = os.environ.get('TEEOLUD_LEAFLET')   # optional local leaflet/dist folder (offline)
FONT_DIR = os.environ.get('TEEOLUD_FONTS')        # optional local @fontsource/nunito/files folder (offline)
import asyncio, time, json
from playwright.async_api import async_playwright

INIT = """
window.__said = [];
class FakeUtt { constructor(t){ this.text=t; this.volume=1; } }
window.SpeechSynthesisUtterance = FakeUtt;
Object.defineProperty(window, 'speechSynthesis', { value: {
  getVoices(){ return [{lang:'et-EE', name:'Test Eesti'}]; },
  speak(u){ if (u.volume !== 0 && u.text.trim()) window.__said.push(u.text); },
  cancel(){}, addEventListener(){}
}});
"""

import math
def to3301(lat, lon):
    a=6378137.0; f=1/298.257222101; e=math.sqrt(2*f-f*f)
    p1,p2,p0,l0=map(math.radians,(59.33333333333334,58.0,57.51755393055556,24.0))
    m=lambda p: math.cos(p)/math.sqrt(1-(e*math.sin(p))**2)
    t=lambda p: math.tan(math.pi/4-p/2)/((1-e*math.sin(p))/(1+e*math.sin(p)))**(e/2)
    n=(math.log(m(p1))-math.log(m(p2)))/(math.log(t(p1))-math.log(t(p2)))
    F=m(p1)/(n*t(p1)**n); r0=a*F*t(p0)**n
    la,lo=math.radians(lat),math.radians(lon); r=a*F*t(la)**n; th=n*(lo-l0)
    return {'x':500000+r*math.sin(th),'y':6375000+r0-r*math.cos(th)}
def onseg(fr): return to3301(59.0+(58.925554-59.0)*fr, 24.55+(24.460277-24.55)*fr)
CHECKS=[]
async def main():
    now = int(time.time()*1000)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':375,'height':667}, device_scale_factor=2, is_mobile=True, has_touch=True, geolocation={'latitude':59.0,'longitude':24.55}, permissions=['geolocation'])
        pg = await ctx.new_page()
        await pg.add_init_script(INIT)
        errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        async def handle(route):
            u=route.request.url
            if u.startswith('file:'): return await route.continue_()
            if 'pelias' in u:
                c=[24.75,59.43] if 'Tallinn' in u else [26.72,58.38]
                return await route.fulfill(json={'features':[{'geometry':{'coordinates':c}}]})
            if 'directions' in u:
                st=[24.75,59.43]
                try: st=json.loads(route.request.post_data)['coordinates'][0]
                except Exception: pass
                return await route.fulfill(json={'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'LineString','coordinates':[st,[24.460277,58.925554],[25.398987,59.171017],[26.435833,59.364999],[26.72,58.38]]},'properties':{'summary':{'distance':186000,'duration':8400}}}]})
            if 'vms_traffic_signs' in u:
                def sg(i,fr,ang,w,lim,km): return {'attributes':{'objectid':i,'road_nr':4,'road_name':'Tallinn-Pärnu','road_km':km,'angle':ang,'speed_limit':lim,'warning':w,'data_retrieved_at':now,'last_import_successful':1},'geometry':onseg(fr)}
                return await route.fulfill(json={'features':[sg(1,0.15,200,'animalsOnRoad',90,12.4),sg(2,0.15,20,'roadworks',50,12.4),sg(3,0.45,200,'slipperyRoad',None,27.1),sg(6,0.4502,200,None,70,27.1),sg(4,0.7,200,None,90,41.0),sg(5,0.8,200,'otherDangers',80,46.3)]})
            if 'operative_info' in u:
                if '/MapServer/1/' in u:
                    return await route.fulfill(json={'features':[{'attributes':{'objectid':9,'importance':'H','created_at':now,'road_nr':4},'geometry':onseg(0.3)}]})
                return await route.fulfill(json={'features':[{'attributes':{'objectid':5,'worktype_code':'T1007_ROADKILL_SMALL','priority':'P1_LOW'},'geometry':onseg(0.55)}]})
            if '/waze' in u:
                return await route.fulfill(json={'features':[{'attributes':{'objectid':1,'waze_id':'a','alert_type':'HAZARD_ON_ROAD_POT_HOLE','published_at':now},'geometry':onseg(0.6)},{'attributes':{'objectid':2,'waze_id':'b','alert_type':'HAZARD_ON_ROAD_OBJECT','published_at':now},'geometry':onseg(0.95)}]})
            if 'road_cameras' in u:
                return await route.fulfill(json={'features':[
                 {'attributes':{'site_name':'Tõrenurme','closest_weather_station':'Tõrenurme','distance':0.0,'air_temp':0.5,'road_temp':4.5,'road_status':'DRY','weather_time':now},'geometry':{'x':580000,'y':6560000}}]})
            if 'tarktee' in u:
                return await route.fulfill(json={'features':[
                 {'attributes':{'site_name':'Orgita','road_status':'MOIST','road_temp':-1.2,'air_temp':-2,'precipitation_type':'NO_PRECIPITATION','precipitation_intensity':0,'measurement_time':now},'geometry':{'x':526509.95,'y':6531914.36}},
                 {'attributes':{'site_name':'Sõmeru','road_status':'WET_AND_CHEMICAL','road_temp':-2.4,'air_temp':-3,'precipitation_type':'SNOW','precipitation_intensity':0.4,'measurement_time':now},'geometry':{'x':638486.19,'y':6583289.75}}]})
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
        await pg.route('**/*', handle)
        await pg.goto(APP_URL)
        await pg.wait_for_timeout(800)
        await pg.wait_for_timeout(500)
        print('font:', await pg.evaluate("document.fonts.check('700 20px Nunito')"))
        await pg.screenshot(path=str(OUT / 'p0.png'))
        # One tap on Sõida without planning first
        await pg.evaluate("document.getElementById('sim-toggle').checked=true; document.getElementById('drive-btn').click()")
        await pg.wait_for_timeout(2500)
        print('driving on after one tap:', await pg.eval_on_selector('#drive','e=>e.classList.contains("on")'))
        print('stations:', await pg.evaluate("JSON.stringify(teeolud.stations())"))
        async def snap(name, along=None):
            if along is not None:
                await pg.evaluate(f"teeolud.drive.along={along}; teeolud.evaluate()")
            await pg.wait_for_timeout(150)
            await pg.screenshot(path=str(OUT / f'{name}.png'))
            bad = await pg.evaluate("""(() => { const out=[]; const vw=innerWidth, vh=innerHeight;
              document.querySelectorAll('#drive *').forEach(e => { if (e.closest('.d-debug') || !e.offsetParent || !e.textContent.trim() || e.children.length) return;
                const r=e.getBoundingClientRect(); const cut = getComputedStyle(e).textOverflow==='ellipsis';
                if (!cut && e.scrollWidth > e.clientWidth+2) out.push('width:'+e.className+':'+e.textContent.slice(0,20));
                if (r.right>vw+1||r.bottom>vh+1) out.push('offscreen:'+e.className+':'+e.textContent.slice(0,20));
                const p=e.closest('.d-band,.d-line,.d-sign'); if (p) { const q=p.getBoundingClientRect(); if (r.bottom>q.bottom+1||r.top<q.top-1) out.push('clipped:'+e.className+':'+e.textContent.slice(0,20)); }
              }); return out; })()""")
            CHECKS.append((name, bad))
            txt = await pg.evaluate("""[...document.querySelectorAll('#drive .d-fit')].map(e=>e.textContent+'['+e.style.fontSize+']').join(' | ')""")
            print(name, '→', txt)
        await snap('b0', 500)
        await snap('b05', 4600)
        await snap('b1', 30000)
        await pg.set_viewport_size({'width':320,'height':490}); await snap('n320', 30000); await pg.set_viewport_size({'width':375,'height':667})
        await pg.evaluate("document.body.classList.toggle('light')") if False else None
        await pg.evaluate("document.getElementById('d-theme').click()"); await snap('b1light', 30000); await pg.evaluate("document.getElementById('d-theme').click()")
        await snap('b2', 60000)      # just past Orgita
        await snap('b2j', 57000)     # GPS jitter backwards: Orgita must stay gone
        dbg = await pg.inner_text('#d-debug'); print('debug(sim):', dbg.replace('\n',' | '))
        await pg.evaluate("document.getElementById('d-stop').click()")
        # Real GPS mode
        await pg.evaluate("document.getElementById('sim-toggle').checked=false; document.getElementById('drive-btn').click()")
        await pg.wait_for_timeout(2000)
        await snap('g1')
        dbg = await pg.inner_text('#d-debug'); print('debug(gps):', dbg.replace('\n',' | '))
        await ctx.set_geolocation({'latitude':58.93,'longitude':24.47})
        await pg.evaluate("document.getElementById('d-refresh').click()")
        await pg.wait_for_timeout(2000)
        await snap('g2')
        dbg = await pg.inner_text('#d-debug'); print('debug(after refresh):', dbg.replace('\n',' | '))
        # Off route: far from the line, twice, with a short off-route timer
        await pg.evaluate("teeolud.DRIVE.OFF_ROUTE_MS=500; teeolud.DRIVE.REROUTE_GAP_MS=0")
        await ctx.set_geolocation({'latitude':59.10,'longitude':24.20})
        await pg.evaluate("document.getElementById('d-refresh').click()"); await pg.wait_for_timeout(1200)
        await pg.evaluate("document.getElementById('d-refresh').click()"); await pg.wait_for_timeout(2500)
        await snap('g3')
        await pg.evaluate("document.getElementById('d-stop').click()")
        print('watch cleared:', await pg.evaluate("teeolud.drive.watchId===null"))
        print('=== COPIED LOG ===')
        print(await pg.evaluate("teeolud.logText()"))
        await pg.evaluate("document.getElementById('log-copy').click()")
        await pg.wait_for_timeout(300)
        print('toast:', await pg.inner_text('#toast'))
        print('errors:', errs)
        fails=[(n,b) for n,b in CHECKS if b]
        print('LAYOUT', 'PASS' if not fails else 'FAIL', fails)
        print('JS', 'PASS' if not errs else 'FAIL')
        # Location denied → no route, clear message
        ctx2 = await b.new_context(viewport={'width':375,'height':667})
        pg2 = await ctx2.new_page(); await pg2.route('**/*', handle)
        await pg2.goto(APP_URL); await pg2.wait_for_timeout(500)
        await pg2.evaluate("document.getElementById('go-btn').click()")
        await pg2.wait_for_timeout(2500)
        print('DENIED toast:', await pg2.inner_text('#toast'), '| drive on:', await pg2.eval_on_selector('#drive','e=>e.classList.contains("on")'))
        await b.close()
asyncio.run(main())
