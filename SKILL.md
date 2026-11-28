---
name: cities-skylines-save-map
description: Diagnose Cities Skylines II saves, export offline city maps, and name roads, stations, schools, parks and civic facilities from real-city references or fictional settings. Use for whole-city naming, highway continuity, native save repair and interactive transport maps; distinguish map edits from save writes.
---

# Cities Skylines city naming and offline maps / 天际线全城命名与离线地图

适用于任意城市的命名需求；二进制工具只支持经校验的 Cities Skylines II `.cok` 格式。CS1 或不同格式先识别版本，不套用本工具。城市名称、文化、年代、行政区划、道路编号、地图朝向和交通规则由玩家决定。既有城市案例只作示例，不成为其他城市的默认设定。

## Scope and source / 范围与输入

1. 识别用户要修改地图、游戏存档，还是两者。沿用已经明确的授权与偏好；缺失的必要设定才询问。默认从用户指定的最新存档或最终 HTML 工作。
2. 核对文件时间、城市、人口与 SHA256。新版重存会改变实体 ID，不能沿用旧城市、旧版本的名称表或实体索引。
3. Name-only edits must preserve geometry, direction, speeds, topology, stops and route costs. Map grouping IDs may change; retain native aggregate IDs. 图上补线、平滑、编号不等于游戏修复。
4. 保留有意自定义名称，除非用户明确要求覆盖。原生 `CustomName` 标记不是“玩家手工命名”的充分证据：设施可能继承旧默认路名。对这类例外用显式清单记录依据。

## Read the relevant workflow / 按需读取

- 全城道路、建筑、真实参照或架空设定：读 [city-naming.md](city-naming.md)。用 [city-profile.example.json](city-profile.example.json) 收集本城设定；复制并按玩家要求修改，不默认照搬示例。
- 统一高速、双向车道、跨桥主线及路网核验：读 [highway-continuity.md](highway-continuity.md)。
- 站台、学校、公园和市政单位：读 city-naming.md 的对应章节。`name_facilities.py` 实现“最近道路·单位”及全局消歧。
- 游戏读档失败、资源索引、缺路、地铁断点、离线回写：读 [native-repair.md](native-repair.md)。不靠推测生成可运营连通性。
- 地形水体、建筑轮廓、公共交通导航、驾驶回放与手机界面：读 [map-workflow.md](map-workflow.md)。
- 可复制命令、安装和限制：中文 [README.md](README.md)，English [README_EN.md](README_EN.md)。
- 其他语言玩家、英文界面或多语地名：读 [localization.md](localization.md)。分开确定 UI、专名和说明文档语言；先渲染再翻译静态及动态界面，保留路由内部键。默认模板为中文，不能把提示词适配宣称为已内置所有语言。

## Work products / 产物与工具

本技能采用扁平目录；脚本和模板均相对本文件定位。无需历史工作目录、某玩家的存档或账户路径。依赖见 requirements.txt；原生过滤数组读取需要玩家本机合法安装的 PipelinePlugin.dll，该 DLL 不随技能分发。

- `cs2_native.py`: 只读 CRC、帧边界、解压验证及 SaveReader。
- `extract_city_map.py` → `extract_landscape.py` → `render_city_html.py`: 从新存档提取路网、交通、地形，生成自包含 HTML。内置通用模板不包含玩家城市数据。
- `map_bundle.py unpack/pack`: 从最终 HTML 恢复数据与界面再修改；保留已有界面设置与手工成果。
- `apply_naming_plan.py`: 对指定快照应用明确命名清单；道路可按真实走廊重组，站点、单位、区划和线路可单独命名。该脚本不是自动推断引擎，也不回写 `.cok`。
- `facility_catalog.py`: 从匹配存档读取原生设施类型，输出可审查的默认名清单。
- `name_facilities.py`: 按建筑入口（若有）或中心到道路折线的距离取最近道路，以“道路·单位”命名，同路同类附中文序号；完整名称不得重复。`--local-roads-only` 仅在玩家要求以普通道路为参照时使用。
- 游戏名称回写仍需适配目标版本的 NameSystem 与 CustomName；没有通用写入器。不能承诺任意版本自动修复或自动写回。

## Acceptance / 验收

- 所有主线双向车道共用同一名称与编号；跨立交、桥梁、隧道连续，实际匝道不冒充独立主线。
- 每个地图道路边恰好归属一个展示组；普通道路与高速命名计划不能漏边、重边；地图组记录原生来源。
- 设施名称唯一，学校学段有原生依据；同站对向站台共用站名，不同站址可辨识。搜索、站序、导航、驾驶提示同步读取新名称。
- 名称修改前后比较所有非命名字段；检查 JS 语法与实际页面显示。路由未改只需代表性导航验证，有改动则验证有向通行、转弯与时间/距离成本。
- 回写存档另存副本并检查 CRC、帧、实体引用；只声明实际验证的层次，未进游戏就不声称载入或模拟成功。
- 用户要求清理时只清理已验证的过程文件；优先回收站。最终地图可直接解包维护。

## Sharing / 分享

只有用户明确要求才发布到外部服务。本次发布授权不成为以后自动上传城市文件的许可。发布技能时按文件清单检查，排除 `.cok/.cid`、游戏 DLL、凭据、本机路径、完整城市数据和巨大版本库；只分享通用代码、模板、说明与必要的小型合成示例。
