# Wawla 高亮显示 · 网易版

<img src="src/resource_pack_wawla/pack_icon.png" alt="Wawla 高亮显示图标" width="80" align="right">

瞄准方块、生物、容器或机器，查看名称、图标、来源和当前状态。潜行可以展开更多信息。这个非官方移植版使用网易《我的世界》ModSDK，沿用 Wawla 的配置习惯，并参考 Jade 的信息呈现方式。

**1.2.0** · [使用说明](docs/GUIDE.md) · [模组接入](docs/PROVIDERS.md) · [版本记录](CHANGELOG.md) · [许可与来源](docs/SOURCES.md)

## 快速开始

1. [下载 1.2.0 的完整源码](https://github.com/JJSS178/Wawla-NetEase/archive/refs/tags/v1.2.0.zip) 并解压，用网易开发工具导入包含 `studio.json` 的 **`src` 目录**。
2. 在同一个世界启用「Wawla 高亮显示 · 行为包」与「Wawla 高亮显示 · 资源包」。联机时服务端和客户端使用配套版本。无需安装 Java、Forge 或原版模组。
3. 看向一块钻石矿石，切换木镐和铁镐，检查标题旁的采集判断。再对准普通箱子，潜行展开物品。
4. 通过暂停菜单的「模组设置 → Wawla 高亮显示」或聊天中的 `.wawla`、`.jade` 打开设置。顶部四个百分比可以直接点击输入，也可以拖动滑条。

## 这版改了什么

| 场景 | 提示内容 |
| --- | --- |
| 手持橡木原木挖树 | 拾取同种物品后进度继续。切换到其他物品或工具时保留已有进度，用新速度估算剩余部分 |
| 挖矿 | 标题旁显示推荐工具和采集判断，底部显示挖掘条。可单独关闭百分比文字 |
| 箱子、木桶、运输矿车 | 合并同类物品，种类少时显示名称，种类多时显示图标与数量。限服务端允许读取的内容 |
| 生物与掉落物 | 生命、护甲、效果、幼崽成长、繁殖、职业、主人、马匹属性、物品名称与附魔 |
| 工作方块 | 熔炉与酿造、附魔台、雕纹书架、蜂巢、营火、炼药锅、音符盒和红石信息 |
| 可选联动 | 无尽贪婪、等价交换、叮咚基、JavaJEI，以及其他模组主动注册的物品、加工、储能与储液数据 |

挖掘进度是客户端估算。网易端可用字段随版本、目标和权限变化，缺失时省略相应信息。Forge 专属能力、Java 展示实体及其插件不能直接在网易端运行。

## 构建和测试

运行时源文件和绘图资源都在仓库中。直接使用 `src` 即可，无需运行生成器。要打包，在仓库根目录用 Python 3 或 Python 2.7 执行以下命令。

```sh
python .tools/package.py
```

输出为 `dist/Wawla-NetEase-1.2.0.zip`，打开压缩包即可看到工程元数据和两个包。脚本会核对版本、UUID、许可文件、文件清单和归档内容。

网易脚本运行时使用 Python 2.7。要在本地运行模拟测试，请使用已有的兼容解释器。

```sh
python2.7 -B -m unittest discover -s .tools -p "test_*.py"
```

缺少可选模组或开发机实测记录时，对应的本地集成用例会跳过。源码库不附带实际存档、测试探针、游戏日志或第三方模组。

## 许可和署名

本项目采用 [GNU LGPL 2.1 版，仅此版本](LICENSE)（`LGPL-2.1-only`），按现状提供，不作任何担保。改编日期为 2026-12-31。分发时请保留 [署名和修改声明](NOTICE.txt)、许可证及对应的可修改源码。

原作 [What Are We Looking At](https://github.com/Darkhax-Minecraft/WAWLA) 由 Darkhax 和贡献者开发，[原作下载](https://www.curseforge.com/minecraft/mc-mods/wawla-what-are-we-looking-at)。鸣谢 ProfMobius 创作 Waila。信息布局参考 Snownee 的 [Jade](https://github.com/Snownee/Jade)。本仓库仅分发本网易组件及其开发资料，不含 Jade 代码、贴图、语言包或 JAR。原作者、Mojang、微软和网易均未为本移植版背书。
