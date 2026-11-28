# City naming / 全城命名规则

## Establish the city's setting

先记录玩家的语言、文化、年代、城市规模、行政区、参考城市、架空国别和保留名单。已有要求优先，不因技能示例重复问确认。实际来源路名需要查可靠地图或官方资料，记录来源；不得把仿拟路名宣称为现实标准地名。真实参照城市的词库与玩家城市的空间布局分开处理。

示例：沿海群岛可采用舟山、宁波的港城和街巷风格；另一城市可参考厦门；内陆古都、北方工业城或完全架空国家同样可定义自己的主题。不要在所有新城市硬编码这些实例。

## Roads

- 根据主次等级、方向、街区、用途、沿岸/山地/大学区等空间关系分配名称；先主要走廊，再支路街巷。较长道路不因单段长度或原名含“匝道”而被判为匝道。
- 同一原生 aggregate 可能同时含主线与匝道，不直接当成完整命名单位。双向平行高速共用一个名称/编号。连续主线穿过桥梁和立交时保持名称，桥名作为地标或路段说明。
- 保留已经有意命名的道路，用户明确纠正时按新的整条线路定义覆盖。重名可仅在确认为同一走廊时合并，不能把两个远离的道路因同名误连。
- G/S 是一种可选设定，按对外骨干、地方疏港、机场支线等角色匹配。保留已有合适编号，同一编号不分给无关线路；不同架空国别可用自己的前缀。说明游戏拟用编号，不冒充现实道路认定。
- 计划记录 exact native edge IDs；不通过名字全局字符串替换去修改不相关字段。使用 apply_naming_plan.py 时为新地图组提供唯一 map_group_id，保留 nativeAggregate。

## Stations and transport facilities

公交、轻轨、地铁以附近道路、交叉口或地标命名。距离到道路折线/入口，不用长道路的中心点。同站对向站台应同名；不同位置的站不能整条线都叫“环岛路站”。可使用“环岛路·百丈路口”，其次附近学校、片区或道路区段；必要的同名消歧针对站址而非单个站台。

优先检查整个同名道路的实际交叉口，不限于离站最近的那一条短边的两个端点。路口相距较远时用地标或路段，不能将远处并不相接的两条街拼成虚构路口。

铁路枢纽、机场、码头已有明确地标名时保留。相邻站房经原生父子/入口和空间证据确认同属一个枢纽后统一名称；广场、入口、站台编号按用户选择保留。地图归组不合并原生轨道实体。

## Schools

按原生 SchoolData / 对应版本教育组件确定学段，不能凭旧街道名称猜测。已验证布局中 educationLevel 为 SchoolData 的第9字节：1小学、2中学、3专科、4大学；换版本须核对序列化。

小学与中学在各行政区分别稳定编号，如“临海区第一小学”“临海区第二中学”；排序用区内空间顺序及稳定 ID 打破并列，后续修改尽量不重排已有编号。大学与专科保留属性，不改成小学中学。玩家对高校也有编号要求时，可用“某市第一高等专科学校”等完整名称。

## Parks and civic units

默认公园、市政单位采用“最近道路·单位”，完整名称唯一。单位类型从原生组件或可验证资源身份读取；无法识别用诚实的宽泛类别，不能凭名称猜出电厂/泵站/火葬场等具体属性。

`custom=true` 仅表示原生 NameSystem 中有该名称，未必是玩家手工编辑。旧默认街名、通用资源名与有意命名的地标分开。facility_catalog.py 的 --street-label-defaults 是显式启用的候选规则，输出清单仍需结合玩家意图审查；不可默认覆盖所有以“路/街/巷”结尾的名字。

nearest-road 默认比较所有道路折线；若玩家要求入口所在道路或普通城市道路，使用入口关联/候选限制并记录。不可为了更好听暗中换成远路。不同单位同处一路，用“路名·公园（一）”“路名·公园（二）”等消歧；同时检查与保留名称是否冲突。

## Water and other buildings

水体结合岛屿、海湾、湖泊和城市文化命名，锚点必须位于真实水面，河湖独立命名不意味着水文独立。通用公共设施、商业地标与普通住宅可以按玩家设定采用道路、区划、文化主题或保留名单；不要强制套用中小学或公园规则。

## Name plan format

`apply_naming_plan.py` accepts a JSON object with source_sha256, optional setting, road_corridors, pois, stations, districts, transit and water_names. Dictionaries use stringified native IDs and new names. Each road corridor has map_group_id, name, edge_ids and optional district/reason. A new map group ID must not collide with existing groups. All unlisted entities remain unchanged. This applies reviewed decisions; it does not automatically infer a correct naming plan from a style profile.

Afterward compare every non-naming field, validate references, inspect labels, search, station order and navigation. Store provenance and user corrections in the HTML data notes so later work can resume from the final file.
