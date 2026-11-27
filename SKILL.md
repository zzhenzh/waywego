---
name: waywego
description: 规划全球旅行、生成或更新独立可交互的 HTML 旅行攻略，并判断目的地当地 App 对游客的实际可用性。适用于住宿、每日路线、美食购物、活动、交通、行前准备和预算需要协同规划的旅行请求。
---

# WayWeGo｜一起出发

不止规划路线，更懂你的每一站。

## 选择工作模式

- **规划**：直接交付可调整的行程。仅问当地 App 时聚焦使用资格、注册、支付和备选方案。
- **HTML**：研究后交付同目录的攻略 HTML 与可编辑 JSON。先读 [数据约定](references/data-schema.md)、[设计指南](references/design-guidelines.md) 和 [封面取图](references/cover-photo.md)。
- **更新**：从原 JSON 开始，保留攻略 ID 与已有清单项 ID。重算受改动影响的日期、路线、活动、酒店和预算，再生成完整文件。若只有 HTML，先找原 JSON，找不到再根据可见内容重建并说明。
- 安装、检查或维护本 Skill 时按 README 执行。

复用当前对话的目的地、日期或天数、人数与同行结构、已订酒店、出发及抵返枢纽、币种与预算、兴趣、节奏、交通、设备和支付限制。缺省可设 2 人和标准节奏。无日期按 Day 01 等相对日规划，指出日期相关信息待核。只有范围或目的地不清且无法合理推进时再询问。护照国籍、过境与停留条件影响具体入境判断时询问或提供条件化官方入口。将影响判断的假设写入攻略。

## 研究和规划

先读 [旅行规划](references/travel-planning.md)。根据任务读取对应专题：

- [住宿](references/hotel-recommendation.md)、[餐饮与购物](references/restaurant-recommendation.md)、[活动](references/local-events.md)。
- [地图与交通](references/destination-services.md)、[当地 App](references/local-app-ecosystem.md)、[行前准备](references/travel-preparation.md)。

使用宿主的联网工具核实具体地点、营业时间、价格、活动、服务资格、交通和入境。优先使用官网及运营方。为实际核实的声明记录来源、查阅日期和适用条件。仅有候选线索时保留待核状态；离线用可信已有资料、相对日期、合理估算及可执行备选。路线链接是导航入口，耗时和换乘需要独立核实。预算按同行总额统一币种，说明区间、共享支出和排除项。HTML 将景点、活动、交通和必要费用放进对应行程节点，接驳和散场返程也一律归入实际发生日。行前准备只收出发前可执行的证件与订单、支付、通信、设备、天气衣物及当地 App。按 [内容归类](references/travel-planning.md) 检查路线连续性及去重。按实际游玩区域补齐路线摘要、菜单估价、附近餐厅、关键提醒和已核实的官方实用链接。

## 生成和交付

每次新生成 HTML 时，自动按 [封面取图](references/cover-photo.md) 搜索主要目的地的真实代表景点照片。将核实授权的照片优化后保存在 JSON 同目录，填写准确的替代文本、来源及署名，再用 `--cover` 内嵌。更新同一目的地时复用仍适用且授权明确的封面。无法获取时直接使用内置原创插画。

撰写旅程正文时自动为确有用处的证件有效期、预约截止、交通限制、票价、预算等短语填写 `highlights`。从核实或明确标注待确认的原文选取，保留建议、限制、估算等原有语气。优先标记执行所需的条件，见 [数据约定](references/data-schema.md)。

在用户工作目录写 JSON。资源路径以实际加载的 Skill 目录为准。Python 3.9+ 标准库即可运行。

```sh
python3 "$SKILL_DIR/scripts/validate_data.py" trip.json
python3 "$SKILL_DIR/scripts/generate.py" trip.json trip.html --cover trip-cover.jpg
```

使用原创插画时省略 `--cover`。更新时明确指定 `--overwrite` 或使用新文件名。校验失败时按报错修正字段，数据缺失时保留待核说明。校验器检查格式和一致性，事实由研究阶段核实。查看桌面和窄屏页面、9 个目录锚点、日期切换、来源与地图、打印以及清单持久化。交付两个文件的链接，说明外部导航需联网，以及对出行有实际影响的假设或未核实事项。
