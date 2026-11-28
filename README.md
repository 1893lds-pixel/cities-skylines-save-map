# Cities Skylines Save Map · 天际线全城命名与离线地图技能

[English documentation](README_EN.md) · [技能入口](SKILL.md) · [MIT License](LICENSE)

面向《都市：天际线 II》玩家的 Codex / AI agent 技能：按真实城市参考或架空文化设定，为全市道路、车站、学校、公园及公共设施命名，并导出带道路、铁路、水体、建筑轮廓与导航的独立 HTML 地图。

它由可复用说明、只读存档解析器、名称应用工具和不含玩家数据的地图模板组成。**这不是游戏 Mod，也不是任意版本存档的一键修复器。**

## 能做什么

- **全城命名**：使用玩家指定的语言、地域文化、年代、区划、参考城市、编号体系和保留名单；支持完全架空设定。主要道路按地形、走向和片区主题分配名称。
- **高速连续性**：双向平行车道共用同一名称及编号，检查立交前后主线；不以旧 aggregate、单段长度或最短路捷径错误分路。跨桥主线保持名称，桥梁仍可作为地标。
- **车站**：按邻近街道、实际路口和地标命名。同站对向站台同名，不同位置能区分；主要铁路站、机场和枢纽可保留既有名称。
- **学校**：用原生学段区分小学、中学、专科和大学；中小学可采用“某区第一小学/第二中学”，不把大学改成中学。
- **公园与市政**：默认名称改为“道路·单位”，按到道路折线的距离选最近道路，同路同类加序号消歧，完整名称唯一。有意命名的地标优先保留。
- **地图**：道路、原生轨道、车站、客运线路、地形、水面、建筑地块；按类别筛选交通线路，区分市内与对外铁路。
- **导航与驾驶**：有向道路、配置限速、时间/距离两种偏好；公交接驳可选步行、骑行、打车；自由旋转、全程驾驶回放、路口方向提示、手机顶部工具栏。
- **离线诊断**：ZIP CRC、Zstd 帧、资源身份、实体关系、站点关联与轨道连通的核查方法。原生修复需要目标版本的具体证据与另存副本。

## 安装技能

将本仓库克隆或解压到你的技能目录，文件夹名为 `cities-skylines-save-map`，并确保其根目录能看到 `SKILL.md`。本仓库采用扁平结构，Python 脚本、参考文档和地图模板都在同一层。

示例路径：`~/.codex/skills/cities-skylines-save-map/`。也可以将 SKILL.md 及其引用文件交给支持本地文件和脚本的其他 AI agent。

安装 Python 依赖：

```powershell
python -m pip install -r requirements.txt
```

已在 Windows x64 / Python 3.13 上使用真实 CS2 存档验证。直接读取原生过滤数组还需要游戏安装目录内的 `Cities2_Data/Plugins/x86_64/PipelinePlugin.dll`。**仓库不分发游戏 DLL、存档或 CPython 二进制依赖。**地图 JSON 的命名和打包工具无需启动游戏；原生二进制解析未承诺跨平台或覆盖所有游戏版本。

## 对 AI 这样说

> 使用 $cities-skylines-save-map，处理我最新的城市存档。道路参考舟山和宁波，保留有意自定义名称；平行高速双向车道同名同号，主线穿过桥梁也不要改名。车站按路口命名，学校按区编号，默认公园和市政单位用“道路·单位”且不得重复。只更新 HTML。

> 使用这个技能，为我的架空海港共和国命名。采用我提供的区划、语言词根和 H/P 公路编号；新城区用航海主题、旧城保留历史街名。先依据实际路网组织完整走廊，再把名称应用到地图。

> 检查这个城市地铁是站点关联缺失还是隧道断开。只在最新存档副本上做有证据的修复，并更新离线地图。

可复制 [city-profile.example.json](city-profile.example.json) 记录设定。它是给 agent 使用的配置说明，不是自动生成任意城市路名的单击程序。agent 需要根据空间关系生成并核对命名计划。

## 命令行快速开始

在仓库目录运行，示例中的文件路径替换为你的实际路径。输出必须是新文件；不要将输出指向原存档。

```powershell
# 1. 只读校验存档
python -B -X utf8 cs2_native.py "C:/path/City.cok" --report "work/integrity.json"

# 2. 提取路网、设施、车站与原生客运线路
python -B -X utf8 extract_city_map.py --save "C:/path/City.cok" --native-dll "C:/path/PipelinePlugin.dll" --output "work/map-data.json"

# 3. 地形、水深和建筑地块（会更新工作 JSON，并保留一次备份）
python -B -X utf8 extract_landscape.py --save "C:/path/City.cok" --native-dll "C:/path/PipelinePlugin.dll" --map-data "work/map-data.json"

# 4. 使用内置无玩家数据模板生成单文件地图
python -B -X utf8 render_city_html.py --map-data "work/map-data.json" --output "output/City.html"
```

`cs2_native.py` 的 report 父目录需事先存在，例如 `New-Item -ItemType Directory -Force work`。

继续维护已有 HTML：

```powershell
python map_bundle.py unpack "output/City.html" "work/edit"
# 根据命名计划修改 work/edit/map-data.json，保留已有界面与用户设置
python map_bundle.py pack "work/edit" "output/City-updated.html"
```

应用明确命名计划：

```powershell
python apply_naming_plan.py --map-data "work/edit/map-data.json" --plan "work/plan.json" --output "work/named.json"
```

计划必须带当前存档的 `source_sha256`。道路走廊需要实际 `edge_ids` 和唯一 `map_group_id`；设施、车站、区划和线路使用实体 ID→新名称字典。详见 [命名文档](city-naming.md)。脚本只应用已核对的决策，不自动把近邻道路连成高速。

默认设施命名：

```powershell
python facility_catalog.py --save "C:/path/City.cok" --map-data "work/edit/map-data.json" --output "work/catalog.json"
# 审查单位类型及 is_default；原生 CustomName 并不保证是玩家手工名称
python name_facilities.py --map-data "work/edit/map-data.json" --catalog "work/catalog.json" --output "work/facilities.json"
```

只有明确要把“胡桃木街”等设施继承街名也视为默认名时，才添加 `--street-label-defaults` 生成候选清单。`name_facilities.py --local-roads-only` 可将最近道路限制为普通道路；默认按玩家“最近道路”的字面含义比较全部道路。

## 导航和显示约定

内置模板继承以下可调整的游戏地图估算政策：高速120、快速路80、城市大路60、小路30 km/h；高速出口禁左转/调头；公交每端5 km站点搜索，步行5、骑行15 km/h，打车按道路方向与限速并加候车。它们不是对真实世界法规或实时交通的描述，也不直接改游戏限速。

距离采用原生路长，预计时间考虑速度、接驳和候车；公共交通使用存档线路区间。缺失停靠点和无效费用不凭空补通。轨道实线用原生路径，站序示意与真实路径分开。缺少实际车道数据时路口框仅提示方向，不声称精确车道选择。驾驶时收起大面板，手机工具位于顶部。

## 存档修复与回写限制

工具主要是只读提取与地图编辑，**没有通用 `.cok` 名称写入器**。用户要求回写时，agent 必须针对版本实现 NameSystem/CustomName 变更、CID 关系、压缩和实体引用校验，另存副本。源文件不覆盖；压缩与离线结构验证不能代替实际游戏载入和持续模拟测试。

注册表缺失时，地图只读模式可依赖组件提取几何与宽泛类型；这不代表已经恢复资源身份。需要旧档恢复道路/站台时，以三维几何、曲线、方向和引用匹配，不能按相近 ID 或“看起来很近”迁移。只有显示缺口时优先修地图；估算补绘要与原生修复区分。

## 文件与隐私

仓库只包含通用技能、源代码、无城市数据模板和合成验证。你的存档、导出地图、资源表、账号目录和命名记录默认保留本地。每次外部发布需要该次用户指令；技能不会因曾经发布过而自动上传以后城市。

## 验证

```powershell
python -B -X utf8 self_check.py
```

检查最近道路不是道路中心、同路设施命名唯一、保留自定义地标、计划快照匹配、道路覆盖与非命名字段不变。真实地图还需浏览器检查标签、搜索、站序和代表性导航。

## 其他语言玩家与 HTML 界面语言

可直接复制 [多语言提示词与翻译流程](localization.md) 中的英文、日文、德文、法文、西班牙文、韩文或通用提示词。分别指定 `ui_language`、`place_name_policy` 和 `documentation_language`：例如英文界面配中文地名，或日文界面配架空城市名称。

这是由 AI 按提示词完成并检查的本地化工作流。内置模板仍为简体中文，没有预装所有语言，也没有运行时语言切换按钮。先生成地图，再翻译界面与导航消息；只改界面时城市数据保持一致。

## English summary

An agent skill for naming entire fictional or real-inspired Cities Skylines II cities and producing standalone offline HTML maps. Paired highway carriageways share one route identity; stations follow nearby streets; schools use verified education levels; default parks and civic facilities use unique `Road·Unit` names. Includes read-only save tooling, explicit naming-plan application and a data-free map template. Native save repair/write-back is version-specific, not a universal one-click feature. See [README_EN.md](README_EN.md) for full English instructions.

MIT-licensed project code. Cities: Skylines and related game assets belong to their respective owners; this is an independent player tool.
