# CS2 原生存档与修复

## 容器和实体

`.cok` 是 ZIP；定位 `.SaveGameData`、`.SaveGameMetadata`、内部 `.cid`，不要假设归档前缀与磁盘名一致。数据入口以 int32 长度和头部开头，后接若干 `[uint32 原始长, uint32 压缩长, Zstd帧]`。零长帧合法。保留帧边界和未知头部；检查 ZIP CRC 和每帧实际解压长度。

已验证版本前三帧依次为类型表、系统名表、archetype 表；随后每个 archetype 一个实体帧，再后为系统帧。类型表决定序列化方式，不能按反射内存布局硬猜。实体的序列号是此前 archetype 行数总和加行偏移。插入/删除旧行会改变后续所有 ID。

`stype=1` 是无负载标签；非标签组件以 int32 字节长和负载串联。`2` 固定列，`34` 原生 strided-filter 固定列。动态 buffer 不能用总字节数除以实体数来解释。

关键特例：Game.Net.Curve 一行 48 字节（四个 float3），逆滤波 stride 是 **12**，不是 48。Transform、Node 通常 28；PrefabRef 为 4。用安装版 `PipelinePlugin.dll` 的 `unfilter_strided_data(src,dst,int64长度,int32 stride)`；回写时 filter 后再次 unfilter 比较。不要把有限但错位的浮点数当成正确坐标。

## 资源身份重建

`Game.Prefabs.PrefabRef` 指向 prefab 实体，实体的 `PrefabData` 再映射到注册表索引；三种 ID 不可混用。PrefabSystem 内保存普通及过时资源条目，过时索引为 -1、-2……。旧版本条目只有两段 UTF-8 type/name，新版本在其后多 16 字节 hash。按整个表精确边界验证版本。

损坏注册表可借健康旧档匹配 prefab 的组件集合与稳定字段内容。排除动态预算、Locked 等变化字段；只有已查明为实体引用的字段才规范化。例如本次对 SpawnableBuildingData、ServiceObjectData、NetLaneData、PlaceholderBuildingData 的首个序列化 Entity int32 归一化，十六进制文本对应去掉前 8 字符，不能去掉 8 字节。

先用两份健康档交叉验证指纹迁移，再用于坏档。唯一内容匹配、多个候选、序列对齐猜测必须分别记录。历史实验中序列对齐有 148 个身份错误，不能当确证；公交站与地下火车站这类相似建筑尤其需要尺寸、组件与外部引用核对。不要将一个坏系统帧直接替换成旧档同序号帧。

## 道路与轨道修复

先分类是压缩帧损坏、实体缺失、节点/道路不连、站台关联丢失、缓存路径无效，还是只有渲染断线。

跨存档实体 ID 不稳定。路网匹配至少联合 prefab身份、3D端点、Bezier控制点/切线、方向、邻接结构，区分平行单向道路及高架/地面；“附近有点”不证明应连接。旧档能确证与估算补绘必须标注不同来源。

原生新增实体宜追加；需要给旧行增加标签时可在原行边界拆分 archetype，保持旧行顺序与累计实体数。检查 Owner、Attached、SubObject、SubLane、ConnectedEdge、聚合道路、路径引用等关系；涉及缓存重建须查对应游戏版本序列化代码与 dirty/path state，不只画一条边。

公交路径链：线路 Waypoint → Connected/TransportStop → 站台及 Owner/Attached → RouteSegment 的 PathElement → 原生 lane Curve/PathNode。无 Connected 不一定缺站：旧档一直没有停靠属性的 waypoint 是途经点；有 VehicleTiming 等停靠证据却指向 -1、附近无原站台，才归为待修复。跨过待修复站直接拼线路会生成虚假公共交通可达性。

隧道连续性同时核验轨道拓扑、车道引用、相邻曲线端点及原生路径状态。用旧档恢复站台时，校验父轨道曲线匹配，迁移正确 prefab/Owner/Attached/TransportStop，清空临时车辆占用并按已验证规则重算路径。实体计数相同只证明实体存在，不证明运营正常。

## 名称回写

NameSystem 帧含外层长度、条目数、每条 int32 entity 与字符串。字符串前缀是 **UTF-16 code unit 数**，内容实际为 UTF-8；补充平面字符占 2 个 unit。负长度表示空值。用脚本的 read_name，不能以 UTF-8 字节数填前缀。

只改已有自定义名时核验实体已具备 Game.UI.CustomName 标签，所有其他实体帧/系统帧应字节相同。新增命名标签需按实体索引不变的方式改 archetype。另存新游戏包要更新内部资源 CID、metadata 对应链接与外部包 CID，保持原缩略图数据，不能仅复制外部 CID 冒充新包。

验收：源哈希未变、ZIP CRC、全帧、注册表覆盖、引用落点、坐标有限性及合理性、建筑/公共设施身份、路网方向和连通。最终能载入并持续模拟需游戏实际验证；用户不要开游戏时明确仅做离线验证。
