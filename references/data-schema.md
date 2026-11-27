# 攻略 JSON v1

参考 [可运行样例](../examples/chengdu.json)。顶层键采用下表定义。文本是纯文本，可用换行补充细节。预算金额只使用数字或明确的 null。

| 键 | 值 |
|---|---|
| trip | 对象，必填 id、destination、region（ISO 两位代码）、theme、travelers。可填 roman_name、dates（无确定日历日期时的说明）、start_date、end_date、stay、cover_credit、assumptions（文本数组） |
| sources | 来源 ID 到 {title, url, checked_at} 的字典。日期为 YYYY-MM-DD |
| places | 地点 ID 到 {title, address, sources} 的字典。可选 local_name、city、region、gcj02（经度、纬度）、google_place_id。未核实地点使用 status: pending，渲染器只用地点名和城市提供标明待核实的搜索入口 |
| preparation, hotels, attractions, events, food, shopping, notes | 内容条目数组。无资料时用空数组，或以一条文本说明待核事项 |
| days | {title, summary, items, date?} 数组。日期连续且全部提供或全部省略 |
| budget | {currency, items, limit?, notes?, exchange?, exchange_date?, sources?} |
| apps | App 条目数组 |
| profile | 可选。device 为 iOS 或 Android。local_phone、local_card、local_id、international_card 为布尔值或 null |
| packing | {id, category, title} 数组。ID 必须唯一且稳定 |

基础条目使用 {title, text, place?, from?, mode?, route_url?, price_status?, sources?, links?}。地点引用指向 places 键。links 是显示名到 HTTPS URL 的字典。mode 支持 transit、walking、driving。route_url 仅接收已核实的 NAVER directions 网页分享链接，限定该起终点。source ID 引用 sources 字典的记录。

- 每日条目额外使用 start、end（24 小时 HH:MM，按当地时间递增且不重叠）。跨午夜按两个自然日拆分，首段可在 24:00 结束，次段从 00:00 开始。可用 event（从 0 起算的活动索引）绑定已确认且落在当天的活动。未确认活动应留在备选方案。
- 活动额外使用 status，接受 confirmed、historical、seasonal、cancelled、pending。confirmed 必须有来源与 date，可用 end_date。其他状态的日期或范围宜在 text 中说明。
- 预算条目使用 {category, title, status, amount, day?, sources?}。金额为全体同行者合计，day 从 1 开始。共享支出省略 day。分类、人均和每日金额自动计算。使用 pending + null 表示金额未知。
- 金额状态使用 verified、reference、estimate、pending。前两项必须引用可支撑该价格的来源。启用换汇说明时同时给出汇率日期和来源。
- App 条目继承基础条目，额外使用 category、availability（verified、pending、inactive）、requirements、alternative、priority（必备、推荐、按需使用），可选 notes、platforms、international_card。requirements 各项 true 表示相关场景必需，false 表示已证实无此要求，null 或缺失表示未知。verified 需链接名“官网”及证据。
- 省略不适用的可选值。仅填写旅行规划所需数据，避免在 JSON 记录证件号码、支付凭据、账号或 API 密钥。封面通过 CLI 的显式本地路径传入，JSON 保留署名。

## 九章节手帖字段

新字段均可选，旧 JSON 中的独立交通项需能匹配到唯一行程节点。独立景点、交通、费用预算区块已移除，原字段可继续用于行程规划和校验。

- `days[].route` 为按顺序排列的短地点或活动关键词数组。缺省时取当天节点的标题。节点用 `transport_text` 单独记录站点、换乘和耗时。必要费用与票务写到对应节点正文。
- `attractions` 按 `place` 自动匹配行程节点。已确认活动用节点上的 `event` 引用，候选活动用 `optional_events`（活动索引数组），展示时保留状态。添加活动时明确指定所属节点。
- `food[]` 可附 `area`、`dish`、`price` 和 `price_status`。餐厅地图使用 `place`。另加 `dishes[]`，每项为 `{title, price, price_status, sources?}`，为菜单标注币种、计价单位及核实状态。
- 旧版 `tips[]` 仍可读取，会作为注意事项补充提醒。新攻略将提醒放入相关准备事项、行程节点或注意事项。
- `useful_links[]` 为 `{title, source}`，其中 `source` 对应已核实的官方来源 ID。
- `trip.season` 和 `trip.preference` 可丰富页脚随机祝福。真实日期、已确认的行程活动和旅行主题参与生成。

- 准备事项或节点可用 `tag` 写单条重点。节点费用使用 `price`（带币种和单位）、`price_status` 和必要的来源；免费节点可标记 `free: true`。
- 酒店可提供 `name_en` 和成对的 `check_in` / `check_out`（YYYY-MM-DD）。官网入口使用经核实的 `官网` 或 `酒店官网` 键，第三方入口用 `预订平台`。入住日期未知时留空。
- 注意事项可用 `avoid` 表达经核实且需要避免的做法，`text` 写可执行建议。

## V7.0 封面与正文高亮

- `trip.cover_alt` 是实际画面的替代文本，`trip.cover_credit` 写作者、来源及许可，`trip.cover_source` 为 HTTPS 图片详情或许可证明。渲染时用 `--cover` 显式传入核实授权的本地图片。字段可选，兼容旧版数据。
- 在准备事项、行程节点及其他正文卡片的 `highlights` 数组中，按重要性写入 `{"phrase":"不少于 6 个月","kind":"important"}`。`phrase` 必须是原文中实际出现的短语，最多 48 字符。`field` 默认 `text`，行程中的交通短语可指定 `transport_text`。
- `primary` 用于推荐和实用结论，`important` 用于时限、政策和限制，`price` 用于价格或预算。重点标签可用 `tag_kind` 指定类型，默认暖黄。行程票价和餐厅价格延用原有价格性质，金额使用绿色。渲染器限制正文高亮数量并避免重叠。


## 交通归档

新攻略把详细路线写进实际发生日期的 `days[].items[].transport_text`，并用 `from` 和 `place` 关联已知起终点。旧的顶层 `transport` 可以省略。遗留条目仅在 `place`（以及已提供的 `from`、从 1 开始的 `day`）可以唯一匹配时合并；无法确认归属时，校验会指出待迁移条目。出行前准备仅记录证件、订单、支付、通信、电子设备、天气衣物及 App 等出发前准备。
