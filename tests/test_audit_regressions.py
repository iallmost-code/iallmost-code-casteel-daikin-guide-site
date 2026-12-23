from pathlib import Path
import unittest
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class AuditRegressions(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.p=sync_playwright().start();cls.b=cls.p.chromium.launch()
 @classmethod
 def tearDownClass(cls):cls.b.close();cls.p.stop()
 def setUp(self):
  self.g=self.b.new_page(viewport={'width':1440,'height':1000});self.g.set_default_timeout(5000);self.errors=[];self.g.on('pageerror',lambda e:self.errors.append(str(e)));self.g.goto((ROOT/'index.html').as_uri())
 def tearDown(self):self.g.close();self.assertEqual(self.errors,[])
 def field(self,id,v,event='input'):self.g.evaluate('([id,v,event])=>{const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event(event,{bubbles:true}))}',[id,str(v),event])
 def nav(self,id):self.g.locator('aside [data-page='+id.removeprefix('page-')+']').click()
 def model(self,model):
  self.nav('page-models');self.field('eu-query',model);self.g.locator('#eu-search').evaluate('(e)=>e.dispatchEvent(new Event("submit",{bubbles:true,cancelable:true}))')
 def charge(self,ref='410',model='OWN',tons=None):
  self.nav('page-charge');self.g.locator('#q-ref [data-r="'+ref+'"]').click();self.field('q-unit',model,'change')
  if tons is not None:self.field('q-tons',tons,'change')
  self.field('q-operation','cool','change');self.field('q-od','85')
 def test_specs_ignore_comparison_rows(self):
  self.model('DC4SEA2410A');self.assertIn('MCA',self.g.locator('#eu-specs').inner_text());self.assertNotIn('CATALOG',self.g.locator('#eu-family').inner_text())
 def test_dc6vs_aliases_have_exact_charge_handoff(self):
  for model,target in [('DC6VSS2410A','DC6VSS'),('DC6VSA241WA','DC6VSA'),('DC6VSS4210AA','DC6VSS')]:
   self.model(model);self.g.locator('[data-eu-tab=charging]').click();self.assertTrue(self.g.locator('#eu-open-charge').is_visible(),model);self.g.locator('#eu-open-charge').click();self.assertEqual(self.g.locator('#q-unit').input_value(),target)
 def test_actual_au_model_selects_2039_airflow(self):
  self.model('DR80SN0603AUA');self.g.locator('[data-eu-tab=airflow]').click();self.g.locator('#eu-air-actions button').click();self.assertEqual(self.g.locator('#ag-manual').input_value(),'2039');self.assertEqual(self.g.locator('#ag-model').input_value(),'DR80SN0603AU*')
 def test_ambiguous_model_pattern_has_no_automatic_airflow(self):
  self.model('DR80SN0603A*A');self.g.locator('[data-eu-tab=airflow]').click();self.assertEqual(self.g.locator('#eu-air-actions button').count(),0);self.assertIn('exact',self.g.locator('#eu-air-context').inner_text().lower())
 def test_faults_respect_fit_size(self):
  self.model('DC9VSA2410A');self.g.locator('[data-eu-tab=faults]').click();self.assertNotIn('DH9VS/DH7VS(60)',self.g.locator('#eu-fault-list').inner_text())
  self.model('DH7VSA6010A');self.g.locator('[data-eu-tab=faults]').click();self.assertNotIn('DC9VS(24-48)',self.g.locator('#eu-fault-list').inner_text())
 def test_conflicting_catalog_metadata_not_applied(self):
  self.model('DX4SQA2410A');self.assertIn('conflict',self.g.locator('#eu-status').inner_text().lower());self.assertEqual(self.g.locator('#eu-manual-list a').count(),0)
 def test_submitting_search_does_not_reset_tab_later(self):
  self.model('DC9VSA3610A');self.g.locator('[data-eu-tab=manuals]').click();self.g.wait_for_timeout(250);self.assertTrue(self.g.locator('#eu-panel-manuals').is_visible())
 def test_txv_superheat_alone_does_not_judge_charge(self):
  self.charge();self.field('q-tsh',10);self.field('q-ss',40);self.field('q-st',60);out=self.g.locator('#q-out').inner_text();self.assertNotIn('add refrigerant',out);self.assertIn('subcooling',out.lower())
 def test_negative_tolerance_rejected(self):
  self.charge();self.field('q-tsc',8);self.field('q-ls',100);self.field('q-lt',92);self.field('q-tol',-1);out=self.g.locator('#q-out').inner_text();self.assertIn('tolerance',out.lower());self.assertNotIn('LOW charge',out)
 def test_positive_line_length_required(self):
  for ref,model,tons in [('410','DZ6VSA','2.0'),('32','DC5SE','1.5')]:
   self.charge(ref,model,tons);self.g.locator('#q-line').evaluate('(e)=>e.open=true');self.field('q-len',-20);self.assertIn('positive',self.g.locator('#q-line-out').inner_text().lower())
 def test_unknown_charge_units_not_added_to_ounces(self):
  self.charge('32','DC5SE','1.5');self.g.locator('#q-line').evaluate('(e)=>e.open=true');self.field('q-len',25);out=self.g.locator('#q-line-out').inner_text();self.assertNotIn('Total:',out);self.assertIn('nameplate',out.lower())
 def test_refrigerant_switch_clears_placeholder(self):
  self.charge('32','DH4SE','3');self.field('q-sp',155);self.assertEqual(self.g.locator('#q-ss').get_attribute('placeholder'),'53');self.g.locator('#q-ref [data-r="410"]').click();self.assertEqual(self.g.locator('#q-ss').get_attribute('placeholder'),'')
 def test_model_switch_clears_measurements(self):
  self.charge('32','DH4SE','3');self.field('q-ss',53);self.field('q-st',61);self.field('q-unit','DH5SE','change');self.assertEqual(self.g.locator('#q-ss').input_value(),'');self.assertEqual(self.g.locator('#q-st').input_value(),'')
 def test_fit_uses_selected_procedure_only(self):
  self.charge('32','DC9VS','2');self.assertEqual(self.g.locator('#q-fit-procedure').count(),1)
  self.field('q-fit-procedure','test','change');self.field('q-ls',100);self.field('q-lt',92);self.assertIn('within target',self.g.locator('#q-out').inner_text())
  self.field('q-fit-procedure','full','change');self.field('q-ls',100);self.field('q-lt',92);self.assertIn('below target',self.g.locator('#q-out').inner_text())
 def test_dh5se5_low_stage_target_is_specific(self):
  self.charge('32','DH5SE','5');self.field('q-ls',100);self.field('q-lt',94);out=self.g.locator('#q-out').inner_text();self.assertIn('within target',out);self.assertNotIn('matches some',out)
 def test_airflow_search_does_not_leave_unrelated_cfm(self):
  self.nav('page-start');self.g.locator('#global-search').fill('AMST24BU1300');self.g.locator('.start-hit[data-sid=sec-air]:visible').first.click();self.assertTrue(self.g.locator('#ag-comparison').is_hidden() or self.g.locator('#ag-model').input_value()=='AMST24BU1300')
 def test_missing_airflow_watts_do_not_get_units(self):
  self.nav('page-air');self.field('ag-model','DR80SN1005C*','change');self.field('ag-pressure','6','change');self.g.locator('[data-ag-tap="1"]').click();self.assertIn('Not available',self.g.locator('#ag-detail').inner_text());self.assertNotIn('N/A* W',self.g.locator('#ag-detail').inner_text())
 def test_amst_t9_source_conflict_resolved_by_pdf(self):
  text=self.g.locator('#reference-67').text_content();self.assertNotIn('looks like a copy error',text);self.assertIn('Table 9',text)
 def test_dmvt_conflicting_values_flagged(self):
  self.assertGreater(self.g.locator('#reference-73 .reference-data-warning').count(),0)
 def test_airflow_print_black_text_and_source(self):
  self.nav('page-air');self.g.emulate_media(media='print');self.g.evaluate('window.dispatchEvent(new Event("beforeprint"))');self.assertEqual(self.g.locator('#ag-cfm').evaluate('(e)=>getComputedStyle(e).color'),'rgb(17, 17, 17)');self.assertTrue(self.g.locator('#ag-raw table').is_visible());self.g.evaluate('window.dispatchEvent(new Event("afterprint"))')

 def test_equipment_airflow_clears_prior_reference_search(self):
  self.nav('page-air');self.g.locator('#global-search').fill('DMVT');self.assertTrue(self.g.locator('#airflow-guide').is_hidden())
  self.model('DR80SN0603AUA');self.g.locator('[data-eu-tab=airflow]').click();self.g.locator('#eu-air-actions button').click();self.assertTrue(self.g.locator('#airflow-guide').is_visible());self.assertEqual(self.g.locator('#ag-manual').input_value(),'2039')
 def test_reference_search_print_keeps_results(self):
  self.nav('page-air');self.g.locator('#global-search').fill('DMVT');self.g.emulate_media(media='print');self.g.evaluate('window.dispatchEvent(new Event("beforeprint"))');self.assertTrue(self.g.locator('#reference-73').is_visible());self.g.evaluate('window.dispatchEvent(new Event("afterprint"))')
 def test_fit_below_80_adjustment_is_test_only(self):
  self.charge('32','DC6VSA','2');self.field('q-od',75)
  for procedure,sc in [('test',10),('full',12)]:
   self.field('q-fit-procedure',procedure,'change');self.field('q-ls',100);self.field('q-lt',100-sc);self.assertIn('within target',self.g.locator('#q-out').inner_text())
 def test_airflow_only_amst_model_opens_original_source(self):
  self.model('AMST36CU1300');self.assertNotIn('QminCFM',self.g.locator('#eu-specs').inner_text());self.g.locator('#eu-open-equipment').click();self.assertTrue(self.g.locator('#reference-85').is_visible())
 def test_dh9vs_4_ton_shows_spec_sheet_without_verdict(self):
  self.charge('32','DH9VS','4');self.field('q-ls',100);self.field('q-lt',89);out=self.g.locator('#q-out').inner_text()
  self.assertIn('No target printed',out);self.assertIn('11 ± 1',out);self.assertIn('does not list a 4-ton',out);self.assertNotIn('within target',out)
 def test_se_heat_pump_cards_list_superheat_for_every_tonnage(self):
  # IOD-4047A p11 and IOD-4064A p11 print one cooling superheat per tonnage; the cards must carry all of them
  def card(model):return self.g.evaluate("(m)=>{const c=[...document.querySelectorAll('details.ref-card')].find(d=>d.querySelector('summary')&&d.querySelector('summary').textContent.trim().toUpperCase().startsWith(m));return c?c.textContent.replace(/\\s+/g,' '):''}",model)
  dh4=card('DH4SE');dh5=card('DH5SE')
  for want in ['1.5 ton 19 ± 1°F','2.0 ton 19 ± 1°F','2.5 ton 17 ± 1°F','3.0 ton 15 ± 1°F','3.5 ton 16 ± 1°F','4.0 ton 16 ± 1°F','5.0 ton 16 ± 1°F']:self.assertIn(want,dh4,'DH4SE '+want)
  for want in ['1.5 ton 19 ± 1°F','2.0 ton 18 ± 1°F','2.5 ton 15 ± 1°F','3.0 ton 16 ± 1°F','3.5 ton 16 ± 1°F','4.0 ton 16 ± 1°F']:self.assertIn(want,dh5,'DH5SE '+want)
  self.assertIn('Two Stage (5-Ton): superheat 16 ± 1°F (low stage, cooling); subcool 6 ± 1°',dh5)
 def test_dh4se_dh5se_liquid_chart_reaches_printed_675_psig(self):
  for model in ('DH4SE','DH5SE'):
   self.charge('32',model,'3');self.assertAlmostEqual(self.g.evaluate("()=>{const P=window.__chgcalc.r32pt();return window.__chgcalc.satIn(P.liq,675)}"),156,places=6,msg=model)
 def test_fit_network_card_keeps_printed_led_causes_and_fixes(self):
  # 3P761829-1B p.47: the Green 1 Steady Flash row prints two causes and an installation-type check
  import pathlib
  html=(pathlib.Path(__file__).resolve().parent.parent/'index.html').read_text(encoding='utf-8')
  for want in ['Unit is installed as a legacy/traditional system','Check installation type (legacy/traditional or communicating)','Check for shorts in low voltage wiring','Depress learn button. Verify wiring connection.']:self.assertIn(want,html,want)
 def test_coresense_and_leak_board_cards_do_not_add_advice_the_manual_omits(self):
  import pathlib
  html=(pathlib.Path(__file__).resolve().parent.parent/'index.html').read_text(encoding='utf-8')
  for gone in ['before condemning the compressor','before condemning the module','Check each item in order','replace the sensor only','the connector issue can\'t be isolated','sits on the indoor coil drain pan']:self.assertNotIn(gone,html,gone)
  for want in ['Check TXV bulb installation (size, location and contact)'.lower(),'relace both the sensor [printed this way in the manual','Check system pressures and lines for any leaks. Re-Check HVAC performance after addressing any issues.']:self.assertIn(want.lower(),html.lower(),want)
 def test_heat_pump_cooling_check_says_undercharged_or_overcharged_with_action(self):
  # Daikin: if subcooling is low, add charge; if high, remove charge (3P761829-1B p.31, 3P679063-5L p.26, 3P731493-1, IOD-4047A p.11)
  for ref,model,tons,ls,lt,want in [('410','DZ6VSA','3.0',105,93,'UNDERCHARGED'),('410','DZ6VSA','3.0',105,88,'OVERCHARGED'),('32','DH4SE','3',105,93,'OVERCHARGED'),('32','DH4SE','3',105,100,'UNDERCHARGED')]:
   self.charge(ref,model,tons);self.field('q-ls',ls);self.field('q-lt',lt)
   if model=='DH4SE':self.field('q-sp',140);self.field('q-st',55 if want=='OVERCHARGED' else 75)
   out=self.g.locator('#q-out').inner_text();self.assertIn(want,out,model);self.assertIn('What to do',out)
 def test_fit_r32_gives_an_answer_before_test_or_full_is_picked(self):
  self.charge('32','DH6VS','3');self.field('q-ls',105);self.field('q-lt',100);out=self.g.locator('#q-out').inner_text()
  self.assertIn('UNDERCHARGED',out);self.assertIn('TEST',out);self.assertIn('FULL',out);self.assertNotIn('Select the manufacturer cooling procedure',out)
 def test_heat_pump_heating_mode_points_to_cooling_check_and_switch_button_works(self):
  self.charge('32','DH4SE','3');self.field('q-operation','heat','change')
  self.charge('410','DZ6VSA','3.0');self.field('q-operation','heat','change');out=self.g.locator('#q-out').inner_text()
  self.assertIn('Switch to Cooling',out);self.assertIn('line set weigh-in',out.lower());self.assertNotIn('remove refrigerant',out)
  self.g.locator('#q-out .calc-switch').click();self.assertEqual(self.g.locator('#q-operation').input_value(),'cool')
 def test_fit_r32_test_and_full_that_disagree_ask_which_procedure(self):
  self.charge('32','DH6VS','3');self.field('q-ls',105);self.field('q-lt',93);out=self.g.locator('#q-out').inner_text()
  self.assertIn('pick the one you are running',out);self.assertIn('TEST',out);self.assertIn('FULL',out)
 def test_picking_test_or_full_keeps_the_entered_readings(self):
  self.charge('32','DH6VS','3');self.field('q-ls',105);self.field('q-lt',93);self.field('q-fit-procedure','test','change')
  self.assertEqual(self.g.locator('#q-ls').input_value(),'105');self.assertEqual(self.g.locator('#q-lt').input_value(),'93')
  self.assertIn('OVERCHARGED',self.g.locator('#q-out').inner_text())
  self.field('q-fit-procedure','full','change');self.assertIn('UNDERCHARGED',self.g.locator('#q-out').inner_text())
 def heat(self,model,tons,od,ret,vap=None,suc=None):
  self.charge('32',model,tons);self.field('q-operation','heat','change');self.field('q-od',od);self.field('q-hret',ret)
  if vap is not None:self.field('q-hvap',vap)
  if suc is not None:self.field('q-hsuc',suc)
  return self.g.locator('#q-out').inner_text()
 def test_heating_chart_values_match_printed_pages(self):
  # SS-DH7VS-R32 "Heating Charging": DH7VSA2410A* 17F/70F = 308/56; DH7VSA3610A* 35F/65F = 342/71
  for model,tons,od,ret,vap,suc in [('DH7VS','2',17,70,308,56),('DH7VS','3',35,65,342,71),('DH6VS','1.5',17,61,297,58),('DH9VS','2',17,70,339,59)]:
   out=self.heat(model,tons,od,ret,vap,suc);self.assertIn('match Daikin',out,model);self.assertIn(str(vap)+' psig',out,model);self.assertIn(str(suc)+' psig',out,model)
 def test_heating_tolerances_are_20_and_5_psig(self):
  for vap,suc,ok in [(328,61,True),(288,51,True),(329,56,False),(287,56,False),(308,62,False),(308,50,False)]:
   out=self.heat('DH7VS','2',17,70,vap,suc);self.assertEqual('do NOT match' not in out,ok,(vap,suc));self.assertNotIn('UNDERCHARGED',out)
 def test_heating_between_points_and_outside_chart(self):
  self.assertIn('between chart points',self.heat('DH7VS','2',18,70,310,58))
  self.assertIn('weigh in',self.heat('DH7VS','2',10,70,300,56).lower())
  self.assertNotIn('match Daikin',self.heat('DH7VS','2',17,70,308))
 def test_no_mode_selected_offers_cooling_and_heating_buttons(self):
  self.charge('32','DH6VS','3');self.field('q-operation','','change');self.g.locator('#q-out .calc-switch',has_text='HEATING').click()
  self.assertEqual(self.g.locator('#q-operation').input_value(),'heat');self.assertTrue(self.g.locator('#q-hvap').is_visible())
 def tc(self,model,tons,sc,sh):
  self.charge('32',model,tons);self.field('q-ls',105);self.field('q-lt',105-sc)
  if sh is not None:self.field('q-ss',45);self.field('q-st',45+sh)
  return self.g.locator('#q-out > strong').inner_text()
 def test_tc_targets_and_txv_steps(self):
  # IOD-4056B p.11 and IOD-4061C p.9
  for model,tons,sc,sh in [('DH7TC','3',6,16),('DH7TC','5',6,16),('DC7TC','3',7,11),('DC7TC','5',6,11)]:
   self.assertIn('within target',self.tc(model,tons,sc,sh),(model,tons))
   self.assertIn('UNDERCHARGED',self.tc(model,tons,sc-3,sh+4),(model,tons))
   self.assertIn('OVERCHARGED',self.tc(model,tons,sc+3,sh-4),(model,tons))
   self.assertIn('do not add',self.tc(model,tons,sc-3,sh-4),(model,tons))
   self.assertIn('do not remove',self.tc(model,tons,sc+3,sh+4),(model,tons))
   self.assertIn('enter the suction',self.tc(model,tons,sc-3,None),(model,tons))
 def test_tc_pressure_tables_and_line_set(self):
  self.charge('32','DH7TC','3');self.assertEqual(self.g.evaluate('()=>[__chgcalc.satIn(__chgcalc.r32pt().liq,675),__chgcalc.satIn(__chgcalc.r32pt().suc,40)]'),[156,-7])
  for model,rate,out in [('DH7TC',2,'19.3'),('DC7TC',0,'21')]:
   self.charge('32',model,'3');self.field('q-pipe',rate,'change');self.field('q-len',50);self.assertIn(out,self.g.locator('#q-line-out').text_content(),model)
 def test_dh7tc_heating_superheat_is_5(self):
  self.charge('32','DH7TC','3');self.field('q-operation','heat','change');self.g.locator('#q-heating-location').check()
  self.field('q-ss',30);self.field('q-st',35);out=self.g.locator('#q-out').inner_text()
  self.assertIn('within reference',out);self.assertIn('by weight',out);self.assertNotIn('UNDERCHARGED',out)
