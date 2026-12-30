# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
import mod.client.extraClientApi as api

from WawlaScripts.config import (MOD, STORE, GROUPS, OVERLAY, SLIDERS, NUMBERS, LANGUAGES,
                                 preferences)
from WawlaScripts.common.values import utf8


def ui_id(key):
    return 'wa_' + key.replace('.', '_')


SCROLL = '/image/container/mod_content_bg/mod_content/mod_body/scroll_view'
# One-based row numbers, immediately below the section header.
SLIDER_INFO = {key: (title, minimum, maximum, row)
               for row, (key, title, _, minimum, maximum) in enumerate(SLIDERS, 2)}
EDITOR = 'wawla_percent'
NUMERIC = frozenset(row[0] for row in NUMBERS)
PAGES = dict(('wa_page_%d' % i, i) for i in xrange(len(GROUPS)+1))


def slider_caption(key, value):
    # The localized native label consumes a second percent escape.
    return '%s  §b%d%%%%§r' % (SLIDER_INFO[key][0], value)


def current_page():
    if api.GetTopUI() != 'setting_screen':
        return None, None
    node = api.GetTopUINode()
    control = node and node.GetBaseUIControl(SCROLL)
    view = control and control.asScrollView()
    return node, view and view.GetScrollViewContentPath()


def slider_row(node, root, name):
    title, _, _, index = SLIDER_INFO[name]
    row = root.rstrip('/') + '/config_item%d' % index
    control = node.GetBaseUIControl(row + '/title_panel/label')
    label = control and control.asLabel()
    text = utf8(label.GetText()) if label else ''
    if text != title and not text.startswith(title + '  §b'):
        return row, None
    return row, label


def set_thumb(node, row, position):
    control = node.GetBaseUIControl(row + '/value_panel/slider_panel/slider')
    slider = control and control.asSlider()
    if slider:
        slider.SetSliderValue(position)


class Settings(object):
    def __init__(self, factory, level, touch):
        self.local = factory.CreateConfigClient(level)
        self.window = factory.CreateNeteaseWindow(level)
        self.touch = touch
        self.prefs = preferences(self.local.GetConfigData(STORE, True), touch)
        self.inst = None
        self.revision = 0
        self.ids = dict((ui_id(k), k) for k in self.prefs)
        self.inputs = {}
        self.page = 0
        self.pending_page = None
        self.changing = 0
        self.viewed = False

    def toggles(self, toggles):
        for key, label in toggles:
            prefix = '    ' if '.' in key else ''
            entry = ui_id(key)
            self.inst.AddToggle(entry, prefix + label, self.changed, None, self.prefs[key])
            # Native settings also cache values. The mod preferences are authoritative,
            # including when the player resets a group that is not currently mounted.
            if self.inst.GetToggleValue(entry) != self.prefs[key]:
                self.inst.SetToggleValue(entry, self.prefs[key])

    def register(self):
        if self.inst:
            return True
        self.inst = self.window.RegisterSettingInst(MOD, 'Wawla 高亮显示', 'textures/wawla/badge')
        if not self.inst:
            return False
        self.build_page(0)
        return True

    def build_page(self, page):
        # A single flat page can exceed Bedrock's 250-entry UI traversal stack.
        # Rebuild only this mod's instance while the settings screen is closed.
        self.inputs.clear()
        self.page = page
        self.viewed = False
        self.inst.Clear()
        if page:
            title, toggles = GROUPS[page-1]
            self.inst.AddButton('wa_page_0', '§e' + title, '返回首页', self.navigate)
            self.toggles(toggles)
            return
        self.inst.AddText('wa_section_0', '§e准星提示框')
        for key, _, _, minimum, maximum in SLIDERS:
            name, value = ui_id(key), self.prefs[key]
            position = value - minimum
            # The on-screen fixed-step slider counts both endpoints.
            self.inst.AddSlider(name, slider_caption(key, value), maximum - minimum + 1,
                                self.changed, None, position)
            if self.inst.GetSliderValue(name) != position:
                self.inst.SetSliderValue(name, position)
        self.toggles(OVERLAY[:1])
        for i, (title, _) in enumerate(GROUPS, 1):
            self.inst.AddButton('wa_page_%d' % i, title, '设置', self.navigate)
        self.inst.AddText('wa_appearance', '§e显示方式与内容')
        self.toggles(OVERLAY[1:])
        self.inst.AddDropDown(ui_id('language'), 'Wawla 提示语言', list(LANGUAGES), self.changed,
                              None, LANGUAGES[self.prefs['language']])
        self.inst.AddText('wa_numbers', '§e容器和生物图标')
        for key, title, _, _, _ in NUMBERS:
            entry, text = ui_id(key), str(self.prefs[key])
            self.inst.AddInput(entry, title, self.changed, None, text)
            if self.inst.GetInputValue(entry) != text:
                self.inst.SetInputValue(entry, text)
        self.inst.AddButton('wa_reset', '恢复 Wawla 默认配置', '恢复默认', self.reset)
        self.inst.AddText('wa_license', '§7Wawla · LGPL-2.1-only · 无担保')
        self.inst.AddText('wa_source', '§7github.com/JJSS178/Wawla-NetEase')

    def navigate(self, key, _value=None):
        page = PAGES.get(utf8(key))
        if page is None or page == self.page or self.pending_page is not None:
            return
        # Finish native input dispatch before closing its owning screen.
        self.pending_page = page
        self.changing = 0

    def change_page(self, top):
        if top == 'setting_screen':
            if self.changing == 0:
                self.window.CloseSettingUI()
            self.changing += 1
            if self.changing > 30:
                self.pending_page = None
            return
        if top not in ('hud_screen','hud','hud.hud_screen','pause_screen','',None):
            # Avoid reopening settings on top of an unrelated screen.
            self.pending_page = None
            self.build_page(0)
            return
        page = self.pending_page
        self.pending_page = None
        self.build_page(page)
        if not self.window.OpenSettingUI():
            self.build_page(0)

    def open(self):
        return self.register() and self.window.OpenSettingUI()

    def save(self):
        self.revision += 1
        self.local.SetConfigData(STORE, self.prefs, True)

    def changed(self, key, value):
        name = self.ids.get(utf8(key))
        if name is None:
            return
        if name in SLIDER_INFO:
            if type(value) not in (int, long, float) or not -1.e20 < value < 1.e20:
                return
            value += SLIDER_INFO[name][1]
        if name in NUMERIC:
            typed = utf8(value).strip()
            value = int(typed) if typed.isdigit() and len(typed) <= 3 else self.prefs[name]
        if name == 'language' and isinstance(value, basestring) and utf8(value) in LANGUAGES:
            value = LANGUAGES.index(utf8(value))
        self.prefs[name] = preferences({name: value}, self.touch)[name]
        if name in SLIDER_INFO:
            self.update_slider(name)
        elif name in NUMERIC and str(self.prefs[name]) != typed:
            self.inst.SetInputValue(ui_id(name), str(self.prefs[name]))
        self.save()

    def update_slider(self, name, reset=False, editing=False):
        value = self.prefs[name]
        key = ui_id(name)
        position = value - SLIDER_INFO[name][1]
        caption = slider_caption(name, value)
        # Keep the existing registration, ordering and active drag intact.
        model = self.inst.GetSettingsControl(key)
        if model:
            model['name'] = caption
        if reset:
            self.inst.SetSliderValue(key, position)
        node, root = current_page()
        if not root:
            return
        row, label = slider_row(node, root, name)
        if not label:
            return
        control = name in self.inputs and node.GetBaseUIControl(row + '/title_panel/' + EDITOR + '/number')
        box = control and control.asTextEditBox()
        if box:
            if not editing:
                self.set_input(name, box)
        else:
            label.SetText(caption, True)
        if reset:
            set_thumb(node, row, position)

    def set_input(self, name, box):
        text = str(self.prefs[name])
        self.inputs[name] = text
        box.SetEditText(text)

    def finish_input(self, name, text):
        if name not in self.inputs:
            return
        node, root = current_page()
        if not root:
            return
        row, label = slider_row(node, root, name)
        ctrl = label and node.GetBaseUIControl(row + '/title_panel/' + EDITOR + '/number')
        box = ctrl and ctrl.asTextEditBox()
        if box:
            self.read_input(name, box, True, text)

    def read_input(self, name, box, finished=False, text=None):
        text = utf8(box.GetEditText() if text is None else text)
        if text == self.inputs.get(name):
            return
        _, minimum, maximum, _ = SLIDER_INFO[name]
        if not text.isdigit() or len(text) > 3:
            if finished or text:
                self.set_input(name, box)
            return
        typed = int(text)
        if not finished and typed < minimum and len(text) < 3:
            # Allow the player to type 1, 12, 125 in the 50–200% field.
            return
        value = max(minimum, min(maximum, typed))
        if value != self.prefs[name]:
            self.prefs[name] = value
            self.update_slider(name, reset=True, editing=True)
            self.save()
        if (finished or value != typed or len(text) == 3) and text != str(value):
            self.set_input(name, box)
        elif text == str(value):
            self.inputs[name] = text

    def tick(self, top, frame):
        if self.pending_page is not None:
            self.change_page(top)
            return
        if top != 'setting_screen':
            if self.inputs:
                self.inputs.clear()
            if self.page and self.viewed:
                self.build_page(0)
            return
        if self.page:
            self.viewed = True
            return
        if not self.inst or frame % 3:
            return
        node, root = current_page()
        if not root:
            self.inputs.clear()
            return
        for name, (title, _, _, _) in SLIDER_INFO.items():
            row, label = slider_row(node, root, name)
            parent = row + '/title_panel'
            path = parent + '/' + EDITOR
            panel = name in self.inputs and node.GetBaseUIControl(path)
            if not label:
                if panel and panel.GetVisible():
                    panel.SetVisible(False)
                self.inputs.pop(name, None)
                continue
            fresh = not panel
            if not panel:
                panel = node.CreateChildControl('wawla_settings.' + name, EDITOR,
                                                node.GetBaseUIControl(parent), True)
            control = panel and node.GetBaseUIControl(path + '/number')
            box = control and control.asTextEditBox()
            if not box:
                continue
            if utf8(label.GetText()) != title:
                label.SetText(title, False)
            # A sibling of the label remains clickable outside the label's own bounds.
            x = label.GetSize()[0] + 5
            if panel.GetPosition() != (x, -2):
                panel.SetPosition((x, -2))
            if fresh:
                panel.SetVisible(True)
                self.set_input(name, box)
            else:
                self.read_input(name, box)

    def flip(self, name):
        new = not self.prefs[name]
        self.prefs[name] = new
        if self.inst and not self.page:
            self.inst.SetToggleValue(ui_id(name), new)
        self.save()

    def reset(self, _key, _value=None):
        self.prefs.update(preferences(None, self.touch))
        for key, _ in OVERLAY:
            self.inst.SetToggleValue(ui_id(key), self.prefs[key])
        for key in SLIDER_INFO:
            self.update_slider(key, reset=True)
        for key in NUMERIC:
            self.inst.SetInputValue(ui_id(key), str(self.prefs[key]))
        self.inst.SetDropDownValue(ui_id('language'), LANGUAGES[0])
        self.save()
