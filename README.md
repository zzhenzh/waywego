# WayWeGo｜一起出发

把目的地、天数和旅行偏好交给 Agent，拿到一份旅途中可以随时翻看的 **HTML 旅行手帖**，以及一份便于调整的 **行程 JSON**。

**不止规划路线，更懂你的每一站。**

[打开成都三天两晚示例](examples/chengdu.html) · [查看 Skill 入口](SKILL.md)

## WayWeGo 能做什么

- **按你的旅行方式安排行程。** 复用对话里的日期、同行人数、住宿、预算、兴趣和节奏，把每日路线、餐饮、购物、交通与活动安排串在一起。已确认的信息和待核事项会明确标示。
- **到了当地就能用。** 地点导航按目的地适配高德、NAVER Map 或 Google Maps。当地 App 用游客适用性核查结果筛选，名称直接链接到官网或官方下载页。
- **像翻一本手写旅行手帖。** 用已核实授权的当地景点实拍作为封面，搭配九章目录、Day 切换和手绘时间轴适合在手机上查阅。重要建议、时限和费用分别用暖黄、浅杏及鼠尾草绿笔刷标记。打包清单支持勾选、手绘删除线和进度保存，页脚会根据行程选一句英文祝福。
- **方便带走和修改。** HTML 正文及内嵌资源可离线阅读，也可通过浏览器打印或保存 PDF。需要调整时可以修改 JSON，再重新生成整份攻略。

## 三步上手

1. **下载通用版。** 在 GitHub 仓库点击 **Code → Download ZIP**，解压后将包含 `SKILL.md` 的文件夹改名为 `waywego`。请保留整套目录，模板、脚本和参考资料会随 Skill 一起使用。
2. **放进目标项目。** 按下表选择宿主，把整个 `waywego/` 放到对应目录。若已有同名 Skill，先核对版本和本地改动。
3. **打开目标项目并调用。** 在新会话中按下表调用。首次体验也可以直接用浏览器打开包内的 `examples/chengdu.html`。

| 宿主 | 安装后 `SKILL.md` 的位置（相对于目标项目） | 调用方式 |
|---|---|---|
| Codex | `.agents/skills/waywego/SKILL.md` | 输入 `$waywego`，或从技能选择器选取 |
| Claude Code | `.claude/skills/waywego/SKILL.md` | 输入 `/waywego` 后附上旅行需求 |
| Cursor | `.cursor/skills/waywego/SKILL.md` | 在 Agent 中输入 `/waywego`，或用自然语言指定 WayWeGo |

如果用终端安装 **Codex 项目版**，在目标项目根目录运行以下命令。把第一行替换成解压后的实际路径。

```sh
WAYWEGO_SOURCE="/absolute/path/to/waywego"
WAYWEGO_TARGET=".agents/skills/waywego"

if [ ! -f "$WAYWEGO_SOURCE/SKILL.md" ]; then
  echo "请把 WAYWEGO_SOURCE 指向解压后的 waywego 文件夹。"
elif [ -e "$WAYWEGO_TARGET" ] || [ -L "$WAYWEGO_TARGET" ]; then
  echo "目标项目已有 WayWeGo，请先核对现有版本。"
else
  mkdir -p ".agents/skills" && cp -R "$WAYWEGO_SOURCE" "$WAYWEGO_TARGET"
fi
```

### 第一次怎么问

> `$waywego` 帮我规划首尔 5 天 4 晚旅行。两个人，预算 8,000 元，喜欢购物和咖啡店，节奏轻松。帮我确认常用 App 的游客适用性，生成 HTML 攻略。

日期、酒店或航班已确定时，可以一起提供。也可以从简单的目的地和天数开始。

> 把现有攻略第 2 天改成轻松游，保留原住宿和预算上限，重新生成 HTML。

## 使用环境

生成器使用 **Python 3.9+ 标准库**。目的地研究与来源核验依赖宿主 Agent 的联网能力。拿到 JSON 后可离线渲染，成品的正文、行程切换和打包清单也可离线使用。地图、官网和来源链接需联网打开。清单进度按攻略 ID 保存于当前浏览器，打开本地文件时的保存行为取决于浏览器设置。

## 用示例验证安装

在解压后的 `waywego/` 文件夹中运行：

```sh
python3 scripts/validate_data.py examples/chengdu.json
python3 scripts/generate.py examples/chengdu.json /tmp/waywego-chengdu.html --cover examples/chengdu-cover.jpg
python3 -m unittest discover -s tests -v
```

用浏览器打开生成的 HTML。想自己改行程时，可另存一份 JSON，按[数据字段说明](references/data-schema.md)修改后重新渲染。需要替换已有输出时，可显式传入 `--overwrite`。

## 参考与鸣谢

- 宿主安装参考见 [Codex](https://developers.openai.com/codex/skills) · [Claude Code](https://code.claude.com/docs/en/skills) · [Cursor](https://cursor.com/docs/skills)。
- 安装说明参考了开源项目的快速上手组织方式。[travel-guide-generator](https://github.com/GMMG55/travel-guide-generator)
- 成都封面摄影由 Travel Coffee Book 提供，采用 CC0 1.0。[Anshun Bridge at night](https://commons.wikimedia.org/wiki/File:Anshun_Bridge_at_night.jpg)
