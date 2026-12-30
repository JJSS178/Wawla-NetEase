# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Receive edit completion from fields mounted on NetEase's settings page."""
import mod.client.extraClientApi as api

from WawlaScripts.config import MOD, CLIENT

Proxy = api.GetUIScreenProxyCls()
Binder = api.GetViewBinderCls()
Request = api.GetViewViewRequestCls()


class PercentInputs(Proxy):
    def finish(self, name, args):
        host = api.GetSystem(MOD, CLIENT)
        if host and host.ready:
            host.settings.finish_input(name, args.get('Text'))
        return Request.Nothing

    @Binder.binding(Binder.BF_EditFinished, '#wawla_percent_x')
    def horizontal(self, args):
        return self.finish('x', args)

    @Binder.binding(Binder.BF_EditFinished, '#wawla_percent_y')
    def vertical(self, args):
        return self.finish('y', args)

    @Binder.binding(Binder.BF_EditFinished, '#wawla_percent_alpha')
    def opacity(self, args):
        return self.finish('alpha', args)

    @Binder.binding(Binder.BF_EditFinished, '#wawla_percent_scale')
    def scale(self, args):
        return self.finish('scale', args)
