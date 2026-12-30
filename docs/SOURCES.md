# 来源、许可和发布说明

[返回首页](../README.md) · [许可全文](../LICENSE) · [署名与修改声明](../NOTICE.txt)

## 来源

本项目是 JJSS178 维护的非官方网易版移植。2026-12-31 发布的 1.2.0 使用 **GNU Lesser General Public License v2.1 only**，SPDX 标识为 `LGPL-2.1-only`。

| 参考对象 | 用途与归属 |
| --- | --- |
| [Wawla 2.6.275](https://www.curseforge.com/minecraft/mc-mods/wawla-what-are-we-looking-at) | Darkhax 和贡献者开发的 What Are We Looking At。依据 1.12.2 版的功能与配置进行移植，转换了 8 份语言表，增补和修订了简体中文。鸣谢 Waila 原作者 ProfMobius |
| [上游许可](https://github.com/Darkhax-Minecraft/WAWLA/blob/41623d982e938df2575d38b7b02ec323bfbf48d3/LICENSE) | 旧的 1.12.2 分支没有独立许可文件。参见 [Darkhax 对许可的公开说明](https://github.com/Darkhax-Minecraft/WAWLA/issues/145#issuecomment-864392229) 及项目补充的 LGPL 2.1 正文 |
| [Jade 11.12.2](https://github.com/Snownee/Jade) | Snownee 的 Forge 1.20.1 模组，参考显示行为和交互。其许可为 CC BY-NC-SA 4.0，该许可不因本项目采用 LGPL 而改变。本项目未打包 Jade 程序、贴图、词表或反编译文件 |
| Minecraft Java 1.12.2 与网易 ModPC | 方块属性、物品编号、实体食物和职业等事实映射。图标使用游戏运行时渲染器，仓库不含游戏原始资源或 SDK |
| 网易版原生实现 | 独立编写的客户端、服务端、UI、联动逻辑和绘图脚本。其他组件通过公开 ID 和可选接口联动，无需复制它们的文件 |

参考文件的 SHA-256 可用于核对来源。

```text
Wawla-1.12.2-2.6.275.jar          272A3229F669BFE1BC1AF748BF8F5FE312C2EFA11F6798584F1029B899D95453
Jade-1.20.1-Forge-11.12.2.jar    50495E551BD3914D040C14924176649584A5C815D1F1A19EB3B410E30347DC7C
LICENSE                          20C17D8B8C48A600800DFD14F95D5CB9FF47066A9641DDEAB48DC54AEC96E331
```

## 取得和修改源码

下载 [1.2.0 对应源码](https://github.com/JJSS178/Wawla-NetEase/archive/refs/tags/v1.2.0.zip)，或在本仓库检出 `v1.2.0`。编辑 `src/behavior_pack_wawla/WawlaScripts` 中的 Python 文件或 `src/resource_pack_wawla` 中的界面和纹理，重新用网易开发工具导入 `src`。没有编译或加密步骤。

完整的生成结果已随源码分发。以下操作仅供需要重新生成素材或数据的维护者使用。

- `.tools/art.py` 在 Python 2.7 和 Pillow 6.2.2 下生成像素图、包图标与 HUD 的 JSON。无需第三方模组贴图。
- `.tools/extract.py` 在 Python 2.7 下从本地参考资料重新生成语言、方块和动物数据表。环境变量 `WAWLA_JAR` 指向自行取得的 Wawla 2.6.275 JAR，`MODPC_ENTITIES` 指向 ModPC 3.10.0.467018 的 `data/behavior_packs/vanilla/entities`。方块参数来自 [254 条默认状态记录](../.references/block-facts.tsv)，原有配置值见 [40 项开关](../.references/wawla-defaults.json)。
- `.tools/package.py` 只打包 `src`，保留 Python 源码、JSON、纹理、许可、署名和对应源码地址。生成器不会被游戏加载。

## 再分发

1. 保留作者信息、适用的版权声明、无担保说明和完整许可。两个包内都附有 `LICENSE.txt` 和 `NOTICE.txt`。
2. 修改后分发时，在所改文件中显著标出改动和日期。本组件及其修改版依照 LGPL 2.1 许可提供。
3. 为发布版本保留完整可修改源码和构建脚本。当前导入包本身含可读脚本。若平台对包进行编译、加密或重新封装，请按 LGPL 2.1 第 4、6 节等适用条款提供对应源码和修改所需资料。仅提供项目首页链接未必足够。
4. 在平台的组件详情中保留版本对应的源码下载地址。若平台移除许可文件、限制修改或禁止再分发，请先核对平台条款和实际交付物是否满足许可要求。公开仓库不能替代平台审核，也不授予其他组件或游戏素材的使用权。

## 本版验证范围

网易 ModPC 3.10.0.467018 与 3.10.0.497243 均在有标题栏的 960 × 580 窗口中验证。每个版本分别检查 31 个准星场景、8 次挖掘采样、5 组独立绘制样例、7 组设置用例、12 次分类切换和 8 次界面测量。另与无尽贪婪 1.0.159、等价交换 1.0.11 联调 36 个场景，每个客户端取得 72 组控件读数。

挖掘起点通过客户端的开始挖掘回调重放，随后由测试世界实际生成拾取物、切换所选槽位并读取提示框。设置测试调用原生控件和回调。以上结果不代表手动鼠标全流程、手机实机、第三方服务器或网易发布审核结果。
