# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
from mod.common.mod import Mod
import mod.server.extraServerApi as serverApi
import mod.client.extraClientApi as clientApi

from WawlaScripts.config import MOD, SERVER, CLIENT, VERSION


@Mod.Binding(name=MOD, version=VERSION)
class Wawla(object):
    @Mod.InitServer()
    def init_server(self):
        serverApi.RegisterSystem(MOD, SERVER, "WawlaScripts.server.system.Inspector")

    @Mod.InitClient()
    def init_client(self):
        clientApi.RegisterSystem(MOD, CLIENT, "WawlaScripts.client.system.Overlay")
