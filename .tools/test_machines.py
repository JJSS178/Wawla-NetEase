# -*- coding: utf-8 -*-
"""Exercise the linked packs' actual production clocks in memory, without a game save."""
import copy
import json
import os
import sys
import unittest

from test_support import Case, Obj, MC, ROOT, server, enums, read, RP, read_json, BP, SRC
from test_display import Control
from WawlaScripts.common.machines import COLLECTOR, COMPRESSOR, TABLE, MACHINES, FURNACES, enabled
from WawlaScripts.client.session import Session
from WawlaScripts.client.targeting import Focus
from WawlaScripts.client.machines import ratio, percent
from WawlaScripts.client.hud import Tooltip
from WawlaScripts.client.layout import bounds
from WawlaScripts.server.machines import machine_snapshot
from WawlaScripts.server.system import Inspector, Request
from WawlaScripts.config import preferences, VERSION

BASE = os.path.dirname(ROOT)
AV = os.path.join(BASE, u'无尽', 'Argostar-1.0.159', 'behavior_pack')
PE = os.path.join(BASE, 'ProjectE', 'src', 'behavior_pack_projecte')
if os.path.isdir(AV):
    sys.path.insert(0, AV.encode(sys.getfilesystemencoding()))
    from AvaritiaScript.machineSystem import AvaritiaMachineServerSystem as Neutrons
    from AvaritiaScript.blocks.extreme_crafting_tableServerSystem import extreme_crafting_tableServerSystem as Table
if os.path.isdir(PE):
    sys.path.insert(0, PE)
    from ProjectE.core import stacks
    from ProjectE.core.machine import Machine
    from ProjectE.data.catalog import MACHINES as PE_MACHINES

POS = (21, 64, -12)
DIM = 2
COORD = (DIM,) + POS
IRON = MC + 'iron_block'
PRODUCT = 'yzcen:singularity_iron'
TITLES = {IRON: '铁块', PRODUCT: '奇点-铁', 'yzcen:resource_neutron_pile': '中子素尘埃',
          MC+'iron_ore': '铁矿石', MC+'iron_ingot': '铁锭', MC+'coal': '煤炭', MC+'diamond': '钻石',
          'js:dm_furnace':'暗物质熔炉', 'js:rm_furnace':'红物质熔炉', MC+'charcoal':'木炭',
          'js:klein_star_1':'一级卡莱恩能量之星', MC+'redstone':'红石粉'}


class MachineCase(Case):
    def setUp(self):
        Case.setUp(self)
        self.systems={}
        self.original=getattr(server,'GetSystem',None)
        server.GetSystem=lambda mod,name:self.systems.get((mod,name))
        self.items.GetItemHoverName=lambda key,aux:TITLES.get(key,key)

    def tearDown(self):
        server.GetSystem=self.original

    def sample(self, key):
        snapshot=machine_snapshot(key,DIM,POS)
        self.assertIsNotNone(snapshot,key)
        encoded=json.dumps(snapshot,ensure_ascii=True)
        self.assertLess(len(encoded),2400)
        self.lacks(encoded,'extraId','userData','owner','pending','SECRET','Inventory','filter')
        return snapshot

    def card(self,key,ticks=0):
        data={'id':key,'aux':3,'machine':self.sample(key)}
        return self.cards.block(data,None,0,ticks)


@unittest.skipUnless(os.path.isdir(AV),'Avaritia developer source not installed')
class Avaritia(MachineCase):
    def setUp(self):
        MachineCase.setUp(self)
        self.host=Neutrons.__new__(Neutrons)
        self.systems['Avaritia','AvaritiaMachineServerSystem']=self.host
        self.slots={}
        self.state={'slots':self.slots}
        self.host._state={(DIM,POS):self.state}
        self.host.Mirror=lambda *args:None
        self.host.MirrorRead=lambda *args:self.state
        self.host.MirrorStore=lambda *args:True
        self.host.BlockEntityData=lambda *args:None

    def put(self, slot, key, count):
        self.slots[slot]=json.dumps(dict(newItemName=key,count=count,extraId='SECRET'))

    def test_collector_entire_cycle(self):
        self.has(self.card(COLLECTOR).lines,'0.0%','下次产出: 5:56','产物: 中子素尘埃')
        for i in xrange(self.host.NEUTRON_TICKS_PER_ITEM-1):
            self.host.StepCollector(DIM,POS)
        before=copy.deepcopy(self.state)
        self.assertEqual(1,self.sample(COLLECTOR)['remaining'])
        self.has(self.card(COLLECTOR).lines,'99.9%', '下次产出: 0:01')
        self.assertFalse('output' in self.sample(COLLECTOR))
        self.assertEqual(before,self.state)
        self.host.StepCollector(DIM,POS)
        card=self.card(COLLECTOR)
        self.assertEqual(0,card.furnace[1])
        self.has(card.lines,'输出: 中子素尘埃 × 1 / 64','0.0%')

    def test_collector_full_then_resume(self):
        self.state['progress']=500.
        card=self.card(COLLECTOR,20)
        self.has(card.lines,'收集进度: §b50.0%','下次产出: 2:57')
        self.assertEqual(14,card.furnace[1])
        self.put('output',self.host.NEUTRON_PILE_ITEM,64)
        full=self.card(COLLECTOR)
        self.has(full.lines,'输出已满')
        self.lacks(full.lines,'下次产出')
        self.host.StepCollector(DIM,POS)
        self.slots.pop('output')
        self.host.StepCollector(DIM,POS)
        self.assertGreater(self.state['progress'],0)
        self.lacks(self.card(COLLECTOR).lines,'已满')

    def test_real_compressor_eats_one_each_tick_and_waits(self):
        self.put('input',IRON,64)
        for _ in xrange(64):
            self.host.StepCompressor(DIM,POS)
        self.has(self.card(COMPRESSOR).lines,'64 / 400（16%）','等待补料 · 铁块','目标: 奇点-铁')
        for n in (64,64,64,64,64,16):
            self.slots=self.state['slots']
            self.put('input',IRON,n)
            for i in xrange(n):
                self.host.StepCompressor(DIM,POS)
        card=self.card(COMPRESSOR)
        self.has(card.lines,'输出: 奇点-铁 × 1')
        self.lacks(card.lines,'等待补料','400 / 400')
        self.assertEqual(1,card.furnace[0][2]['count'])

    def test_only_job_slot_after_reload_and_no_world_write(self):
        self.host._state.clear()
        self.host.BlockEntityData=lambda d,p:{'_container_':self.state} if (d,p)==(DIM,POS) else None
        self.slots['job']=json.dumps(dict(progress=175,target=400,ingredient=IRON,product=PRODUCT))
        before=copy.deepcopy(self.state)
        self.has(self.card(COMPRESSOR).lines,'175 / 400（43.8%）','等待补料')
        self.assertEqual(before,self.state)
        self.assertFalse(self.host._state)
        self.assertIsNone(machine_snapshot(COMPRESSOR,0,POS))

    def test_invalid_or_blocked_compression(self):
        self.put('input',MC+'apple',1)
        self.has(self.card(COMPRESSOR).lines,'材料不适用')
        self.put('input',IRON,14)
        self.put('output','yzcen:singularity_gold',1)
        self.has(self.card(COMPRESSOR).lines,'请取出原有产物','0 / 400')
        self.put('output',PRODUCT,64)
        self.has(self.card(COMPRESSOR).lines,'输出已满')
        self.slots.pop('input')
        self.has(self.card(COMPRESSOR).lines,'输出已满')
        self.put('input',IRON,14)
        self.state.update(progress=88,target=400,ingredient=IRON,product=PRODUCT)
        self.slots.pop('output')
        self.put('input',MC+'gold_block',1)
        self.has(self.card(COMPRESSOR).lines,'材料与当前任务不符','88 / 400')
        self.state.update(product='yzcen:singularity_copper',ingredient=MC+'copper_block')
        self.put('input',MC+'oxidized_copper',6)
        self.lacks(self.card(COMPRESSOR).lines,'不符')

    def test_all_registered_recipes(self):
        for ingredient,(result,n) in self.host.CompressRecipes().items():
            self.put('input',ingredient,9)
            snap=self.sample(COMPRESSOR)
            self.assertEqual((result,n),(snap['target']['id'],snap['total']))

    def test_instant_table_only_returns_occupied_count_and_result(self):
        t=Table.__new__(Table)
        t._state={(DIM,POS):self.state}
        self.systems['Avaritia','extreme_crafting_tableServerSystem']=t
        self.put('crafting_slot1',MC+'apple',10)
        self.put('crafting_slot81',MC+'gold_ingot',10)
        self.put('output_slot',PRODUCT,1)
        self.put('cursor',MC+'stone',2)
        self.lacks(repr(self.sample(TABLE)),'stone','apple','gold_ingot')
        card=self.card(TABLE)
        self.has(card.lines,'材料格: 2 / 81','可合成: 奇点-铁 × 1')
        self.assertEqual(28,card.furnace[1])
        self.lacks(card.lines,'%')


@unittest.skipUnless(os.path.isdir(PE),'ProjectE developer source not installed')
class ProjectE(MachineCase):
    def setUp(self):
        MachineCase.setUp(self)
        self.reg=stacks.Registry(lambda *args:{'maxStackSize':64})
        self.store=Obj(tiles={},swapping=set())
        self.systems['ProjectE_112','AlchemyServer']=Obj(store=self.store)

    def machine(self,kind):
        tile=Machine(self.reg,kind)
        self.store.tiles[COORD]=tile
        self.key='js:'+kind
        tile.owner='SECRET'
        return tile

    def test_live_registry_and_dimensions(self):
        for kind in PE_MACHINES:
            t=self.machine(kind)
            self.assertIn(self.key,MACHINES)
            if kind=='alchemical_chest':
                t.inv.items[1]=stacks.create('js:repair_talisman')
            t.tick([])
            before=copy.deepcopy(t.save()),t.revision,t.age
            self.card(self.key)
            self.assertEqual(before,(t.save(),t.revision,t.age))
            self.assertIsNone(machine_snapshot(self.key,0,POS))
            self.assertIsNone(machine_snapshot(self.key,DIM,(21,64,-11)))
        self.assertIsNone(machine_snapshot('js:collector_mk1',DIM,POS))
        self.store.swapping.add(COORD)
        self.assertIsNone(machine_snapshot(self.key,DIM,POS))

    def test_both_furnaces_follow_their_actual_gui_clock(self):
        for kind,interval in (('dm_furnace',10),('rm_furnace',3)):
            t=self.machine(kind)
            t.inv.items[3]=stacks.create(MC+'iron_ore',12)
            t.inv.items[t.aux]=stacks.create(MC+'coal',3)
            for step in xrange(1,interval+1):
                t.tick([])
                active=self.key+'_lit'
                card=self.card(active)
                self.assertEqual(self.key,card.icon['id'])
                self.has(card.lines,'输入: 铁矿石','燃料: 煤炭 × 2','烧炼进度','剩余燃烧时间')
                snap=self.sample(active)
                self.assertEqual(interval,snap['total'])
                self.assertEqual(step%interval+int(interval==3),snap['done'])
            self.assertEqual(11,t.inv.items[0]['count'])
            self.has(self.card(self.key).lines,'输出: 铁锭')
            t.inv.items[t.outputs[1]]=stacks.create(MC+'iron_ingot',18)
            self.assertEqual(18+t.inv.items[t.outputs[0]]['count'],self.sample(self.key)['output']['count'])

    def test_furnace_out_of_fuel_emc_and_full_storage(self):
        t=self.machine('rm_furnace')
        t.inv.items[0]=stacks.create(MC+'iron_ore',18)
        t.tick([])
        self.has(self.card(self.key).lines,'等待燃料或 EMC')
        t.emc=2
        t.tick([])
        self.has(self.card(self.key).lines,'供能: EMC')
        for i in t.outputs:
            t.inv.items[i]=stacks.create(MC+'iron_ingot',64)
        self.has(self.card(self.key).lines,'输出已满','铁锭 × 832')
        t.inv.items[t.outputs[-1]]['count']=63
        self.has(self.card(self.key).lines,'输出已满')
        t.inv.items[t.outputs[-1]]['count']=61
        self.lacks(self.card(self.key).lines,'输出已满')
        t.inv.items[t.aux]=stacks.charged(stacks.create('js:klein_star_1'),3002)
        t.tick([])
        self.has(self.card(self.key).lines,'燃料星余量: 3,000 / 50,000 EMC')

    def test_furnace_projections_obey_independent_switches(self):
        t=self.machine('dm_furnace')
        t.inv.items[0]=stacks.create(MC+'iron_ore',2)
        t.inv.items[t.aux]=stacks.create(MC+'coal',3)
        t.tick([])
        for i,option in enumerate(('input','fuel','output')):
            self.p['furnace.'+option]=False
            card=self.card(self.key)
            if card.furnace:
                self.assertIsNone(card.furnace[0][i])
        self.p['furnace.burntime']=False
        self.lacks(self.card(self.key).lines,'铁矿石','煤炭','铁锭','剩余燃烧时间')
        self.p['furnace']=False
        self.assertFalse(self.card(self.key).lines)

    def test_collector_rates_and_charge(self):
        for tier,rate in enumerate((4,12,40),1):
            t=self.machine('collector_mk%d'%tier)
            t.light=15
            for i in range(20):
                t.tick([])
            self.assertEqual(rate,long(self.sample(self.key)['energy']))
            self.has(self.card(self.key).lines,'光照: 15 / 15')
            t.inv.items[0]=stacks.charged(stacks.create('js:klein_star_1'),25000)
            card=self.card(self.key)
            self.has(card.lines,'充能进度: §b50%','25,000 / 50,000 EMC')
            self.assertEqual(500,card.meter)
            t.tick([])
            self.assertGreater(long(self.sample(self.key)['done']),25000)

    def test_collector_uses_world_fuel_order_and_lock(self):
        t=self.machine('collector_mk1')
        t.inv.items[0]=stacks.create(MC+'charcoal',8)
        t.emc=16
        self.has(self.card(self.key).lines,'燃料升级: §b50%','升级所需: 32 EMC','目标: 红石粉')
        t.target=MC+'coal'
        self.assertEqual('96',self.sample(self.key)['total'])
        t.reg.values[t.target]=192
        self.assertEqual('160',self.sample(self.key)['total'])
        t.emc=160
        t.tick([])
        self.has(self.card(self.key).lines,'输出: 煤炭 × 1')
        t.target='js:aeternalis_fuel_block'
        t.inv.items[t.outputs[0]]=None
        self.has(self.card(self.key).lines,'所需能量超过容量')
        t.target='js:dark_matter'
        self.has(self.card(self.key).lines,'请更换目标燃料')

    def test_relay_power_both_directions(self):
        for tier in (1,2,3):
            t=self.machine('relay_mk%d'%tier)
            t.emc=t.capacity//4
            self.assertEqual(250,self.card(self.key).meter)
            t.inv.items[0]=stacks.charged(stacks.create('js:klein_star_1'),48000)
            t.inv.items[t.aux]=stacks.charged(stacks.create('js:klein_star_1'),5000)
            self.has(self.card(self.key).lines,'输入星余量: 48,000','充能进度: §b10%','5,000 / 50,000')
            t.tick([])
            current=self.sample(self.key)
            self.assertGreater(long(current['done']),5000)
            self.assertLess(long(current['drain'][0]),48000)

    def test_condenser_targets_stock_and_repricing(self):
        for tier in (1,2):
            t=self.machine('condenser_mk%d'%tier)
            self.has(self.card(self.key).lines,'尚未设置目标')
            t.target=MC+'diamond'
            t.emc=4096
            t.inv.items[t.outputs[0]]=stacks.create(t.target,9)
            t.inv.items[t.inputs[2]]=stacks.create(MC+'coal',5)
            card=self.card(self.key)
            self.has(card.lines,'凝聚进度: §b50%','4,096 / 8,192 EMC','输入: 煤炭 × 5','输出: 钻石 × 9')
            self.assertEqual(14,card.furnace[1])
            t.reg.values[t.target]=16384
            self.has(self.card(self.key).lines,'凝聚进度: §b25%')
            t.emc=65536
            self.assertEqual(28,self.card(self.key).furnace[1])
            for idx in t.outputs:
                t.inv.items[idx]=stacks.create(t.target,64)
            self.has(self.card(self.key).lines,'输出已满')
            t.reg.values[t.target]=0
            self.has(self.card(self.key).lines,'目标不可转化')
            t.reg.values[t.target]=8192

    def test_long_emc_network_precision(self):
        t=self.machine('condenser_mk1')
        t.target=MC+'diamond'
        t.reg.values[t.target]=9223372036854775807L
        t.emc=4611686018427387904L
        self.assertEqual('4611686018427387904',self.sample(self.key)['done'])
        self.has(self.card(self.key).lines,'4,611,686,018,427,387,904','9,223,372,036,854,775,807','50%')

    def test_pedestal_timing_and_idle(self):
        t=self.machine('dm_pedestal')
        self.has(self.card(self.key).lines,'未放置物品')
        t.inv.items[0]=stacks.create('js:repair_talisman')
        self.has(self.card(self.key).lines,'未激活')
        t.active=True
        t.age=15
        self.has(self.card(self.key).lines,'触发周期: §b75%','运行中')
        t.inv.items[0]=stacks.create('js:time_watch')
        self.assertIsNone(self.card(self.key).meter)
        t=self.machine('interdiction_torch')
        t.age=2
        self.has(self.card(self.key).lines,'驱离周期: §b66.7%')

    def test_chest_only_shows_work(self):
        t=self.machine('alchemical_chest')
        t.inv.items[0]=stacks.create(MC+'diamond',14)
        self.assertIsNone(machine_snapshot(self.key,DIM,POS))
        t.inv.items[1]=stacks.create('js:repair_talisman')
        t.age=10
        self.has(self.card(self.key).lines,'修复周期: §b50%')
        t.inv.items[2]=stacks.tag(stacks.create('js:void_ring'),{'active':True,'emc':128,'filter':['SECRET']})
        card=self.card(self.key)
        self.has(card.lines,'自动吸取已开启','压缩进度: §b50%','修复护符已生效','目标: 铁锭')
        self.lacks(card.lines,'钻石','SECRET')
        self.lacks(repr(self.sample(self.key)),'diamond')


class Integration(MachineCase):
    def setUp(self):
        MachineCase.setUp(self)
        self.sent=[]
        self.host=Obj(NotifyToServer=lambda event,msg:self.sent.append(msg))
        self.session=Session(self.host,self.cards)

    def test_optional_dependencies_and_namespaces(self):
        remote=[]
        server.GetSystem=lambda mod,system:remote.append((mod,system))
        for key in ('minecraft:furnace', 'other:dm_furnace','js:transmutation_table',
                    'other:neutron_collector', 'js:nova_catalyst'):
            self.assertFalse(enabled(key,self.p))
            self.assertIsNone(machine_snapshot(key,DIM,POS))
        self.assertFalse(remote)
        for key in MACHINES:
            self.assertTrue(enabled(key,self.p))
            self.assertIsNone(machine_snapshot(key,DIM,POS))
        self.assertEqual(len(MACHINES),len(remote))
        self.assertEqual(18,len(MACHINES))

    def test_updated_preferences_and_localized_sources(self):
        old=preferences({'showitem':False,'language':0,'furnace.input':False})
        self.assertTrue(old['avaritia'] and old['projecte'] and old['furnacedisplay'])
        self.assertFalse(old['showitem'] or old['furnace.input'])
        self.assertEqual('无尽贪婪',self.rules.owner(TABLE))
        self.assertEqual('等价交换',self.rules.owner('js:rm_furnace_lit'))
        for key in MACHINES:
            self.assertFalse(enabled(key,preferences({'avaritia':False,'projecte':False})))
            self.assertEqual(key not in FURNACES, enabled(key,preferences({'furnace':False})))

    def test_targeted_query_intervals(self):
        for key,period in ((COLLECTOR,8),(COMPRESSOR,4),(TABLE,12),('js:rm_furnace_lit',2),
                           ('js:dm_furnace',2),('js:condenser_mk2',8),('js:alchemical_chest',12)):
            focus=Focus(POS,key)
            session=Session(self.host,self.cards)
            self.sent[:]=[]
            for tick in xrange(0,120,2):
                session.select(focus,tick,False,0)
                session.accept({'seq':session.seq,'target':{'id':key}},tick)
            self.assertEqual(120//period,len(self.sent),key)
            self.assertTrue(all(q['machine']==1 for q in self.sent))
            self.assertTrue(all(q['pos']==POS for q in self.sent))

    def test_disabled_no_query_or_stale_progress(self):
        for key,option in ((COLLECTOR,'avaritia'),('js:collector_mk1','projecte'),
                           ('js:rm_furnace_lit','furnace')):
            self.p.update(preferences())
            s=Session(self.host,self.cards)
            f=Focus(POS,key)
            s.select(f,0,False,10)
            self.assertTrue(self.sent[-1].get('machine'))
            job={'mode':'energy','done':'1','total':'2'}
            self.assertTrue(s.accept({'seq':1,'target':{'id':key,'machine':job}},1))
            self.p[option]=False
            s.select(f,2,False,11)
            self.assertNotIn('machine',self.sent[-1])
            self.assertNotIn('machine',s.data)
            self.assertIsNone(s.card(None, False,0,2,'Shift').meter)
            self.assertFalse(s.accept({'seq':1,'target':{'id':key,'machine':job}},3))
        for name in ('other:neutron_collector','minecraft:furnace'):
            Session(self.host,self.cards).select(Focus(POS,name),0,False,0)
            self.assertNotIn('machine',self.sent[-1])

    def test_identical_adjacent_machines_and_expiration(self):
        s=self.session
        old=Focus(POS,COMPRESSOR)
        other=Focus((POS[0],POS[1],POS[2]+1),COMPRESSOR)
        s.select(old,0,False,0)
        msg={'seq':1,'target':{'id':COMPRESSOR,'machine':{'mode':'compress','done':90,'total':400}}}
        self.assertTrue(s.accept(msg,1))
        s.select(other,2,False,0)
        self.assertFalse(s.accept(msg,3))
        self.assertNotIn('machine',s.data)
        self.assertTrue(s.accept({'seq':2,'target':{'id':COMPRESSOR,'machine':{
            'mode':'compress','done':18,'total':400}}},3))
        self.has(s.card(None,False,0,4,'Shift').lines,'18 / 400')
        s.select(other,52,False,0)
        self.assertNotIn('machine',s.data)

    def test_permission_ray_and_dimension_are_required(self):
        original=getattr(server,'getEntitiesOrBlockFromRay',None)
        permissions={}
        lookups=[]
        target={'name':COMPRESSOR}
        inspector=Inspector.__new__(Inspector)
        inspector.cf=Obj(CreatePlayer=lambda p:Obj(GetPlayerAbilities=lambda:permissions))
        inspector.enums=enums
        inspector.blocks=Obj(info=Obj(GetBlockNew=lambda p,d:target),
                             read=lambda d,p,b,opts:{'id':b['name']})
        server.GetSystem=lambda mod,name:lookups.append((mod,name)) or self.systems.get((mod,name))
        host=Obj(_state={}, BlockEntityData=lambda d,p:None)
        self.systems['Avaritia','AvaritiaMachineServerSystem']=host
        msg={'__id__':'-1','pos':POS,'machine':1}
        eye=(21.5,64.5,-15)
        def read(dim=DIM):
            return inspector.block(msg,dim,eye,Request(msg,False,False))
        try:
            server.getEntitiesOrBlockFromRay=lambda *args:[{'pos':POS}]
            self.assertNotIn('machine',read())
            permissions['opencontainers']=True
            msg.pop('machine')
            self.assertNotIn('machine',read())
            msg['machine']=1
            server.getEntitiesOrBlockFromRay=lambda *args:[{'pos':(21,64,-13),'identifier':'minecraft:stone'}]
            self.assertIsNone(read())
            self.assertFalse(lookups)
            server.getEntitiesOrBlockFromRay=lambda *args:[{'pos':POS}]
            self.assertNotIn('machine',read(0))
            self.assertEqual([('Avaritia','AvaritiaMachineServerSystem')],lookups)
        finally:
            server.getEntitiesOrBlockFromRay=original

    def test_proportions_never_claim_completion_too_early(self):
        high=9223372036854775807L
        for done,total,expected in ((-1,5,0),(1,0,None),(1,-1,None),(5,10,500),(1,3,333),
                                    (high-1,high,999),(high,high,1000),(high+1,high,1000)):
            self.assertEqual(expected,ratio(str(done),str(total)))
        self.assertEqual('50%',percent(500))
        self.assertEqual('50.0%',percent(500,True))
        self.assertEqual('43.8%',percent(ratio(175,400)))

    def test_meter_to_arrow_to_no_target(self):
        hud=Tooltip.__new__(Tooltip)
        hud.panel=Control()
        hud.last=None
        hud.controls={}
        hud.path='/a/wawla_box'
        hud.previous={}
        hud.GetBaseUIControl=lambda p:Control()
        updates=[]
        hud.UpdateScreen=lambda *a:updates.append(1)
        def paint(key,data):
            card=self.cards.block({'id':key,'machine':data},None,0,0)
            hud.show(card,(568,340),False,self.p)
            return card
        energy={'mode':'energy','done':'25000','total':'100000','energy':'25000','capacity':'100000'}
        card=paint('js:relay_mk1',energy)
        paint('js:relay_mk1',energy)
        self.assertEqual(1,len(updates))
        self.assertTrue(hud.controls['meter_fill'].visible)
        w=hud.controls['meter_base'].size[0]
        self.assertEqual(((w-2)//4,3),hud.controls['meter_fill'].size)
        energy['done']='0'
        paint('js:relay_mk1',energy)
        self.assertFalse(hud.controls['meter_fill'].visible)
        job={'mode':'condense','done':'4096','total':'8192','target':{'id':MC+'diamond','count':1}}
        paint('js:condenser_mk2',job)
        self.assertFalse(hud.controls['meter_base'].visible)
        self.assertTrue(hud.controls['in2'].visible)
        self.assertEqual((14,16),hud.controls['arrow_fill'].size)
        self.assertEqual(hud.controls['r0'].pos[0],hud.controls['arrow'].pos[0])
        self.p['furnacedisplay']=False
        self.has(paint('js:condenser_mk2',job).lines,'50%','4,096 / 8,192 EMC')
        self.assertFalse(hud.controls['arrow'].visible or hud.controls['in2'].visible)
        self.assertFalse(hud.controls['arrow_fill'].visible)
        self.p['furnacedisplay']=True
        paint('minecraft:stone',None)
        self.assertFalse(hud.controls['meter_fill'].visible)

    def test_energy_text_with_small_mobile_screen_and_long_prices(self):
        data={'id':'js:relay_mk3','machine':{'mode':'charge','done':'5000','total':'50000',
             'energy':'4611686018427387904','capacity':'9223372036854775807',
             'drain':['48000','50000'],'target':{'id':'js:klein_star_1','count':1}}}
        card=self.cards.block(data,None,0,0)
        for canvas in ((200,130),(256,145),(320,180),(568,340)):
            for mobile in (True,False):
                (x,y),(w,h),left,track,rows=bounds(card,canvas,mobile,self.p)
                self.assertTrue(x>=0 and y>=0 and x+w<=canvas[0] and y+h<=canvas[1])
                self.assertTrue(all(top+11<=h for _,top in rows))
                self.assertGreaterEqual(rows[1][1]-track,8)
                self.has([t for t,top in rows],'充能进度')
                self.assertEqual(card.source,rows[-1][0])

    def test_meter_assets_and_versions(self):
        panel=read_json(RP,'ui','wawla.json')['content']['controls'][0]['wawla_box']
        controls=dict(pair.items()[0] for pair in panel['controls'])
        for key,height in (('meter_base',5),('meter_fill',3)):
            v=controls[key]
            self.assertEqual(height,v['size'][1])
            self.assertFalse(v['visible'])
            self.assertIn('textures/wawla/'+key,v['texture'])
            self.assertTrue(read(RP,v['texture']+'.png').startswith('\x89PNG'))
        version=map(int,VERSION.split('.'))
        for root in (BP,RP):
            pack=read_json(root,'manifest.json')
            self.assertEqual(version,pack['header']['version'])
            self.assertTrue(all(m['version']==version for m in pack['modules']))
        for folder,_,files in os.walk(SRC):
            for name in files:
                if name.endswith('.py'):
                    self.lacks(read(folder,name),'[MWQA]','WawlaMachineQA','.store.tile(','.SlotWrite(',
                               '.WriteJob(','.MirrorRead(','.ValueWrite(')


    def test_all_machine_scenes_have_live_control_evidence(self):
        if not os.path.isfile(os.path.join(ROOT,'.tools','verify_machine_log.py')):
            self.skipTest('Local ModPC capture checks are outside the source distribution')
        from verify_machine_log import RULES, SCENES
        import glob
        files=glob.glob(os.path.join(ROOT,'.references','qa-machines-*.json'))
        self.assertTrue(files)
        seen=set()
        for path in files:
            capture=read_json(path)
            self.assertEqual(2*len(SCENES),capture['control_samples'])
            self.assertEqual(set(RULES),set(scene['scene'] for scene in capture['scenes']))
            self.assertEqual('1.0.159',capture['packs']['Avaritia'])
            self.assertEqual('1.0.11',capture['packs']['ProjectE'])
            self.assertEqual(VERSION,capture['packs']['Wawla'])
            for scene in capture['scenes']:
                name=scene['scene']
                if scene['key'] in MACHINES and scene['mode']:
                    seen.add(scene['key'])
                lines='\n'.join(scene['rows']).encode('utf8')
                self.has(lines,*RULES[name][2:])
                if name in ('disabled_av','disabled_pe','disabled_oven','plain','chest_empty'):
                    self.assertEqual(2,len(scene['rows']))
                    self.assertFalse(scene['shapes'])
                if name in ('condense1','condense2','final','density'):
                    self.assertEqual(14,scene['shapes']['arrow_fill'])
            self.lacks(read(path),'__id__','extraId','userData','playerId','filter','account')
        self.assertEqual(MACHINES,seen)

    def test_machine_probe_is_not_a_dependency(self):
        qa=os.path.join(ROOT,'.tools','machine_qa')
        if not os.path.isdir(qa):
            self.skipTest('Local machine test world is outside the source distribution')
        probe=read_json(qa,'machine.mcdev.example.json')
        self.assertEqual(728493,probe['world_seed'])
        self.assertNotEqual(read_json(ROOT,'.mcdev.json')['world_folder_name'],probe['world_folder_name'])
        self.assertFalse(probe['reset_world'])
        self.assertEqual(['./src'],read_json(ROOT,'.mcdev.json')['included_mod_dirs'])
        self.assertNotIn('dependencies',read_json(BP,'manifest.json'))
        self.assertNotIn('dependencies',read_json(RP,'manifest.json'))
        self.assertEqual(1,len(read_json(SRC,'world_behavior_packs.json')))
        self.assertEqual(1,len(read_json(SRC,'world_resource_packs.json')))
        for folder,_,files in os.walk(os.path.join(qa,'check')):
            for filename in files:
                if filename.endswith('.py'):
                    compile(read(folder,filename),filename,'exec')
