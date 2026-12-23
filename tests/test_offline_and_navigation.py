from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import shutil
import tempfile
import unittest
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if getattr(self.server,'unavailable',False):
   self.send_error(503,'Offline fallback test');return
  super().do_GET()
class OfficeFlows(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.site=Path(cls.tmp.name)
  for name in ['index.html','sw.js','manifest.webmanifest']:shutil.copy(ROOT/name,cls.site/name)
  shutil.copytree(ROOT/'icons',cls.site/'icons')
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(cls.site)))
  cls.thread=Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
  cls.url='http://127.0.0.1:'+str(cls.server.server_port)+'/'
  cls.p=sync_playwright().start();cls.b=cls.p.chromium.launch()
 @classmethod
 def tearDownClass(cls):cls.b.close();cls.p.stop();cls.server.shutdown();cls.server.server_close();cls.tmp.cleanup()
 def setUp(self):
  self.context=self.b.new_context(viewport={'width':1440,'height':1000});self.g=self.context.new_page();self.errors=[];self.g.on('pageerror',lambda e:self.errors.append(str(e)));self.g.set_default_timeout(10000);self.g.goto(self.url)
 def tearDown(self):self.server.unavailable=False;self.context.close();self.assertEqual(self.errors,[])
 def test_all_sidebar_destinations_and_desktop_widths(self):
  for width in [800,1024,1440,1920]:
   self.g.set_viewport_size({'width':width,'height':1000})
   for label in self.g.locator('aside [data-page]').all():
    if width<=900:
     self.g.locator('#menu-open').click();self.g.locator('aside [data-page=start]').wait_for(state='visible')
    if not label.is_visible():continue
    dest='page-'+label.get_attribute('data-page');label.click()
    if dest in ('page-start','page-wiring'):
     self.assertTrue(self.g.locator('#view').is_visible())
     self.assertTrue(self.g.locator('.grid' if dest=='page-start' else '#view article .open').first.is_visible())
     continue
    self.assertTrue(self.g.locator('#'+dest).is_checked())
    self.assertGreater(self.g.locator('main .section-block:visible').count(),0,dest)
 def test_header_search_routes_faults_and_clears(self):
  self.g.locator('#global-search').fill('EA1');self.assertGreater(self.g.locator('.start-hit:visible').count(),0)
  self.g.locator('.start-hit[data-sid=sec-fault-codes]:visible').first.click();self.assertTrue(self.g.locator('#sec-fault-codes').is_visible())
  self.g.locator('#global-search').fill('');self.assertEqual(self.g.locator('#sec-fault-codes .section-search').input_value(),'')
 def test_offline_reload_retains_navigation_lookup_and_calculation(self):
  self.g.wait_for_function('navigator.serviceWorker.controller !== null')
  self.assertIn('Saved',self.g.locator('#offline-status').inner_text());self.context.set_offline(True);self.server.unavailable=True;response=self.g.reload();self.assertEqual(response.status,200)
  # Chromium may reset navigator.onLine on a worker navigation. Also deny
  # the origin so this test proves a cached fallback, not a network response.
  self.g.wait_for_function('document.getElementById("offline-status").textContent.includes("Saved") || document.getElementById("offline-status").textContent.includes("saved")')
  self.g.locator('aside [data-page=models]').click();self.g.locator('#eu-query').fill('AMST36CU1300');self.g.locator('#eu-search button').click();self.assertTrue(self.g.locator('#eu-workspace').is_visible())
  self.g.locator('aside [data-page=charge]').click();self.g.locator('#q-ref [data-r="32"]').click();self.g.locator('#q-unit').select_option('DH4SE');self.g.locator('#q-operation').select_option('cool')
  for id,value in [('q-od','85'),('q-ls','100'),('q-lt','92')]:self.g.locator('#'+id).fill(value)
  self.assertIn('Subcooling within target',self.g.locator('#q-out').inner_text())
 def test_waiting_update_activates_its_saved_release_offline(self):
  self.g.wait_for_function('navigator.serviceWorker.controller !== null')
  old_html=(self.site/'index.html').read_text();old_sw=(self.site/'sw.js').read_text()
  try:
   (self.site/'index.html').write_text(old_html.replace('</body>','<script>window.__auditRelease="B";</script></body>'))
   import re
   (self.site/'sw.js').write_text(re.sub(r"const CACHE='[^']+';","const CACHE='daikin-guide-audit-release-B';",old_sw))
   self.g.evaluate('async()=>{const r=await navigator.serviceWorker.getRegistration();await r.update()}')
   self.g.wait_for_function('!document.getElementById("update-guide").hidden')
   self.context.set_offline(True)
   self.g.locator('#update-guide').click();self.g.wait_for_function('window.__auditRelease === "B"')
   self.assertEqual(self.g.evaluate('caches.keys()'),['daikin-guide-audit-release-B'])
  finally:
   (self.site/'index.html').write_text(old_html);(self.site/'sw.js').write_text(old_sw)

 def test_bookmark_survives_reload_and_call_notes_are_temporary(self):
  g=self.g
  g.locator('.lower [data-save]').first.click()
  g.locator('aside [data-mode=Notes]').click()
  g.locator('#notes textarea').fill('Test only')
  g.keyboard.press('Escape')
  g.reload()
  g.locator('aside [data-mode=Notes]').click()
  self.assertEqual(g.locator('#notes textarea').input_value(),'')
  g.keyboard.press('Escape')
  g.locator('aside [data-mode=Saved]').click()
  g.locator('#list .open').filter(has_text='0097').click()
  self.assertTrue(g.locator('#tsb-c-gn-pt-0097').is_visible())
  self.assertTrue(g.locator('#tsb-c-gn-pt-0097').evaluate('card=>card.open'))
  g.locator('aside [data-mode=Recent]').click()
  self.assertIn('0097',g.locator('#list').inner_text())

 def test_exact_fault_keyboard_shortcut(self):
  g=self.g
  g.keyboard.press('Control+k')
  g.locator('#global-search').fill('EA1')
  self.assertIn('DR80TC',g.locator('#inline .open').first.inner_text())
  g.keyboard.press('Enter')
  self.assertTrue(g.locator('tr.codehit').is_visible())
  self.assertIn('EA1',g.locator('tr.codehit').inner_text())

 def test_diagnostic_form_keeps_draft_across_tools_and_prints_only_report(self):
  g=self.g
  g.locator('#open-report').click()
  fields=g.locator('#diagnostic input')
  self.assertEqual(fields.count(),49)
  fields.first.fill('00731')
  fields.nth(7).fill('AMST36CU1300')
  g.locator('#diagnostic [data-jump="2"]').click()
  fields.last.fill('1.45 Ω')
  g.locator('aside [data-page=air]').click()
  self.assertTrue(g.locator('#diagnostic').is_hidden())
  g.locator('#open-report').click()
  self.assertEqual(fields.nth(7).input_value(),'AMST36CU1300')
  g.emulate_media(media='print')
  self.assertTrue(g.locator('header.casteel-header').is_hidden())
  self.assertTrue(g.locator('#open-report').is_hidden())
  values=g.locator('#diagnostic .paper-value')
  self.assertTrue(values.first.is_visible())
  self.assertEqual(values.first.inner_text(),'00731')
  self.assertEqual(values.last.inner_text(),'1.45 Ω')
  g.emulate_media(media='screen')
  g.once('dialog',lambda d:d.dismiss())
  g.locator('#clear-report').click()
  self.assertEqual(fields.first.input_value(),'00731')
  g.once('dialog',lambda d:d.accept())
  g.locator('#clear-report').click()
  self.assertTrue(fields.evaluate_all('els=>els.every(x=>!x.value)'))
  self.assertTrue(values.evaluate_all('els=>els.every(x=>!x.textContent)'))

 def test_phone_and_tablet_layout_fits_and_menu_works(self):
  g=self.g
  for width in [320,390,810]:
   g.set_viewport_size({'width':width,'height':800})
   for page in ['fault','charge','models','catalog','wiring']:
    g.locator('aside [data-page=start]').wait_for(state='hidden')
    g.locator('#menu-open').click();g.locator('aside [data-page='+page+']').click()
    self.assertLessEqual(g.evaluate('document.documentElement.scrollWidth'),width,(width,page))
   g.locator('#menu-open').click();g.locator('#open-report').click()
   self.assertTrue(g.locator('#diagnostic').is_visible())
   self.assertLessEqual(g.evaluate('document.documentElement.scrollWidth'),width,(width,'report'))
  g.set_viewport_size({'width':1440,'height':1000})
  self.assertFalse(g.locator('#menu-open').is_visible())
  self.assertTrue(g.locator('aside [data-page=start]').is_visible())

 def test_charge_readings_copy_to_the_diagnostic_form(self):
  g=self.g
  def box(name):
   return g.locator('#diagnostic section').nth(2).locator('label',has_text=name).locator('input')
  g.locator('aside [data-page=charge]').click()
  self.assertTrue(g.locator('#q-to-form').is_hidden())
  g.locator('#q-ref [data-r="32"]').click();g.select_option('#q-unit','DH7TC');g.select_option('#q-operation','cool')
  for i,v in [('q-od','85'),('q-lp','360'),('q-lt','100'),('q-sp','140'),('q-st','65')]:g.fill('#'+i,v)
  g.locator('#q-to-form').click()
  self.assertTrue(g.locator('#diagnostic').is_visible())
  expected={'Suction pressure':'140 psig','Liquid pressure':'360 psig','Ambient temp':'85 °F','Target subcool':'6 ± 1 °F','Target SH':'16 ± 1 °F','Actual subcool':'7 °F','Actual SH':'17 °F','VSAT':'48 °F','LSAT':'107 °F'}
  for name,value in expected.items():self.assertEqual(box(name).input_value(),value,name)
  box('Compressor amps').fill('9.1')
  g.locator('aside [data-page=charge]').click();g.fill('#q-lt','90')
  g.once('dialog',lambda d:d.dismiss());g.locator('#q-to-form').click()
  self.assertTrue(g.locator('#diagnostic').is_hidden())
  g.locator('#open-report').click()
  self.assertEqual(box('Actual subcool').input_value(),'7 °F')
  g.locator('aside [data-page=charge]').click();g.fill('#q-lp','');g.fill('#q-lt','')
  g.once('dialog',lambda d:d.accept());g.locator('#q-to-form').click()
  for name in ['Liquid pressure','LSAT','Actual subcool']:self.assertEqual(box(name).input_value(),'',name)
  self.assertEqual(box('Compressor amps').input_value(),'9.1')

 def test_diagnostic_form_offline_and_reload(self):
  g=self.g
  g.wait_for_function('navigator.serviceWorker.controller !== null')
  g.locator('#open-report').click()
  g.locator('#diagnostic input').first.fill('sample job')
  self.context.set_offline(True)
  g.reload()
  g.locator('#open-report').click()
  self.assertEqual(g.locator('#diagnostic input').first.input_value(),'sample job')
  g.locator('#diagnostic input').last.fill('2 Ω')
  self.assertEqual(g.locator('#diagnostic input').last.input_value(),'2 Ω')

 def test_diagnostic_form_is_saved_until_cleared(self):
  g=self.g
  g.locator('#open-report').click()
  fields=g.locator('#diagnostic input')
  values=['field '+str(i) for i in range(49)]
  for i,value in enumerate(values):fields.nth(i).fill(value)
  g.reload();g.locator('#open-report').click()
  self.assertEqual([fields.nth(i).input_value() for i in range(49)],values)
  g.once('dialog',lambda d:d.dismiss());g.locator('#clear-report').click()
  g.reload();g.locator('#open-report').click()
  self.assertEqual(fields.first.input_value(),'field 0')
  g.once('dialog',lambda d:d.accept());g.locator('#clear-report').click()
  g.reload();g.locator('#open-report').click()
  self.assertEqual([fields.nth(i).input_value() for i in range(49)],['']*49)
  self.assertIsNone(g.evaluate("localStorage.getItem('daikin.report.v1')"))
