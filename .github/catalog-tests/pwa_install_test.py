from html.parser import HTMLParser
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
html = (ROOT / 'index.html').read_text()
pwa = (ROOT / 'pwa.js').read_text()
sw = (ROOT / 'sw.js').read_text()
manifest = (ROOT / 'manifest.webmanifest').read_text()

class Tags(HTMLParser):
    def __init__(self):
        super().__init__(); self.meta = {}; self.links = []; self.ids = set(); self.text = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta' and a.get('name'): self.meta[a['name']] = a.get('content', '')
        if tag == 'link': self.links.append(a)
        if a.get('id'): self.ids.add(a['id'])
    def handle_data(self, data): self.text.append(data)

doc = Tags(); doc.feed(html)
assert doc.meta.get('apple-mobile-web-app-capable') == 'yes'
assert doc.meta.get('apple-mobile-web-app-title') == 'ProbyGames'
assert any(x.get('rel') == 'apple-touch-icon' for x in doc.links)
assert any(x.get('rel') == 'manifest' and x.get('href') == 'manifest.webmanifest' for x in doc.links)
assert {'installHelpToggle', 'installHelp', 'updateApp'} <= doc.ids
visible = html + '\n' + manifest
for phrase in ('Safari', 'Add to Home Screen', 'Open as Web App', 'full library backup', 'restore it from Backlog'):
    assert phrase.lower() in visible.lower(), f'missing iOS install guidance: {phrase}'
assert 'display": "standalone"' in manifest
assert 'agm-shell-v105' in sw and "sw.js?v=105" in pwa
assert all(k in sw for k in ('index.html', 'manifest.webmanifest', 'icon-192.png'))

node_test = r'''const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync('pwa.js','utf8');
function setup(hasController){
 const events={}, swEvents={}, els={};
 for(const id of ['installApp','updateApp','installHelpToggle','installHelp']) els['#'+id]={hidden:id==='installApp'||id==='updateApp'||id==='installHelp',disabled:false,attrs:{},handlers:{},setAttribute(k,v){this.attrs[k]=v},addEventListener(k,f){this.handlers[k]=f}};
 let reloaded=false, registered='';
 const serviceWorker={controller:hasController?{}:null,addEventListener(k,f){swEvents[k]=f},register(path,opts){registered=path;return Promise.resolve({path,opts})}};
 const ctx={console,location:{protocol:'https:',hostname:'example.test',reload(){reloaded=true}},navigator:{userAgent:'iPhone',standalone:false,serviceWorker},window:{addEventListener(k,f){events[k]=f}},document:{querySelector(s){return els[s]||null},documentElement:{classList:{add(){}}},addEventListener(){}},localStorage:{value:'saved-library-backup',getItem(k){return this.value},setItem(k,v){this.value=v}}};
 vm.runInNewContext(source,ctx);
 return {events,swEvents,els,get reloaded(){return reloaded},get registered(){return registered},ctx};
}
let first=setup(false);assert.equal(first.registered,'sw.js?v=105');first.swEvents.controllerchange();assert.equal(first.els['#updateApp'].hidden,true,'first install must not show an update notice');
let update=setup(true);update.ctx.localStorage.setItem('library','saved-backlog');update.swEvents.controllerchange();assert.equal(update.els['#updateApp'].hidden,false,'update should be offered when an existing controller changes');update.els['#updateApp'].handlers.click();assert.equal(update.reloaded,true);assert.equal(update.ctx.localStorage.getItem('library'),'saved-backlog','reload handler must preserve local data');
let prevented=false;update.events.beforeinstallprompt({preventDefault(){prevented=true},prompt(){return Promise.resolve()},userChoice:Promise.resolve({outcome:'accepted'})});assert(prevented);assert.equal(update.els['#installApp'].hidden,false);update.events.appinstalled();assert.equal(update.els['#installApp'].hidden,true);
console.log('PWA install guidance, first-install/update distinction, install prompt and reload-with-local-data checks passed');'''
subprocess.run(['node', '-e', node_test], cwd=ROOT, check=True)
print('Manifest, Apple web-app metadata, Home Screen guidance and v105 cache/version checks passed')
