# 离线地图工作流

## 从最终 HTML 继续

用 map_bundle.py 解包，不必保留过程目录。已验证布局为五个内嵌 script：`const D=<JSON>;`、RouteCore、TransitCore、DriveCore、app。模板使用 DATA/ROUTE/TRANSIT/DRIVE/APP 五个标记。最终 HTML 离线运行，无 CDN 和运行时 fetch。不要同时携带过时 map-data 与新 HTML 再随机选源。

先保留现有 JS 与用户数据，只重建必要字段。新游戏重存后 ID 可改变，旧地图的 ID 不能直接拼到新图。

## 数据约定

- 世界水平坐标 `[X,Z]`，高度 Y 保留用于原生匹配；世界数据不因显示旋转而改写。江汉默认逆时针 90°，北在画面左侧。
- 新城市默认北向上，不继承江汉个案的高速命名、车站归组或河湖名。四档限速是显式导航估计规则，不应称为从游戏读出的实际限速。
- `roads[]`: id,u,v,p（真实采样点）,l（真实长度）,n（路名）,a（聚合组ID）,k（显示道路等级）,carSpeed[正,反]（m/s，0=禁行）,walkable,bikeDirs。`mapP` 仅显示平滑；不得拿其长度覆盖 l。
- `nodes`: ID → [X,Z]；`groups`: 名称/片区/道路索引列表。同名平行主线连贯命名，较长高速边不应只因旧名带匝道就归为匝道。依据 prefab、连续性、平行关系和前后主线判定。
- `stations`: 站房和站台独立 ID，nativeParent/nativePosition/accessP 保存原始关系；stationComplex 只用于逻辑枢纽归组，mapHidden 隐藏重复站房。跨区换乘保留实际入口间步行时间。
- `transit`: 保留 stop/via/unresolved waypoint；routingSegments 为可运营区间及距离/时间；displayPaths 为原生 RouteSegment→lane 路径。对外铁路根据原生 OutsideConnection 判断，不能只看站名或位置靠边。
- `railDisplayPaths`: 原生 TrackLane 曲线链。用确切 PathNode(entity,payload) 连线，保留多线/立体分叉；显示时连续Bezier和虚线相位，不能靠平面距离串起平行轨道。
- `landscape`: bounds、water多边形带holes、relief高度带、buildingParcels地块、buildingAreas合并区域、waterNames名称锚点。

## 导航与模拟

有向图由实际车道/通行方向构建。距离成本用 l；时间用 l/speed。禁行边不进入图。转向约束需要 `(入边,节点,出边)` 状态，不能以节点最短路忽略高速出口禁左禁调头。

公交先类别再线路；轨道交通、公交、市内铁路、对外铁路、轮渡、航空分别筛选。轨道途经点可合并展示区段但不能作为可上车站；未修复停靠关联不得凭近邻补通。

时间和距离两种指标都覆盖接驳、乘车和换乘。江汉个案的 5km 是每端接驳搜索半径；步行、骑行/推行、打车分别计算真实路网路径。换乘入口不因站房归组而变零距离。实际线路段使用存档距离/时间，候车和站停仅是显式估计。彩色站序示意线与原生轨道路径区别呈现。

驾驶回放沿真实可达路径建立显示曲线，只对短回旋和连接处做受约束平滑。站在路口时直行/右转直接衔接，不能改变道路连接；车道提示优先原生 Junction lane 数据，缺失时标为方向建议。移动端工具放顶端，播放时隐藏大面板，保留简洁导航和控制。

验证至少包括：单行反向不可走、距离最短与时间最短可不同、出口禁转、超过1.2km但小于5km的接驳可行、超5km拒绝、公交不可逆向凭空连通。展示更改不应触发重算原生路网。

## 地形、水体和建筑

参数以实际二进制元数据为准；以下是江汉当前版本验证布局，不是跨版本常量。

TerrainSystem 解压帧起始4字节长度后，两张4096² uint16图，分别由宽高后紧跟过滤数组组成；stride2。末尾12float包含高度scale/offset、可玩区offset/size与外部世界参数。第二张是可玩区域。原值 **先转 float 再乘 scale/65536**，避免uint16溢出。

WaterSystem 在 offset20 读2048²尺寸，offset28开始float4过滤数组，stride16。第一通道带符号水深；阈值 >0.2m 提取轮廓，7m网格中心对齐地形范围。保留内洞和岛，不把负水深画成水面。通过建筑/道路岸线叠合与地形高度+水深复核坐标方向。

BuildingData 的 lotSize int2 ×8m，按 Transform quaternion 将四角旋转到[X,Z]。这是**建筑地块轮廓，不是屋顶mesh**。排除Deleted、ServiceUpgrade的重复地块；远景union合并近邻地块，近景画每块。水、地形、建筑层先画，再画交通与文字。空间裁剪/分级显示控制性能。

河湖按形态和片区风格起名；相通湖湾可独立命名，但不声称水文上独立。名称锚点应通过polygon.contains验证，不因地图旋转误判方位；主要水系远景标名，小湖放大显示，标签避让。河湖可搜索看说明，不能把水中标注点当陆路导航终点。更新地形时重新验证旧锚点。

## 2024 年旧存档兼容（东宁、洲山实测）

- 旧 TerrainSystem 在长度前缀后多 16 字节标识，数组从 offset20 而非 offset4 开始。逐个验证两张图的尺寸、数组边界与末尾48字节参数，不能只按固定偏移读取。旧 WaterSystem 可在 float4 数组后直接结束，没有新版附加尾部。
- 洲山 PrefabSystem 帧只有4字节零，缺少资源名称表。地图只读路径显式启用 `SaveReader(..., allow_missing_registry=True)`，依靠 PrefabRef 和组件读几何/类型；默认严格模式仍拒绝缺表。不能借另一城市的注册表给未知实体补名字，更不能将地图成功当成游戏修复。
- `Game.Areas.Node` 过滤缓冲先是每实体 count 的独立 stride4 列，再是全部节点的 stride16 数据；普通 buffer4 则是 count 与该实体记录交错排列。两者不可共用同一解码假设。
- 车流方向只统计带 `EdgeLane` 的 `CarLane`，排除 MasterLane、PublicOnly、Forbidden、Runway、SideConnection，按 Invert/Twoway 判向，并核对曲线与道路端点。侧向连接会产生虚假的反向车道。
- RouteSegment 的 PathElement 是变长记录：实体、两个参数的压缩标记及可选float、标志字节。按原生曲线方向采样，无法连续的几何断开显示；不凭近邻造隧道或航线。用实际区间首尾与 waypoint 验证 segment 的索引偏移。
- 线路导航采用原生 RouteInfo 距离/时间，缺失停靠点或无效费用的区间排除。东宁有一条公交线两个未关联停靠点；洲山有三个无效费用区间。导出不将它们凭空补通。货运线路通过车辆 prefab 组件排除，避免资源名称缺失时误当客运。
- 未命名设施和车站使用片区、类型和简短序号；实体ID留在数据字段中，不出现在默认展示名称。原有自定义名称保持原样。
