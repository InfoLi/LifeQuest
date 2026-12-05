# LifeQuest 工作进度与交接记录（PROGRESS）

> 最后更新时间：2026-12-06（+08:00）
> 当前代码状态：**v1.0.3（补签昨天的委托）；v1.0.1（1.0 修正：撤回打卡、节日撞期、记录导出）；v1.0.0（原著沉浸主线 + 艾恩葛朗特异闻支线 + 二刀流与彩蛋 + 现实节日/SAO 纪念日活动 + 百层终局与二周目 EX）已完成**。

---

## 补签 · v1.0.3（2026-12-06）

- 主人的需求：「昨天干了，但是我忘记签了」。确认的规则：**只能补昨天、次数不限、补签后重新结算昨天**（扣的 HP 退回，补齐算全清，连续天数接上；昨天如果已经重伤撤退，撤退不撤销）。完整规则见 [DESIGN.md](DESIGN.md) 3.1。
- 后端：[engine.py](../backend/app/game/engine.py) `backfill_check_in` / `_resettle_backfilled_day` / `_streak_before`；`check_in` 新增 `day` 参数（记录、节日加成、全清算在昨天，战斗进度和奖励发生在今天）；结算的扣血计算抽成 `_day_penalty`，复归试炼完成抽成 `_complete_revive`，原有结算逻辑不变。接口 `POST /api/goals/{id}/backfill`；`/api/state` 新增 `backfill`（昨天还能补签的委托），日历与当天详情标出补签记录。
- 数据库：`checkin` 表新增 `backfill` 列。[db.py](../backend/app/db.py) `upgrade_schema` 在启动时给旧数据库自动补列，无需手动迁移。
- 前端：主页「今日委托」上方的补签提示条（可关闭当天提示）、补签面板 [BackfillSheet.vue](../frontend/src/components/BackfillSheet.vue)（点一次变「确认补签」，再点才执行）、日历「补」字标记与昨天详情里的「补签这一天」按钮；全清卡片在补签时显示「昨日全清」。顺带修了日历当天详情里「全清」标签字色与底色太接近的问题。
- 测试：新增 [test_backfill.py](../backend/tests/test_backfill.py) 15 项（退血、全清、连续天数、复归试炼、每周抵消效果、周常周日补签、熟练度滑落、单日上限、各种不能补的情况、今天的撤回不受影响、旧库升级、接口），共 65 项通过。用无头浏览器按手机尺寸走了一遍完整流程，页面无报错。
- 安装包：`release/lifequest-1.0.3.tar.gz`。已部署 1.0.2 的服务器按部署说明第 9 节更新即可，数据保留。

---

## 部署准备 · v1.0.2（2026-12-05）

- 安装包：`scripts/make-release.sh` → `release/lifequest-1.0.2.tar.gz`（约 3.6 MB，内含已构建的前端，服务器无需 Node）+ `.sha256` + 给服务器 AI 助手的部署说明（源文件 `deploy/README-server.md`）。
- 部署方式：Docker（只绑定 127.0.0.1，内存上限 256 MB、CPU 1 核、日志轮转）+ Nginx 反向代理 + Let's Encrypt；Nginx 加了 `noindex` 和禁止爬虫的 robots.txt。
- 依赖版本全部固定（`backend/requirements.txt`），与测试通过的版本一致。
- 修复：服务器时间戳以 UTC 存储却没有标注时区，手机会按本地时间解读，导致「征战纪要」和日历当天详情的时间早 8 小时。现在输出统一带 `+00:00`。
- 修复：页面和 `/api/health` 支持 HEAD 请求（以前返回 405，影响在线监控和 `curl -I`）。
- 新增 `tests/test_deploy.py`（静态托管与缓存头、HEAD、缺密码拒绝启动、时间戳带时区），共 50 项测试通过。
- 已在本机用安装包从零安装验证：登录、建角色、打卡全清、五个标签页、刷新后保持登录、Service Worker、自动备份均正常，浏览器无报错。Docker 镜像本身没有在本机构建过（开发机没有 Docker），首次部署时由服务器端验证。

---

## 宣传视频（2026-12-05）

- 成片 [promo-60s.mp4](preview/video/promo-60s.mp4)（竖屏 59 秒，原创合成配乐 + App 自身音效），制作源文件与流程见 [preview/promo-src/](preview/promo-src/README.md)。
- 只展示功能与效果：打卡、领主、讨伐/全清、秘匣与五档稀有度、装备、现实奖励兑换、日历战报、章节功勋、音效。
- 画面录自 App 原样界面，含原作专名与像素人物；仅本地保存，未上传。

---

## 〇++、v1.0.1 修正（2026-12-05）

> 只改引擎与界面逻辑，**未修改任何剧情文案、楼层数据或素材**。

1. **撤回打卡会完整退回 1.0 新增的进度**
   - 以前撤回只退经验、柯尔、HP 等，异闻支线进度、节日活动进度、「清晨/深夜打卡次数」「星爆气流斩次数」不会退，反复「打卡→撤回」可以白刷支线奖励和隐藏功勋。
   - 现在每次打卡把这些进度记在 `player.stats["undo_log"]`（只保留当天，换日自动清空，无需改数据库表），撤回时原样退回。全清带来的支线进度跟着「当日全清」走：撤回任意一个日常导致全清取消，这部分进度也一起退回。
   - 与楼层规则一致：如果这一阶段已经点了「推进」或节日奖励已领取，撤回不再追回。
   - 代码：[engine.py](../backend/app/game/engine.py) `_undo_log` / `undo_check_in`，[sidequests.py](../backend/app/game/sidequests.py) `revert`，[festivals.py](../backend/app/game/festivals.py) `revert`，[easter_eggs.py](../backend/app/game/easter_eggs.py) `check_on_checkin` 返回所加计数。
2. **节日撞期时同时进行**
   - 以前同一天只认一个活动，导致 2025/2028 中秋、2029/2032 情人节、2025 儿童节整个活动都触发不了。
   - 现在撞期的活动同时生效：每次打卡同时计入各活动进度，各自领奖；加成按项取较高值（不叠加）。主页每个进行中的活动各显示一张卡片，角色页入口显示全部进行中活动。
   - 农历日期表延长到 **2040 年**（已用 lunardate 库核对，2025–2032 原有数据无误）。2041 年前需要再续表。
   - 接口：`/api/state` 的 player 新增 `festivals`（进行中活动列表，`festival` 仍为第一个以兼容）；`/api/festivals` 新增 `actives`。
3. **「导出全部记录（JSON）」**（原「导出存档备份」）
   - 导出文件新增：每次打卡（含备注）、每日结算结果、全部战况日志、秘匣记录、委托描述与期限。
   - 它是可读的完整记录，不是恢复文件；恢复存档仍用服务器每日数据库快照（见 README「备份与恢复」）。
4. **其它**：Service Worker 缓存升到 `lq-shell-v4`；前端版本号 1.0.1；根目录遗留的 `.tmp_p04g4/`（素材提取脚本）移至 `刀剑神域/素材库/_scripts/tmp_p04g4/`。
5. **校验**：后端 47 项测试通过（新增 [test_v101.py](../backend/tests/test_v101.py) 7 项）；无头浏览器在模拟日期 2028-10-03（国庆与中秋重叠）下验证两张活动卡、分别领奖、导出下载，无控制台错误。

---

## 〇+、v1.0.0 正式版：原著主线、异闻支线、彩蛋与现实节日（2026-12-04）

保留原版耐玩的百层数值节奏与核心习惯驱动本质，全面升级艾恩葛朗特沉浸内容与长期使用保障：

1. **百层终局 + 新艾恩葛朗特 EX 二周目 + 完整功勋链**
   - [engine.py](../backend/app/game/engine.py)：击破 100F「红玉宫终焉守卫」后不再落入通用第 101 层兜底，触发「浮游城解放」终局演出、颁发【艾恩葛朗特解放者】称号、2× 黄金圣遗匣与神话圣武【解放者圣盾剑】（UR），解锁终章编年史 `epilogue`；可留在红玉宫之巅继续修行，或随时调用 `POST /api/player/new-cycle` 开启二周目 EX（保留全部等级、武装、技能、称号、编年史与功勋）。
   - [achievements.py](../backend/app/game/achievements.py) & [achievements_copy.json](../backend/app/game/data/achievements_copy.json)：功勋总数扩充至 **67 项**，补全 22F / 35F / 50F / 74F / 75F / 100F 攻略功勋，并新增异闻支线、节日盛典、二刀流、星爆气流斩、彩蛋与二周目功勋。
2. **纯沉浸 SAO 原著主线升级（方案 A）**
   - 重写 23 个核心原著楼层（1F–8F 进击篇、10F、22F、25F、27F、35F、46F–48F、50F、55F、59F、61F、74F、75F、100F）共 **92 章**主线剧情，正文专注呈现艾恩葛朗特原著故事与人物互动，习惯感悟收束于章节底部的 `habit_line`；新增幕间 `dual_blades_awakening` 与终章 `epilogue`（总计 **404 章**）。
3. **艾恩葛朗特异闻录（10 条多阶段原著支线任务链）**
   - 新增 [sidequests.py](../backend/app/game/sidequests.py)、[sidequests.json](../backend/app/game/data/sidequests.json) 与前端 [SideQuests.vue](../frontend/src/views/SideQuests.vue)（`/sidequests`）。
   - 从 1F 起平滑解锁至 50F（秘药之森与韧炼之剑、情报鼠线人网、精灵战争序曲、风林火山披萨之约、月夜黑猫团、湖畔木屋与结衣之心、迷路森林与灵魂之花、琳达司白龙石英、圈内事件、S 级杂烩兔），每条 3 幕剧情，由现实委托自然推进，完结奖励专属原著传说名器/圣晶（附带典故铭文，在 [ItemCard.vue](../frontend/src/components/ItemCard.vue) 展示）与专属称号。
4. **粉丝向彩蛋与独特技能「二刀流」**
   - 新增 [easter_eggs.py](../backend/app/game/easter_eggs.py)：12 个隐藏彩蛋（5 连点品牌标题触发「登出键消失」红框警告、3 连点伙伴头像解锁角色私密吐槽、3 连点征战日数触发「LINK START!」、原著角色名/委托关键词彩蛋、深夜独行夜、十六连击预兆、SAO 纪念日、圣诞红鼻子驯鹿等），在 [Trophies.vue](../frontend/src/views/Trophies.vue) 新增「彩蛋」收集页。
   - **唯一技能「二刀流」**：满足 74F 或敏捷与剑技达标时觉醒，Boss 战会心一击有概率触发十六连击 **「星爆气流斩（Starburst Stream）」**（1.5× 伤害 + 专属霓虹剑光飘字 + [sfx.js](../frontend/src/sfx.js) `sfx.starburst()` 合成连斩音效）。
5. **现实节日 + SAO 纪念日小活动引擎**
   - 新增 [festivals.py](../backend/app/game/festivals.py)：内置公历与 2025–2032 农历日期表（零外部依赖），覆盖 **14 个年度活动**（元旦、春节、情人节、清明、五一、端午、六一、七夕、中秋、9/30 亚丝娜生日、国庆+10/7 桐人生日、万圣节、11/6–7 SAO 开服/通关纪念日、12/24–26 圣诞「红鼻子驯鹿 · 背叛者尼古拉斯」特别活动，奖励【还魂的圣晶石】）。
   - 活动期间在 [Home.vue](../frontend/src/views/Home.vue) 自动展示节日卡片与轻量加成，在 [Chronicle.vue](../frontend/src/views/Chronicle.vue) 和 [Character.vue](../frontend/src/views/Character.vue) 可随时查阅全年「艾恩葛朗特历法」。
6. **1.0 长期自用保障**
   - 新增 `GET /api/export` 与设置页「导出存档备份（JSON）」按钮；所有新状态兼容既有 SQLite 表结构，零迁移成本；Service Worker 升级至 `lq-shell-v3`。

---

## 〇、v0.5.0 性能与手感：图片瘦身、动效、音效（2026-12-04）

> 本轮只动引擎/表现层，**未修改任何剧情文案、楼层数据或素材画面**。

1. **图片瘦身（加载提速）**
   - 35 张实景图 `sprites/aincrad/scenes/*.png` → `*.webp`（质量 82）：**17.7 MB → 2.5 MB**，肉眼无差别；主页每次少下载约 500 KB。
   - PNG 原图未删除，移至 `刀剑神域/素材库/_originals/scenes/`（该目录不进 git / Docker）。
   - `assets.py`、`Bag.vue`、`Shop.vue` 中的实景路径已同步改为 `.webp`；已校验 1–100 层所有生成路径（913 条）全部存在。
   - **以后新增实景图**：照常把 PNG 放进 `frontend/public/sprites/aincrad/scenes/` 并在代码里引用 `.png`，然后在项目根目录运行 `python3 scripts/optimize-scenes.py`，会自动转 WebP、备份原图、改写引用。人物/野怪/道具小图保持 PNG（体积很小且需要像素精确）。
2. **动效（“丝滑”手感，参考开包小游戏的质感）**
   - 新增 [motion.js](../frontend/src/motion.js)：弹簧跟随器 `springs()` 与指针 3D 倾斜 `tilt()`（含空闲轻摆、跟随高光 `--gx/--gy`）。
   - [PackOpen.vue](../frontend/src/components/PackOpen.vue) 重写：秘匣随手指 3D 倾斜 + 高光；拖动封条时封条条带真实剥离、撕口火花、撕裂音与震动刻度；撕开后摇晃 → 白光炸开 → 卡牌从匣中升起；卡背按稀有度蓄力（SR 0.24s / SSR 0.8s / UR 1.25s：抖动、光环收拢、射线增亮、蓄力音），翻面带回弹，SSR/UR 闪白 + 震屏；正面跟随倾斜的高光，SR 以上叠加镭射彩光；已翻开的卡可轻点或左右甩出，下一张从牌堆升起；汇总页逐个弹出、最佳装备呼吸发光。
   - [PackArt.vue](../frontend/src/components/PackArt.vue)：撕裂条带、撕口火花、跟随倾斜的高光层（仅在父级设置 `--glare: 1` 时出现）。
   - 全局（[style.css](../frontend/src/style.css)）：按钮/胶囊/分段按钮统一“快按下、弹簧回弹”；页面区块进入时依次上浮（`.page > *`、`.stagger > *`）；进度条 0.9s 缓出；切页淡入淡出，滚动在旧页淡出后再归顶；支持系统“减少动态效果”。
   - [TabBar.vue](../frontend/src/components/TabBar.vue)：高亮胶囊在标签间弹性滑动，图标轻跳。
   - [Sheet.vue](../frontend/src/components/Sheet.vue)：iOS 式缓动；按住顶部下拉可关闭（快速下滑也可）。
   - [QuestRow.vue](../frontend/src/components/QuestRow.vue)：打卡**立即**盖章（不再等服务器返回，失败会自动复原）+ 金色光环 + 8 粒火花 + 对勾描边。
   - [CountUp.vue](../frontend/src/components/CountUp.vue)：主页柯尔、等级、HP、EXP、迷宫进度、领主 HP 数字滚动，增加时轻微放大。
   - [EffectLayer.vue](../frontend/src/components/EffectLayer.vue)：飘字弹出曲线优化；结算卡片依次切换（不再重叠）。
3. **音效与震动**
   - 新增 [sfx.js](../frontend/src/sfx.js)：全部用 Web Audio **实时合成**，没有任何音频文件。含：按键轻响、打卡（当天每多打一次卡音高上升一级）、撤销、柯尔、回血、受击/暴击、升级、全清、剑技、称号/编年史、战利品、领主现身、讨伐胜利、弹层开合、错误、佩戴、拆解、兑换，以及开包全套（拿起、撕封、炸开、发牌、翻面、蓄力、N/R/SR/SSR/UR 五档揭晓、汇总）。
   - 震动（`navigator.vibrate`）随音效触发，仅部分安卓机支持；iPhone 网页无此能力。
   - 设置：角色页 → 齿轮 → “音效与震动”（开关、音量、震动），即时生效，存于本机 `localStorage`（键 `lq_fx`）；开包界面右上角有静音按钮。
   - iOS 设为 ambient 音频：手机静音键打开时不出声，也不会打断正在播放的音乐。
4. **其它**：Service Worker 缓存版本升到 `lq-shell-v2`（更新后自动清理旧脚本缓存）。
5. **校验**：后端 34 项测试通过；无头浏览器全流程（打卡 → 开五档稀有度卡包 → 甩卡 → 设置面板下拉关闭）无控制台错误；演示录像（带声音）见 `docs/preview/video/motion-sfx.mp4`。

---

## 一、v0.4.2 中高层与百层通用像素素材接入（2026-12-04）

本批新增 **40 张**中高层与通用地形/野怪像素 PNG，前端静态资源总数增至 **98 张**（10 人物 + 13 领主 + 25 野怪 + 9 武器 + 6 道具/秘匣 + 35 实景），实测 1–100 层无空白楼层，素材覆盖率 **98 / 98（0 失效、0 闲置）**：

1. **16 张中高层原作剧情专属素材**
   - **3 位中高层守关领主**：35F 醉狂猿人（`floor-35-drunken-ape.png`）、46F 巨大蚂蚁（`floor-46-giant-ant.png`）、55F 白龙（`floor-55-white-dragon.png`）；其余暂无专属立绘的楼层取消无关 Boss 轮换，仅展示领主名与当前楼层实景。
   - **3 种中高层专属野怪**：55F 霜之骸骨、74F 蜥蜴人领主（<50%）→ 恶魔奴仆（≥50% 自动切换）。
   - **10 张中高层专属实景**：22F 钓鱼大湖、35F 迷路森林、46F 蚂蚁谷、55F 西边雪山 & 白龙纵穴、61F 塞尔穆布鲁克湖上都市、74F 砂岩圆柱回廊 & 蓝火头目房、75F 科力尼亚转移门广场 & 黑曜石回廊。
2. **24 张 12 主题百层通用实景与野怪**
   - 按 12 套地貌主题（林野、山崖关隘、港湾水道、湿地浅潭、熔谷炉房、寒地冰湖、岩洞竖井、高塔礼堂、书库档案、市集驿站、砂原竞技场、异象回廊）在 [assets.py](../backend/app/game/assets.py) 为 1–100 全部楼层配齐默认实景与对应原创野怪（藤甲兽、岩羽兽、潮壳兽、泥沼团、火石偶、冰壳虫、洞晶节虫、巡廊铠卫、纸页灵、拟态行囊、砂壳蜥、棱镜灵）；已有专属图的楼层优先使用专属图。
3. **主页动态切景与无立绘 Boss 适配**
   - [assets.py](../backend/app/game/assets.py)：`floor_scene()` 补齐主页实时场景联动——22F 探索 ≥50% 切换至钓鱼大湖，55F 进入白龙 Boss 战切换至白龙纵穴，74F 进入青眼恶魔 Boss 战切换至蓝火头目房。
   - [Home.vue](../frontend/src/views/Home.vue)：无专属 Boss 立绘的楼层在王座讨伐期仅展示红框实景横幅与领主名，不再错配低层 Boss 图。

---

## 二、v0.4.1 首批 58 张像素素材接入（2026-12-03）

已将 `frontend/public/sprites/aincrad/` 下的全部 **58 张像素素材**（10 人物 + 10 领主 + 10 野怪 + 9 武器 + 6 道具/秘匣 + 13 场景）100% 实装接入，覆盖率校验 `58 / 58`（0 失效、0 闲置）：

1. **后端统一素材映射（[assets.py](../backend/app/game/assets.py)）**
   - 集中管理 10 位人物立绘（含补齐的 `leone.png` 及剧情客串 `diavel.png`、`yui.png`、`silica.png`）、10 位守关领主立绘（1F–8F、74F、75F，其余楼层按篇章轮换兜底）、10 种楼层野怪（1F–8F，其余楼层轮换兜底）及 13 张实景背景图（楼层实景、章节特写与城镇场景）。
   - [story.py](../backend/app/game/story.py)：`avatar_for()` 统一委托给 `assets.character_sprite()`，雷欧 `leone.png` 自动生效；编年史每章新增 `scene`、`boss_sprite` 与关键剧情客串人物 `cameo`（1F 迪亚贝尔、22F 结衣、35F 西莉卡、48F 莉兹贝特、50F 艾基尔）。
   - [views.py](../backend/app/game/views.py) & [engine.py](../backend/app/game/engine.py)：`player_view()` 输出当前楼层 `scene`、探索期 `monster`、领主 `boss.sprite` 与佩装武器 `avatar.name`；领主现身/击破事件附带 `sprite`。
2. **武器、秘匣、柯尔与圣晶像素组件**
   - [PixelSprite.vue](../frontend/src/components/PixelSprite.vue)：支持通过 `:name` 优先匹配全部 9 把像素武器（韧炼之剑、阐释者、逐暗者、风花细剑、闪烁之光及大剑/太刀/长枪/剑盾通用武器），防具与饰品保持程序化 SVG 回退。
   - [PackArt.vue](../frontend/src/components/PackArt.vue)：秘匣封面接入 `golden-relic-coffer.png`（黄金/领主/全清秘匣）与 `black-iron-coffer.png`（黑铁/属性秘匣）。
   - [ItemCard.vue](../frontend/src/components/ItemCard.vue) & [ItemTile.vue](../frontend/src/components/ItemTile.vue)：装备卡与格子传递 `:name`，特殊圣晶词缀显示 `teleport-crystal.png`（转移结晶）与 `healing-crystal.png`（还魂圣晶）。
3. **主页实景、领主/野怪战况与弹窗演出**
   - [Home.vue](../frontend/src/views/Home.vue)：顶部货币与秘匣徽章接入 `col.png`、`black-iron-coffer.png` / `golden-relic-coffer.png`；英雄卡片新增 16:9 楼层实景战况横幅，展示当前楼层实景及现身领主（128×128）或探索期野怪像素立绘；复归试炼横幅接入 `healing-crystal.png`。
   - [EffectLayer.vue](../frontend/src/components/EffectLayer.vue)：领主现身弹窗展示 108px 像素 Boss 立绘，领主击破展示 `teleport-crystal.png`，新章节解锁展示 `corridor-crystal.png`。
   - [Character.vue](../frontend/src/views/Character.vue) & [ReportView.vue](../frontend/src/components/ReportView.vue)：佩装武器立绘全面接入 `:name`。
4. **编年史实景插画、商会与行囊锻冶视觉**
   - [Chronicle.vue](../frontend/src/views/Chronicle.vue)：阅读弹窗顶部呈现 16:9 章节实景横幅，王座门前节点叠加守关领主像素立绘，关键剧情章节展示客串角色卡片。
   - [Shop.vue](../frontend/src/views/Shop.vue)：顶栏新增 `agil-shop.png` 商会实景横幅，商品价格图标统一为 `col.png`。
   - [Bag.vue](../frontend/src/views/Bag.vue)：装备槽接入武器像素图标，开启批量拆解时展示「琳达司锻冶屋」实景横幅（`lindarth-smithy.png` + `lisbeth.png`）。

---

## 三、v0.4 完成的百层文案包与首批立绘接入（2026-12-03）

已将 `刀剑神域/素材库/atlas/` 交付的全套 18,419 字文案与 `frontend/public/sprites/aincrad/` 中的 6 张像素立绘完整接入应用（数据文件同步打包至 `backend/app/game/data/`，随 Docker 镜像一起构建）：

1. **100 层楼层、领主与通关称号全量上线**
   - 合并 `content_floors.py` 与 `level_copy.json` 为 [floors.json](../backend/app/game/data/floors.json)，由 [content.py](../backend/app/game/content.py) 统一加载 1–100 层（10 大篇章：`起始篇` → `苍穹篇`），同时修正了第 13 层地名（「卡尔德拉」）并将 `desc` 中的「打卡」统一为「达成委托」。
   - [rules.py](../backend/app/game/rules.py) 的 `boss_max_hp(floor)` 已同步为 `6000 + 80 × (floor - 1)`，与 100 层关卡表完全对齐。
   - [engine.py](../backend/app/game/engine.py) 在领主现身时播放每层专属 `boss_intro` 旁白，击破领主时播放专属 `boss_defeat` 旁白并授予 **100 个互不重复的楼层称号**（如 1F `【破晓者】`、2F `【熄灯人】`、3F `【断流者】` 等）。
2. **402 章攻略编年史 + 篇章筛选阅读器**
   - 接入 [level_chapters.json](../backend/app/game/data/level_chapters.json)（100 层 × 4 节点 `start / mid / gate / clear`，加序章与幕间共 **402 章**），由 [story.py](../backend/app/game/story.py) 驱动解锁与未读追踪。
   - [Chronicle.vue](../frontend/src/views/Chronicle.vue) 升级为「已解锁 + 10 篇章 + 幕间」筛选栏（默认展示已解锁与当前层待解锁节点，避免 400 章锁章刷屏），阅读弹窗附带每层第一人称习惯独白 `habit_line`。
3. **45 条随机伙伴台词（新增雷欧）+ 阿尔戈战报模板**
   - 接入 [companions.json](../backend/app/game/data/companions.json)：9 种实时状态（区分 `full` 与 `full_streak`）随机轮换 45 条前线台词，新增攻略组双手大剑使 **雷欧（`leone`）**。
   - 周报与月报接入阿尔戈 5 档 × 3 句随机开场白及 5 种战术附加情报行（主力剑技、防守破绽、全清日数、连清提醒、当前领主残血百分比）。
4. **49 条功勋旁白**
   - 接入 [achievements_copy.json](../backend/app/game/data/achievements_copy.json)（已修正 `redeem_1` 中 1 处「晶币」为「柯尔」）：[achievements.py](../backend/app/game/achievements.py) 达成日志与弹窗卡片（[EffectLayer.vue](../frontend/src/components/EffectLayer.vue)）、功勋列表（[Trophies.vue](../frontend/src/views/Trophies.vue)）均已展示专属达成旁白。
5. **6 张像素人物立绘接入前端（`image-rendering: pixelated`）**
   - [Home.vue](../frontend/src/views/Home.vue) 前线伙伴栏：接入 `asuna.png`、`klein.png`、`lisbeth.png`、`agil.png`、`argo.png`（雷欧自动回退为徽记）
   - [Chronicle.vue](../frontend/src/views/Chronicle.vue) 编年史顶栏：接入 `kirito.png`
   - [ReportView.vue](../frontend/src/components/ReportView.vue) 情报战报：接入 `argo.png`
   - [Shop.vue](../frontend/src/views/Shop.vue) 城镇商会：接入 `agil.png`

---

## 四、此前完成的基础工作（v0.3）

- **全站去引导语**：移除所有页面的教学提示与冗余解释句，界面克制成熟。
- **术语奇幻统一**：委托 / 委托板 / 战利品秘匣 / 柯尔（Col）/ 城镇商会 / 攻略功勋 / 拆解 / 六系职阶独立称呼。
- **工程清理**：[.gitignore](../.gitignore) 与 [.dockerignore](../.dockerignore) 已排除 `刀剑神域/` 与 `.tmp*`；[test_api.py](../backend/tests/test_api.py)、[test_engine.py](../backend/tests/test_engine.py)、[test_loot.py](../backend/tests/test_loot.py) 已同步更新。

---

## 五、后续可选扩展（v0.5 待定）

- **Boss 机制引擎扩展**：`level_plan.md` 附录 A 中标注需引擎扩展的 M5–M8、M10 机制（昼夜逆转、属性护盾、分裂再生、狂怒累积、滞留惩罚等）目前以文案展示，后续若需实装真实数值逻辑可扩展 `engine.py`。
- **其余楼层专属领主立绘**：目前 1–100 层实景与探索野怪已 100% 覆盖，专属 Boss 立绘已覆盖 1F–8F、35F、46F、55F、74F、75F（共 13 位）；后续若继续补绘其他层 Boss，仅需在 [assets.py](../backend/app/game/assets.py) 的 `BOSS_SPRITES` 增补映射即可。
- **对外合规处理**：如未来计划向他人公开发布，按 `level_plan.md` 附录 D 替换 8 层原作专名即可。
