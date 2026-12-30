# -*- coding: utf-8 -*-
from test_support import Case, read_json, nbt, brief, item, MC, ROOT, read
from WawlaScripts import config
from WawlaScripts.common.java_blocks import JAVA
from WawlaScripts.common.bedrock_animals import FOOD, PROFESSIONS
from WawlaScripts.common.blocks import block_stats, tool_id, harvest, java_key
from WawlaScripts.common.rules import Rules
from WawlaScripts.common.values import (utf8, clean, plain, item_id, field, compact, number, decimal,
                                       ticks_text, enchanted, sequence)
from WawlaScripts.client.cards import horse_stat, signal, growth
from WawlaScripts.client.chinese import state_line
from WawlaScripts.client.items import MARK, ENCHANTS, CN, token, enchantments, original, wrap
from WawlaScripts.client.names import TABLES
from WawlaScripts.server.blocks import profile_name, public_states, furnace
from WawlaScripts.server.entities import animal_age, profession, food_list, public_debug


class Upstream(Case):
    def test_original_default_config(self):
        sampled = read_json(ROOT, '.references','wawla-defaults.json')
        options = dict((k,self.p[k]) for group, rows in config.GROUPS for k, _ in rows)
        actual = {k:options[k] for k in sampled}
        self.assertTrue({'storage','note','toolicons','breakprogress.percent','drops'} <= set(options)-set(sampled))
        self.assertEqual(len(config.SWITCHES), len(dict(config.SWITCHES)))
        self.assertEqual(40,len(actual))
        self.assertEqual(actual,sampled)
        self.assertEqual(20,len([k for k in sampled if '.' not in k]))
        self.assertEqual(20,len([k for k in sampled if '.' in k]))
        self.assertEqual(['blastres','hardness'],sorted(k for k in sampled if not actual[k]))

    def test_hwyla_defaults(self):
        self.assertEqual([50,1,80], [self.p[k] for k in ('x','y','alpha')])
        self.assertTrue(all(self.p[k] for k in ('show','showitem','showents','showhp','modname','silverfish')))
        self.assertFalse(any(self.p[k] for k in ('showstates','liquid','advanced','metadata','booksAlways')))
        self.assertTrue(config.preferences(None,True)['booksAlways'])

    def test_invalid_stored_settings(self):
        self.assertEqual(self.p,config.preferences(['old']))
        current = config.preferences({'alpha':100000,'x':-10,'y':float('nan'),'language':999,'hardness':'yes',
                                      'metadata':1, 'creeper':'oops'})
        self.assertEqual((100,0,1,0,False,True),tuple(current[k] for k in (
                         'alpha','x','y','language','hardness','metadata')))
        self.assertNotIn('creeper',current)
        self.assertEqual(33, config.preferences({'x':33.0})['x'])

    def test_block_facts_source(self):
        rows = read(ROOT,'.references','block-facts.tsv').splitlines()[1:]
        self.assertEqual(254,len(JAVA))
        for row in rows:
            key, h, resistance, tool, tier = row.split('\t')
            self.assertEqual([float(h),float(resistance),'' if tool == '-' else tool,int(tier)], JAVA[key])
        self.assertEqual([1.5,30.,'pickaxe',0],JAVA['stone'])
        self.assertEqual([50.,6000.,'pickaxe',3],JAVA['obsidian'])
        self.assertEqual(2,JAVA['diamond_ore'][3])
        self.assertEqual(1,JAVA['iron_ore'][3])

    def test_english_has_chinese(self):
        self.assertEqual(8,len(TABLES))
        self.assertFalse(set(TABLES[1])-set(TABLES[0]))
        self.assertTrue(all(k.decode('utf8') for k in TABLES[0].values()))
        self.assertEqual(0,self.p['language'])
        self.assertIn('简体中文',config.LANGUAGES)
        for group,rows in config.GROUPS:
            for _, caption in rows:
                self.assertTrue(any(u'一' <= c <= u'龥' for c in caption.decode('utf8')))

    def test_languages_safe_formatting(self):
        for i, table in enumerate(TABLES):
            self.p['language'] = i
            self.assertTrue(self.tips.lines(item('enchanted_book'),'',False,'Shift'))
            self.assertTrue(self.tips.lines(item('lava_bucket'),'',False,'Shift'))
            self.assertTrue(self.tips.description('abc:missing'))
            for key in ENCHANTS:
                self.assertTrue(self.tips.description(key))
            self.assertTrue(horse_stat(self.names.tr('vanilla.speed'),.289,.1))


class Values(Case):
    def test_bounded_public_text(self):
        self.assertEqual('姓名',utf8(u'姓名'))
        self.assertEqual('名字',plain('§r§a名§c字'))
        self.assertEqual('标记 A',clean(u'\x00标记\nA '))
        self.assertEqual('中'*12,clean('中'*72,12))
        self.assertEqual('',clean(23))
        self.assertEqual(0,number(float('nan')))
        self.assertEqual(-17,number(nbt('-17')))
        self.assertEqual([],sequence(nbt([])))

    def test_tick_and_decimal(self):
        for ticks, expected in ((-2,'0:00'),(0,'0:00'),(19,'0:00'),(20,'0:01'),(23984,'19:59'),(6000,'5:00')):
            self.assertEqual(expected,ticks_text(ticks))
        self.assertEqual(['30.0','-1.0','1.8E7','0.625'],
                         map(decimal,[30.,-1.,18000000.,.625]))

    def test_raw_nbt_slot_and_hidden_fields(self):
        stack = nbt({'Slot':nbt(1),'Count':nbt(2),'Damage':nbt(3),'Name':nbt('stone'),
                     'tag':nbt({'ench':nbt([{'id':nbt(4)}]),'display':nbt({'Name':nbt(u'测试用石头')}),
                                'BookContent':nbt('PRIVATE')})})
        self.assertEqual({'id':'minecraft:stone','count':2,'aux':3,'star':True,'name':'测试用石头'},compact(stack))
        self.assertTrue(enchanted(stack))
        self.assertEqual(1,field(stack,'Slot'))
        self.assertEqual('minecraft:stone',item_id({'itemName':'stone'}))
        self.assertFalse(compact({'itemName':'minecraft:air','count':5}))
        self.assertFalse(compact(item('stone',0)))
        self.assertFalse(compact(None))

    def test_mod_data_never_exposed(self):
        entry = compact(item('diamond_sword',customName='神剑',modEnchantData=[('t:any',1)],
                             extraId='SECRET',extraData='SECRET',userData={'lore':'SECRET'}))
        self.assertEqual('神剑',entry['name'])
        self.assertTrue(entry['star'])
        self.assertNotIn('SECRET',repr(entry))


class Blocks(Case):
    def stats(self,name,info=None):
        return block_stats(MC+name,info or {},(),self.rules)

    def test_java_priority_and_disabled(self):
        values = self.stats('obsidian',{'destroyTime':999,'explosionResistance':0})
        self.assertFalse(self.block('obsidian',{'stats':values}).lines)
        self.p.update(hardness=True,blastres=True,metadata=True)
        self.has(self.block('obsidian',{'stats':values}).lines,'硬度: 50.0','抗爆能力: 6000.0','minecraft:obsidian@0')

    def test_aliases(self):
        self.assertEqual('log',java_key('spruce_log'))
        self.assertEqual('wool',java_key('lime_wool'))
        self.assertEqual('stonebrick',java_key('chiseled_stone_bricks'))
        self.assertEqual('quartz_ore',java_key('nether_quartz_ore'))
        self.assertEqual('pickaxe',self.stats('cobblestone')['tool'])

    def test_new_ores(self):
        for name,level in (('deepslate_diamond_ore',2),('copper_ore',1),('ancient_debris',3),('nether_gold_ore',0)):
            stats = self.stats(name,{'destroyTime':3,'explosionResistance':2})
            self.assertTrue(stats['ore'])
            self.assertEqual(('pickaxe',level,10.0),(stats['tool'],stats['tier'],stats['blast']))

    def test_custom_tools_and_ores(self):
        rules = Rules({'tools':{'abc:drill':{'tool':'pickaxe','tier':5}},'blocks':{
                     'abc:ruby':{'hardness':2.25,'tool':'pickaxe','ore':True,'tier':4,'ignored':'secret'}}})
        stat = block_stats('abc:ruby',{},(),rules)
        self.assertNotIn('ignored',stat)
        self.assertEqual(2.25,stat['hardness'])
        self.assertEqual(('pickaxe',5),tool_id('abc:drill',{},rules))
        self.assertEqual(('axe',1),tool_id('abc:hatchet',{'customItemType':'axe','itemTierLevel':1},rules))
        custom = block_stats('abc:stone',{'tier':{'digger':1,'level':3},'destroyTime':8},['c:ores'],rules)
        self.assertEqual(('pickaxe',3,8,True),tuple(custom[k] for k in ('tool','tier','hardness','ore')))

    def test_tool_and_level_controls(self):
        s = self.stats('diamond_ore')
        def check(tool):
            return harvest(s,tool_id(MC+tool,{},self.rules),self.p,self.names.tr)
        self.has(check('wooden_shovel'),'采集工具: 镐')
        self.has(check('wooden_pickaxe'),'§4×','所需等级: 2')
        self.has(check('golden_pickaxe'),'§4×')
        self.has(check('diamond_pickaxe'),'§a√')
        self.assertEqual(['可采集: §a√'],check('iron_pickaxe'))
        self.p['harvestable.showCorrectTool'] = False
        self.assertFalse(check('wooden_axe'))
        self.p['harvestable.showHarvestable'] = False
        self.assertEqual(['所需等级: 2'],check('wooden_pickaxe'))
        self.assertEqual(['所需等级: 2'],check('diamond_pickaxe'))
        self.p['harvestable.showCorrectTier'] = False
        self.assertFalse(check('wooden_pickaxe'))
        self.p['harvestable'] = False
        self.assertFalse(check('diamond_pickaxe'))

    def test_ores_only_and_digging(self):
        data = {'stats':self.stats('stone')}
        self.assertFalse(self.block('stone',data).lines)
        self.p['harvestable.oresOnly'] = False
        self.p['verbose'] = True
        self.has(self.block('stone',data,None,46).lines,'采集工具: 镐','挖掘进度: 46%')
        self.p['breakprogress'] = False
        self.lacks(self.block('stone',data,None,46).lines,'挖掘进度')

    def test_bookshelf_both_locations(self):
        self.has(self.block('bookshelf').lines,'附魔点数: 1.0')
        self.has(self.tips.lines(item('bookshelf'),'',False,'Ctrl'),'附魔点数: 1.0')
        self.p['enchpower'] = False
        self.assertFalse(self.block('bookshelf').lines)
        self.assertFalse(self.tips.lines(item('bookshelf'),'',False,'Ctrl'))

    def test_furnace_wrappers_timer_and_switches(self):
        def raw(slot,key,count):
            return nbt({'Slot':nbt(slot),'Name':nbt(key),'Count':nbt(count),'Damage':nbt(0)})
        tag = {'Items':nbt([raw(2,'iron_ingot',2),raw(0,'iron_ore',5),raw(1,'coal',3),raw(4,'secret',2)]),
               'BurnDuration':nbt(1600),'BurnTime':nbt(1310),'CookTime':nbt(100)}
        data = furnace(tag)
        card = self.block('lit_furnace',data,ticks=20)
        self.assertFalse(card.lines)
        self.assertEqual(14,card.furnace[1])
        self.p['verbose']=True
        card = self.block('lit_furnace',data,ticks=20)
        self.assertEqual(3,len(data['slots']))
        self.assertEqual(14,card.furnace[1])
        self.has(card.lines,'输入: 铁矿石 * 5','燃料: 煤炭 * 3','输出: 铁锭 * 2','剩余燃烧时间: 1:04')
        for i, name in enumerate(('input','fuel','output')):
            self.p['furnace.'+name]=False
            card = self.block('lit_furnace',data)
            if i < 2:
                self.assertIsNone(card.furnace[0][i])
        self.assertIsNone(card.furnace)
        self.p['furnace.burntime']=False
        self.assertFalse(self.block('lit_furnace',data).lines)
        self.p['furnace.input']=True
        self.p['furnace']=False
        self.assertIsNone(self.block('lit_furnace',data).furnace)
        self.assertFalse(self.block('lit_furnace',data).lines)

    def test_skull_and_frame(self):
        for tag in ({'SkullOwner':nbt({'Name':nbt('Alex')})},{'Profile':{'name':'Alex'}},
                    {'Owner':'Alex'},{'PlayerName':'Alex'}):
            self.assertEqual('Alex',profile_name(tag))
        self.assertFalse(profile_name({'SkullType':nbt(255),'id':nbt('Skull')}))
        self.has(self.block('player_head',{'owner':'Alex'}).lines,'名字: Alex')
        self.assertFalse(self.block('player_head',{'owner':''}).lines)
        self.has(self.block('frame',{'frame':brief('diamond_sword')}).lines,'物品: 钻石剑')
        self.p.update(skulls=False,itemframes=False)
        self.assertFalse(self.block('player_head',{'owner':'Alex'}).lines)
        self.assertFalse(self.block('glow_frame',{'frame':brief('apple')}).lines)

    def test_states_growth_redstone(self):
        self.assertEqual(32,len(public_states(dict(('k%d'%i,i) for i in xrange(100)))))
        self.assertFalse(public_states({'private':nbt({'Password':'x'})}))
        self.assertEqual('朝向: 南',state_line('minecraft:cardinal_direction','south',True))
        self.assertEqual('已开启: §a是',state_line('open_bit',True,True))
        self.assertIn('71%',growth('wheat',{'growth':5},5))
        self.assertIn('已成熟',growth('nether_wart',{'age':3},3))
        self.assertIn('开',signal('lever',{},8))
        self.assertIn('3 红石刻',signal('powered_repeater',{'repeater_delay':2},0))
        self.assertIn('减法',signal('powered_comparator',{'output_subtract_bit':True},0))
        self.assertIn('15',signal('redstone_wire',{},15))

    def test_debug_and_cosmetic_switches(self):
        self.p.update(advanced=True,showstates=True)
        d = {'tile':'Furnace','debug':True,'states':{'custom_appearance':False}}
        b = self.block('lit_furnace',d)
        self.has(b.lines,'方块实体 ID: 熔炉 (Furnace)','自定义外观: §c否')
        self.lacks(b.lines,'Class:','Tile ID:')
        self.assertEqual(MC+'furnace',b.icon['id'])
        self.p.update(showitem=False,modname=False,debugTiles=False,showstates=False)
        b = self.block('furnace',d)
        self.assertFalse(b.icon or b.source or b.lines)
        self.assertIn('石头',self.block('infested_stone').title)
        self.assertIn('石头',self.block('monster_egg',{'aux':0}).title)


class Entities(Case):
    def test_age_two_directions_as_jar(self):
        self.assertEqual(-100,animal_age({'Age':nbt(-100),'BreedCooldown':nbt(400)}))
        self.assertEqual(400,animal_age({'Age':nbt(0),'BreedCooldown':nbt(400)}))
        self.has(self.entity('cow',{'age':-23984},item('wheat'),ticks=24).lines,'成长时间: 19:58','§e可繁殖')
        self.has(self.entity('cow',{'age':6000}).lines,'繁殖冷却时间: 5:00')
        self.p['animals.showBreedingCooldown']=False
        self.assertFalse(self.entity('cow',{'age':-100}).lines)
        self.has(self.entity('cow',{'age':100}).lines,'0:05')
        self.p['animals.showGrowingCooldown']=False
        self.assertFalse(self.entity('cow',{'age':100}).lines)
        self.p['animals.showBreedingItem']=False
        self.assertFalse(self.entity('cow',{},item('wheat')).lines)
        self.p.update(animals=False)
        self.assertFalse(self.entity('cow',{'age':100},item('wheat')).lines)

    def test_food_tables_and_extensions(self):
        self.assertGreaterEqual(len(FOOD),26)
        for animal,foods in FOOD.items():
            self.assertTrue(self.rules.can_breed(MC+animal,MC+foods[0]))
            self.assertFalse(self.rules.can_breed(MC+animal,'x:'+foods[0]))
        self.assertTrue(self.rules.can_breed(MC+'wolf',MC+'mutton'))
        self.assertTrue(self.rules.can_breed(MC+'cat',MC+'cod'))
        self.assertFalse(self.rules.can_breed('addon:cow',MC+'wheat'))
        extra = food_list({'minecraft:breedable':{'breed_items':['apple',{'item':'mod:leaf'}]}})
        self.assertEqual(['minecraft:apple','mod:leaf'],extra)
        self.assertTrue(self.rules.can_breed('mod:bird','mod:leaf',extra))

    def test_horse_rounding_and_flags(self):
        data = {'jump':.572150588,'speed':.1339687258}
        self.has(self.entity('horse',data).lines,'2.05 格','5.65 格/秒')
        self.p['verbose']=True
        self.has(self.entity('horse',data).lines,'0.5722','0.134','玩家的 1.3 倍')
        self.p['verbose']=False
        self.p['horses.jump']=False
        self.assertEqual(1,len(self.entity('horse',data).lines))
        self.p['horses.speed']=False
        self.assertFalse(self.entity('horse',data).lines)

    def test_tamed_sitting_and_switches(self):
        data={'tamed':True,'sitting':True}
        self.has(self.entity('wolf',data).lines,'§e已驯服','已坐下')
        self.p['tameable.showSitting']=False
        self.assertEqual(['§e已驯服'],self.entity('wolf',data).lines)
        self.p['tameable.showTamed']=False
        self.assertFalse(self.entity('wolf',data).lines)

    def test_professions(self):
        self.assertEqual(15,len(PROFESSIONS))
        for variant, job in PROFESSIONS.items():
            self.assertEqual(job,profession('villager_v2',int(variant)))
            self.assertFalse(self.names.job(job).isalpha())
        self.assertEqual('zombie',profession('zombie_villager_v2',0))
        self.assertEqual('witch',profession('witch',0))
        self.has(self.entity('villager_v2',{'job':'librarian'}).lines,'职业: 图书管理员')
        self.has(self.entity('witch',{'job':'witch'}).lines,'职业: 女巫')

    def test_tnt_orb_and_item_frame(self):
        self.has(self.entity('tnt',{'fuse':64},ticks=6).lines,'爆炸倒计时: 0:02')
        self.has(self.entity('xp_orb',{'xp':17}).lines,'经验: 17')
        self.has(self.entity('item_frame',{'frame':brief('apple')}).lines,'物品: 苹果')
        self.p.update(tnt=False,exp=False)
        self.assertFalse(self.entity('tnt',{'fuse':64}).lines)
        self.assertFalse(self.entity('xp_orb',{'xp':17}).lines)

    def test_gear_armor_hp_and_stars(self):
        gear=dict((k,brief('diamond_sword',star=i%2==0)) for i,k in
                  enumerate(('mainhand','offhand','feet','legs','chest','head')))
        data={'armor':9,'hp':[3,6],'gear':gear}
        c = self.entity('armor_stand',data)
        self.assertFalse(c.hearts or c.lines)
        self.assertEqual((2,2,2,2,1),c.armor)
        self.assertEqual(6,len(c.named))
        self.assertEqual(3,''.join(t for _,t in c.named).count('§d★'))
        self.p['statusicons']=False
        c = self.entity('player',data)
        self.assertEqual((2,1,0),c.hearts)
        self.assertEqual(['护甲: 9'],c.lines)
        c = self.entity('player',data,sneak=True)
        self.assertEqual(7,len(c.lines))
        self.assertEqual(3,''.join(c.lines).count('§d★'))
        self.p['equipment.requireSneak']=False
        self.p['equipment.enchantmentStar']=False
        c = self.entity('player',data)
        self.assertEqual(7,len(c.lines))
        self.lacks(c.lines,'★')
        self.p.update(armor=False, equipment=False, showhp=False)
        c = self.entity('armor_stand',data,sneak=True)
        self.assertFalse(c.hearts or c.lines)

    def test_hearts_and_large_hp(self):
        self.assertEqual(20,len(self.entity('cow',{'hp':[40,40]}).hearts))
        self.has(self.entity('wither',{'hp':[100,300]}).lines,'生命值: 100 / 300')
        self.assertEqual('§f小白',self.entity('wolf',{'title':'小白'}).title)

    def test_safe_debug(self):
        nbt_data = {'Age':nbt(-50),'Health':nbt(5),'Inventory':nbt(['PRIVATE']),
                    'OwnerID':nbt(48),'Command':nbt('PRIVATE')}
        data={'id':MC+'cow','typeCode':4875,'debug':True,'age':-50}
        data['nbt']=public_debug(nbt_data,data)
        self.assertEqual(set(('Age','Health','AnimalGrowingAge')),set(data['nbt']))
        self.lacks(self.entity('cow',data,sneak=True).lines,'NBT','类型')
        self.p.update(advanced=True)
        self.has(self.entity('cow',data).lines,'按住 §dShift§7 查看 NBT','类型: 实体')
        self.has(self.entity('cow',data,sneak=True).lines,'AnimalGrowingAge:-50')
        self.lacks(self.entity('cow',data,sneak=True).lines,'PRIVATE','Command','OwnerID')
        self.p.update(debugEntities=False)
        self.lacks(self.entity('cow',data,sneak=True).lines,'NBT','类型')


class ItemTooltips(Case):
    def test_enchant_ids_and_wrapped_data(self):
        self.assertEqual(42,len(ENCHANTS))
        self.assertEqual('lunge',token((41,1)))
        self.assertEqual(len(CN),len(ENCHANTS))
        self.assertEqual('protection',token({'id':nbt(0)}))
        self.assertEqual('sharpness',token((9,4)))
        self.assertEqual('binding_curse',token('minecraft:binding'))
        self.assertEqual('example:bless',token({'modEnchant':'example:bless','id':255}))
        self.assertFalse(token((255,1)))
        book = item('enchanted_book',enchantData=[(9,3)],modEnchantData=[('custom:test',2)],
                    userData={'ench':nbt([nbt({'id':nbt(9)}),nbt({'id':nbt(17)})])})
        self.assertEqual(['sharpness','custom:test','unbreaking'],enchantments(book))

    def test_chinese_descriptions_for_every_id(self):
        for key, label in zip(ENCHANTS+['sweeping'],CN+['横扫之刃']):
            rows = self.tips.description(key)
            self.has(rows,label,'由该模组添加')
            self.lacks(rows,'未提供','.desc','No description')
            self.assertTrue(any(u'一'<= ch <=u'龥' for ch in rows[1].decode('utf-8')))

    def test_expansion_restore_and_foreign_lines(self):
        book = item('enchanted_book',enchantData=[(9,3),(17,2)])
        base = '§f附魔书\n锋利 III\n耐久 II\n§eEMC: 65'
        collapsed = self.tips.append(base,book,False,'Ctrl')
        self.has(collapsed,'按住','Ctrl','查看附魔说明')
        expanded = self.tips.append(collapsed,book,True,'Ctrl')
        self.has(expanded,'附魔: 锋利','附魔: 耐久','§eEMC: 65')
        self.assertEqual(1,expanded.count(MARK))
        self.assertEqual(expanded,self.tips.append(expanded,book,True,'Ctrl'))
        self.assertEqual(base+'\nJEI',original(expanded+'\nJEI'))
        self.has(self.tips.append('苹果',item('apple'),True,'Ctrl'),'§9§oMinecraft')
        self.p['itemmodname']=False
        self.assertEqual(base,self.tips.append(expanded,item('apple'),True,'Ctrl'))
        self.assertEqual(base,original(collapsed))
        self.p['enchdesc.showOwner']=False
        self.p['booksAlways']=True
        self.lacks(self.tips.append(base,book,False,'Ctrl'),'由该模组添加','按住')
        self.p.update(enchdesc=False)
        self.assertEqual(base,self.tips.append(expanded,book,True,'Ctrl'))

    def test_unnumbered_slots_and_unknown_mod(self):
        caption = '§e附魔书\n§7锋利 III\n§7耐久 II'
        text = self.tips.append(caption,item('enchanted_book'),True,'Shift')
        self.has(text,'附魔: 锋利','附魔: 耐久')
        self.has(self.tips.description('zzz:unknown'),'zzz 未提供','enchantment.zzz.unknown.desc')
        self.assertTrue(all(len(v.decode('utf-8'))<=28 for v in wrap('中'*84)))

    def test_fluid_and_owner(self):
        for name,temp in (('lava_bucket',1300),('water_bucket',300)):
            self.has(self.tips.lines(item(name),'',False,'Shift'),str(temp)+'K','Minecraft')
        self.assertFalse(self.tips.lines(item('bucket'),'',False,'Shift'))
        self.assertFalse(self.tips.lines(item('milk_bucket'),'',False,'Shift'))
        self.assertEqual((1300,'Minecraft'),self.rules.fluid(MC+'bucket',10))
        self.p['fluidcontainer.showTemp']=False
        self.assertEqual(['由该模组添加: §9Minecraft'],self.tips.lines(item('water_bucket'),'',False,'Shift'))
        self.p['fluidcontainer.showOwner']=False
        self.assertFalse(self.tips.lines(item('water_bucket'),'',False,'Shift'))
        self.p.update(fluidcontainer=False)
        self.assertTrue(self.tips.interested(MC+'lava_bucket'))
        self.p['itemmodname']=False
        self.assertFalse(self.tips.interested(MC+'lava_bucket'))
