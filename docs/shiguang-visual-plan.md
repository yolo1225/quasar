# 拾光 · BigTask03 界面改版与答辩走查

## 一　先认出物品，再判断是否还需要联系

同学从图书馆出来，想在走去教室的几分钟里确认有没有人捡到那本蓝色小册子。列表先让他看清书名、封面、楼层和进展，打开详情再核对夹在书里的东西。这决定了哪里用深色字、哪里需要留白，也决定了哪些操作值得一直露在外面。

[打开交互样稿](./shiguang-layout.html)，在“试排设置”里看长标题、无封面、首屏骨架和刷新失败。也可以试用“我的评论”和“两人留言”。三个片段使用隔离样例和[手绘封面](./shiguang-sample-cover.svg)，刷新页面复原。试排工具和场景导航仅供走查。正式首页、地图、发布与接口按下文另行实现和验收。

### 复审结论

保留单列、真实照片、纸白底和文字状态。进入开发前优先改下列五处。P0 会造成误读、操作中断或权限问题，P1 影响信息层级和细节完成度。

| 优先级 | 先前方案的缺口 | 本轮修订与验收 |
| --- | --- | --- |
| P0 | 只写“保留旧内容”，没有说明旧数据属于哪次搜索 | 第三节把条件、列表、点位和页码一起提交。寻物切招领失败时仍能读出“上次的寻物结果”，重试成功后一起切换 |
| P0 | 地图选中行新增内边距，内容宽 560px 时图片会从 148px 跳到 96px | 选中线画到行外侧留白。切换前后标题换行、图片尺寸与焦点不变，地图标记按 ID 复用 |
| P0 | 仅防未知状态，类型异常仍可能被解释成招领。匹配开启位置却缺坐标时可能查到范围外 | 第 03、10 页分别补类型兜底、启用范围的提交校验和原查询摘要 |
| P0 | 样稿只展示成功列表，缺少首次失败、刷新失败、图片部分成功的差别 | 首屏和实物共用行结构，刷新不换节点。已取得 ID 的图片补传跳过新建与编辑。失败文案和恢复入口见第三节 |
| P1 | 只移除外框，Quasar 控件、数字、动效和浮层仍会各用一套表现 | 第三节明确按钮变体、焦点、等宽数字、短过渡和浮层作用域。样稿收起试排工具，避免设置比物品更醒目 |

### 先去掉五处模板感

| 现有页面里抢眼的细节 | 具体改法 | 保留下来的线索 |
| --- | --- | --- |
| 宽屏三列等高卡，按钮沉到底部，短内容下方空出一截 | 发现页改为居中的单列，正文区建议最大 848px。每条自然增高，行间只留一根浅线。地图打开时再扩展到 1248px | 沿用服务端顺序，不随机放大第一条，不用瀑布流改变阅读顺序 |
| “寻物”胶囊排在标题上方，状态却与类别挤成小字 | 标题与状态相邻，类型退到署名行。寻物用砖红字，招领用深绿字。地图点位单独保留不透明底 | 状态始终写全，完成项仍保留原图和全文入口 |
| 每条重复“查看详情”，作者、时间、类别、留言各占一行 | 标题和封面打开同一详情。地点与时间成组，类别、署名、留言和赞在末行自然折行 | 评分要求的发布人、发布时间、描述和图片在列表可见，点赞有独立热区 |
| 详情多张图均分，留言和候选各套白卡 | 详情用大图和一排小图，公开讨论按段落排，两人留言才左右分列。候选靠物品和匹配理由区分 | 图片能看原貌，公开和私下交流的范围清楚 |
| 大图标灰框、空字段占一行、成功失败都用短提示 | 没封面时缩小占位，缺正文时跳过空段。需处理的错误留在原处，短提示只确认已经完成的动作 | 区分无封面、图片加载失败、无权限和网络失败，分别给出下一步 |

### 一条线索的阅读顺序

以下文字是排版样例。窄屏允许状态换到标题下方，右边照片从标题一带开始，说明与署名可以使用整行。

```text
深蓝色《观星手册》    处理中                ┌─────────────┐
图书馆二楼北窗，靠楼梯的长桌                │  4∶3 封面   │
今天 12:40 发布   14:10 更新               └─────────────┘
扉页夹着一张天文社的活动票，书脊贴了白胶带。

寻物   其他   林同学                          2 条留言   赞 1
```

- **最先看到**　名称 16/24、字重 600，列表最多两行，详情完整换行。状态 14/20，独立于裁切区域。地点 14/20、字重 500，窄屏给地点独占一行，缺失写“地点未填写”。有实际距离再追加距离，保留数值 0。
- **再核对**　`create_time` 显示“发布”，`modify_time` 有实质时间差再显示“更新”。跨日补日期，跨年补年份，缺值不调用会产生当前时间的格式化逻辑。详情保留完整日期。两者都不能推断物品遗失或拾获的时间。
- **辨认细节**　说明 15/24，保留一至两行原话，旧记录无描述则跳过。封面来自 `src`，宽屏约 148×111，手机 96×72，缩略图按比例裁切，详情适配原比例。列表没有附图数组，无 `src` 用 72×54 或 64×48 的“暂无封面”。请求失败在原尺寸给“重试”，不让行突然缩短。详情用封面和附图去重后再判断是否无图。
- **最后看来源**　署名、类别、留言数、赞数用 13/20。保留真实 0，计数未返回不补 0。长昵称可换行。视觉减重用字重和位置控制，避免整行降低透明度。

## 二　逐页结构与操作

改造范围是 `/#/big-task03` 与 `/#/login-page`。下文现有组件位于 [bigTasks](../xhl_project/src/pages/bigTasks/)，标“建议新增”的组件尚待接入。基础约束沿用[产品设计规范](./frontend-design-direction.md)，评分依据为《移动应用开发基础综合作品评价标准》表 5，并与 [A 档路线图](../A档达成路线图.md) 分开核对。

### 01　首页导航和发现线索 · BigTask03.vue、ItemFeed03.vue

**首页三个同级子页为“发现线索、个人信息、我的评论”。** 在 `BigTask03.vue` 中用 `All / Info / Comments` 三个独立面板实现，`Mine` 继续作为单独的管理视图。桌面顶栏直接露出三个子页和“我的发布”。手机保留原来的“发现、我的发布、个人中心”底栏，在发现页的页名旁提供“我的评论”直达入口，在个人中心保留同一入口。导航选中项与当前内容面板分开维护，评论有独立标题、搜索、滚动和登录回跳，返回原入口。还应能从对方联系入口进入两人留言，避免把公开评论和双人历史混排。

- **首屏**　桌面导航 64px，手机上下栏各 56px，底部另计安全区。搜索与唯一的实心“发布线索”同排，下一行左侧为带短下划线的“寻物 / 招领”，右侧为“筛选（数量） / 地图”。窄屏把发布移至页名右侧，48px 搜索框占满下一行。顶栏保留智能找物和登录或通知、账号入口，拥挤时缩减装饰和重复标题。
- **检索**　每次请求只查一种类型，默认寻物。明确提示“丢了东西？也可以看看招领”，点击直接切换并保留关键词。关键词防抖 300ms，输入法选词时暂停，变更条件归第一页。结果摘要写“本页 8 条招领线索”，沿用请求 21 条展示 20 条的翻页逻辑。空状态内的“发布线索”可接替工具栏按钮，避免出现两处主按钮。
- **卡片入口**　建议新增 `ItemCard`。每条用 `article`，内含标题按钮、状态、地点与时间、封面、描述和页脚。标题与封面分设按钮，后者读出“查看〔物品名〕的详情”，加载失败后只重试图片。点赞、定位、更多各自独立，禁止整行点击吞掉内部操作。按 ID 控制忙碌，关闭详情回到原触发器，记录消失时回到相邻标题或列表标题。

### 02　筛选、地图与定位 · ItemFeed03.vue、ItemMap03.vue

- **筛选**　桌面 480px 面板，手机底部面板。先状态和类别，再按需展开附近位置与半径。当前输入直接触发列表查询，建议面板改用条件副本，“查看结果”一次应用，取消保留先前结果。“清空筛选”恢复当前类型的完整列表。附近默认 5km，支持 0.1–50km，明确排除无坐标线索。路线图所列“发布时间筛选”尚需公开与个人列表接口按 `create_time` 在分页前过滤，手机和桌面同用。接口就绪前不摆空控件。
- **联动**　内容区至少 944px 时展开为列表 ≥560px、间隔 24px、地图 360–440px。窄屏切换视图，保留分页和“返回列表”。标注“本页有坐标的线索”，无点位时说明仍可看列表。只维护一组 `items`、一个 `selectedId`。现有 `@select="inspect"` 会直接弹出详情，建议改为先选中，点位加轮廓，对应行左侧出现短竖线，地图下方浮出同一物品的名称、地点、进展和详情入口。列表“在地图查看”反向选点，普通标题点击仍直接打开详情。
- **动态反馈**　用户主动选择时，摘要 160ms 内从下方 4px 淡入。用 `Map<id, {marker, button}>` 按差异增删点位；选中只改前后两个按钮的样式和 `aria-pressed`，避免当前 `render() → clearMarkers()` 销毁键盘焦点。快速切换只保留最终 ID，翻页后移除失效选中。刷新不重置视野，减弱动效时关闭自动平移和位移。点位读出“招领，深蓝色观星手册，处理中”，同一线索可以经列表操作。
- **定位失败**　将地图加载错误和定位错误拆开。目前二者共用 `error`，拒绝授权会连地图一起隐藏。定位失败只在按钮旁提示“未获取到位置，请在地图上选点或填写地点”。底图失败才显示“重试地图”，保留列表、地点文字和手填坐标。只在明确操作后定位。经纬度成对，继续由 `mapUtils.js` 处理坐标转换。

### 03　我的发布与处理进度 · ItemFeed03.vue 的 Mine 视图

同一张线索行保留搜索、类型、进度和地点。署名位置可写“我发布的”，右侧常驻“编辑”和“更改状态”，删除进更多菜单。空白时直接引导首次发布。公开与个人列表独立保存条件、页码和滚动位置。

| 数据 | 寻物 | 招领 | 视觉处理 |
| --- | --- | --- | --- |
| `status=0` | 未处理 | 未处理 | 中性正文，保留可留言指引 |
| `status=1` | 处理中 | 处理中 | 深绿短字，加字重 |
| `status=2` | 已找回 | 已认领 | 成功色与文字，结束项不压灰整行，仍能查阅、留言 |
| 缺失或未知 | 状态待确认 | 状态待确认 | 提供刷新，禁止当成 0 |

在 [itemTypes.js](../xhl_project/src/pages/bigTasks/itemTypes.js) 补同一套映射，供列表、详情、候选和地图复用。严格匹配数值 `type` 的 0 和 1，其余显示“类型待确认”，不用招领色。异常类型遇到 `status === 2` 只写“已解决”，不推断谁取走物品。用上表替换 `status || 0`，缺值不经 `Number(null)` 转换。筛选中的“已解决”汇总两种结果。编辑不重置进展，服务器确认后同步详情、两个列表和点位。筛选使记录移出时说明原因。身份与归属由后端复核。隐藏、举报、留言、点赞和匹配反馈都不能改变进展。

### 04　详情、图片与公开留言 · 建议从 ItemFeed03.vue 拆出 ItemDetail、ImageGallery

**详情**　桌面正文上限 760px，手机全屏，保留关闭和返回。标题下写类型与状态，再放一张完整主图和可滚动缩略图，往下是地点、时间和描述。确实无图时直接接地点。地图按需展开。长标题随正文滚动，吸顶区只保留短页名和关闭。放大后可查看“第 2 张，共 4 张”，提供上张、下张、关闭和键盘操作，关闭回到原缩略图。作者管理与访客举报分开。由评论、通知、地图、候选进入时保留来源记录和焦点。

**公开留言**　区块标题旁写明“线索下的留言所有人可见”。用头像、昵称和时间起行，图文按段落排，末尾提供本人删除或他人举报。登录后“写留言”定位至输入框，访客登录后回到这里。文字最多 1000 字，最多 3 张图，至少一项有内容。输入法回车不发送。可见时仅保持当前线索的实时订阅，断线保留旧内容与刷新入口。读旧记录时提示新留言，不拉走滚动位置。找不到目标留言时说明“已打开线索，当前页暂时无法定位这条留言”。

**恢复**　提交后已取得留言 ID 就只补传剩余图片。正文失败保留草稿，结果不明提示核对。收到删除、隐藏或无权限响应时收起旧正文和图片，按返回内容显示可用的联系或返回入口。

### 05　发布与编辑 · ItemEditor03.vue

- 640px 内单列，按物品、照片、地点和交接说明分组。首行简短切换寻物或招领，沿用进入时的类型。名称和描述去首尾空白后必填，上限分别为 100 和 1000 字。类别放在名称之后，补充正文可展开，最多 10000 字。地点最多 200 字。标题用“发布线索”或“编辑线索”。提交前明确说明地点和图片将公开，参与匹配时，标题、描述和符合条件的封面可能发送给配置的视觉服务。提示遮挡证件和敏感细节。
- 招领时在描述下给具体句式，如“可到图书馆一楼服务台领取，联系人是值班的林同学，请先在线索下留言核对”。用实际可用的公开地点、称呼与联系方式，由本人填写并确认。地点字段仍供地图检索。缺少交接信息时提示补充，不虚构校方代管，不要求公开手机号、宿舍号或证件号。
- 封面单列，附图最多 5 张，已保存和待上传合计。待传图标“取消上传”，已关联图标“从线索移除”，立即删除前说明取消编辑无法恢复。共用格式为 JPEG、PNG、WebP、GIF，每张 ≤5 MiB。先验证并处理封面，再建线索，最后关联附图。已取 ID 且明确失败时显示“线索已保存，还有 2 张图片未上传”，原按钮变为“重试剩余图片”，跳过重新保存。超时先核对记录。
- 底部仅保留“取消”和“发布线索 / 保存修改”，避开软键盘。脏表单返回先确认，默认“继续编辑”。发布成功后提供“用这条线索找找看”，把类型、描述带进匹配草稿，用户确认图片与使用范围后再发送。现有匹配接收上传文件，已存图片需重新选择或补充受权复用能力。

### 06　登录、注册和退出 · LoginPage03.vue

表单上限 400px，顶部“返回拾光”。从发布进入时用一行“登录后继续发布这条线索”。只显示邮箱和密码，注册展开确认密码与昵称。先在字段下检查邮箱、密码至少 6 位、两次密码一致、昵称 2–30 字，首个错误获焦，不通过不提交。提交时保留按钮宽度。注册成功回登录，取到本人资料后回站内来源，写操作由用户再次确认。刷新恢复会话，退出清空私人视图、订阅和待传文件。密码安全单独验证，见第四节。

### 07　个人信息与主题 · MyInfo03.vue、BigTask03.vue

头像与昵称左对齐，邮箱和“发布 / 留言”真实统计作小字，长用户编号放到按需展开的账号信息。“更换头像”紧邻头像，“保存资料”紧邻昵称，分别反馈，上传失败保留原头像，头像更新也不能冲掉正在编辑的昵称。游客只见去登录引导。主题设置在账号区，桌面账号菜单和手机个人中心提供快捷切换，退出放在末尾。

### 08　我的评论 · 建议新增 MyComments03.vue

**独立首页子页。** 以“我的评论”为标题，提示“你在线索下公开发表的留言”。搜索框固定在结果上方。每条先显示本人留言原文或图片，再写“在《深蓝色观星手册》下 · 发布时间”。点标题回所属线索，删除留在本页，弹窗点出所属物品与后果，默认聚焦取消。删除成功刷新本页、详情和统计，删空当页回退一页，失败保留记录。

现状 `MyInfo03.vue` 仅调用一次 `GET /comments/mine/`，默认 20 条。[后端](../fastApiUserTest/sql_app/item_router.py)已有 `skip/limit`，建议加 `keyword`，按本人身份和可见性限定后过滤正文，再按时间和 ID 排序分页。无词可遍历本人全部可见评论。区分“还没有发表过评论”“没找到含这个词的评论”“暂时无法加载评论”。验收时让目标评论落在第 21 条以后。

### 09　两人留言列表与对话 · 建议新增 ConversationList03.vue、Conversation03.vue

**目前缺少双人会话数据和历史接口。** 在个人中心给“与同学的留言”独立入口，在线索详情给“联系发布人”。桌面左列按对方分组，右列看当前对话，手机先列表再全屏对话。会话行显示对方头像、姓名、最后一句或“[图片]”及时间。同一对用户跨物品保持一组，在消息中标注所关联的线索。

- 对话标题写对方昵称，交代可见范围。本人靠右、对方靠左，每条有头像、昵称、发布时间和图片或正文，文本始终左对齐。消息最大宽度约 76%，本人用浅绿底、对方用纸白，小圆角，避免每条都用粗边框和尖尾。保留发送者文字，读屏和窄屏不靠方向猜身份。
- 底部多行输入框和选图按钮，发送后可继续追加。加载更早历史保留阅读位置。图片可预览，失败保留草稿，结果不明先核对。进入别的会话后不能串入上一人的信息或图片。
- **建议接口**　首次联系调用 `POST /conversations`，只提交 `item_id`，由线索归属确定另一方。服务端按两人组合查找或创建会话，返回会话 ID。`GET /conversations` 返回本人的会话摘要。`GET /conversations/{id}/messages` 分页读历史。`POST /conversations/{id}/messages` 追加图文，发送人取登录身份。每次读取、写入及图片访问均校验参与关系。复用公开留言的排版和文件校验，私人消息与附件单独授权存取，不进入公开评论流。用甲乙互发、刷新续写、丙无权读取三步验证。

### 10　智能找物 · BigTask03.vue，建议提取 MatchForm、MatchCard

**输入**　保留“我丢失了物品 / 我捡到了物品”。先写物品细节，描述必填、最多 2000 字。图片最多 3 张，可选位置与半径。提交前明确说明查询描述、所选照片，以及符合图像比对条件的候选标题、描述和封面可能发往已配置的视觉匹配服务，提醒遮挡敏感信息。覆盖主动查找和发布后继续查找两条路径。规则可用时也要如实说明图像是否参与。

**范围**　修正 `runMatch()` 中勾选位置却缺少坐标仍会提交的分支。启用时先拒绝空串、缺值及非有限数，纬度 −90～90、经度 −180～180，0 有效。界面与附近筛选统一为 0.1–50 km，默认 5 km。匹配接口本身允许大于 0 且不超过 50 km。错误定位到首个问题字段，明确关闭位置后才能移除范围。修改条件失败时，旧候选仍标明原查询与半径。

**结果**　收起表单，保留查询摘要、实际引擎、`notice` 与“修改查询”。使用与发现页相同的物品标题、照片、地点和进度。下一行写后端返回的具体理由，排序分和细横条在旁，显示“匹配度 72 分”而非“72% 确认同一件”。按需展开全部理由与实际分项。无彩色奖牌，无臆造的视觉相似度。低分也按服务端顺序展示。

**数据与操作**　[匹配服务](../fastApiUserTest/sql_app/matching.py)以文本、更新时间和实际参与的类别、距离、图像分项计分。相反类型且未处理或处理中才有资格，最多 20 条。只有该候选的 `components` 存在 `image` 键时才标“已比较图片”，0 分也有效。`rules` 显示基础规则，`hybrid` 显示图文增强。无候选提供修改描述或扩大范围，失败保留查询。“可能匹配 / 不匹配 / 不相关”支持修改和撤回，用会话与候选 ID 核对回执。查看详情后回到原条目，反馈不自动结案，也不承诺改变排序。

### 11　通知、举报和确认弹层 · Notifications03.vue、ReportDialog03.vue

- 通知桌面右侧 480px，手机全屏。物品名、发生了什么、时间、未读文字组成一行或两行，未读数未返回时不造红点。标记已读后按服务端回执刷新。目标失效时移除旧摘要和跳转，保留已读操作。关闭详情回到原通知位置。
- 举报从线索或留言的更多菜单进入。先明确对象，再选择原因和选填说明。提交失败留在原处，重复提交与限流分别解释。收到受理编号后才提示成功。普通用户看不到审核备注。
- 危险确认写清对象、影响和是否可恢复。删除线索要写明连同留言删除，默认取消。删除、隐藏和标为已找回用不同动词。

### 12　内容管理与匹配评测 · Admin03.vue

管理区仅有权限账号进入。待处理列表突出举报对象、原因和内容摘要，编号缩小。点“隐藏并结案 / 驳回 / 标为误报”就地展开理由与确认，处理记录保留恢复入口。内容是否隐藏和物品是否认领分别呈现。评测区用紧凑表格，手机按一次运行纵向排。版本、样本量、规则/图文次数与降级比例在前，P@K、Recall@K、MRR 和中位耗时用等宽数字。注明固定样例范围，不把评测分当作找回率。

## 三　Vue 3 + Quasar 2 落地方法

在 [big-task03.scss](../xhl_project/src/css/big-task03.scss) 替换现有网格与卡片规则。沿用 [theme.js](../xhl_project/src/pages/bigTasks/theme.js) 的 `shiguang-theme`、`html[data-sg-preference]` 和 `.sg-theme`。以下为组件接入片段，需与模板同步修改。

### 3.1　控件只保留完成任务需要的反馈

[ItemFeed03.vue](../xhl_project/src/pages/bigTasks/ItemFeed03.vue) 保留现有 `type`、`keyword`、`ITEM_OPTIONS` 与 `openNew`。搜索和发布同组，类型切换占下一行。替换原实心分段按钮。主操作用 `unelevated`，次操作用 `flat`，两者显式关闭水波纹。项目安装的 Quasar 2.31.0 将普通按钮阴影画在 `::before` 上，仅清除按钮外层阴影仍会保留按压阴影。

```vue
<template>
  <div class="sg-tools">
    <q-input v-model="keyword" class="sg-search" outlined clearable type="search"
             label="搜索物品、地点或描述" />
    <q-btn class="sg-action sg-publish" unelevated no-caps :ripple="false"
           label="发布线索" @click="openNew" />
    <div class="sg-kinds" role="group" aria-label="线索类型">
      <q-btn v-for="option in ITEM_OPTIONS" :key="option.value"
             class="sg-action sg-kind" flat no-caps :ripple="false"
             :aria-pressed="type === option.value" :label="option.label"
             @click="type = option.value" />
    </div>
  </div>
</template>
```

- **筛选、地图和点赞**　复用文字按钮样式。点赞沿用 `:loading="busyIds.has(item.id)"`，保留原按钮宽度和上下文可读名。辅助操作不能因其他行在保存而禁用。清空图标和密码显隐按钮也要检查热区。
- **表单与弹层**　搜索框保留一圈可辨的描边，字段标签常驻或浮动，错误文字与输入关联。表单分组用 24px 间距，组内 16px。线索根节点从 `q-card` 换成语义化 `article`，操作收在 `footer`。发布弹层保留一个扁平 Quasar 表面，不在段落与区块中重复套卡片。菜单和选择器分别挂 `class="sg-theme sg-menu"` 和 `popup-content-class="sg-theme sg-menu"`。短通知也要带独立主题根，逐条配置，禁止改全局默认值。拾光范围内的 QBtn 按实际用途指定 `flat / unelevated / outline`，补 `no-caps` 与 `:ripple="false"`。焦点环由本页自己的 `:focus-visible` 样式替代默认的半透明焦点遮罩。移除线索区 `text-grey-*`、`bg-grey-3` 和空态虚线框。
- **数字**　在主题根的 `font` 简写之后设置 `font-variant-numeric: tabular-nums`。表单、表格和消息时间遇到子元素 `font` 重置时显式继承。时间用两位时分，分页与计数预留数字宽，评测表数字列右对齐。核对 11:11 与 20:08、9 与 10 条、0 km 与缺失距离。字体不支持等宽数字时仅数值段回退本机等宽字体。

### 3.2　线索行与骨架共用几何结构

`ItemFeed03.vue → .sg-feed → .sg-results → .sg-results-list → .sg-results-grid → ItemCard`。地图与 `.sg-results-list` 同级。普通模式 `.sg-feed` 最大 848px，地图模式同时给外层加 `.is-map`、结果区加 `.sg-results--map`。移除原 768/1280px 强制分列及 992px 地图规则。窄屏地图只切走条目，结果摘要、分页、错误与“返回列表”留在可见位置。

```text
article.sg-clue                         ← 以 item.id 为 key，选中加 sg-selected
  .sg-clue-body                         ← 明确没有 src 才加 is-coverless
    .sg-clue-head
      .sg-clue-copy
        .sg-clue-title
          h2.sg-clue-name > button > span
          span.sg-clue-status
        .sg-place
        .sg-time
      button.sg-clue-visual > img       ← 无封面换 span，失败原位重试
    p.sg-summary                        ← 空描述省略
    footer.sg-clue-foot
```

```scss
// 原浅色根补 --sg-success: #16613f，dark-theme 补 --sg-success: #94e2ae。
.sg-theme {
  font-variant-numeric: tabular-nums;
  --sg-ease: cubic-bezier(.16, 1, .3, 1);
  --sg-motion-popover: 160ms;
  :is(input, textarea, select, button, time, .sg-numeric) { font-variant-numeric: inherit; }
  .sg-numeric { min-inline-size: 2ch; text-align: end; }
  .sg-tools { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 16px; }
  .sg-search { flex: 1 1 16rem; min-inline-size: 0; }
  .sg-search .q-field__control { min-height: 48px; height: auto; }
  .sg-action {
    min-inline-size: 44px;
    min-block-size: 44px;
    text-transform: none;
    transition: background-color var(--sg-motion-control) var(--sg-ease);
    > .q-focus-helper { display: none; }
    &:focus-visible { outline: 2px solid var(--sg-primary); outline-offset: 2px; }
    @media (hover: hover) {
      &:hover:not(:disabled) { text-decoration: underline; text-underline-offset: 4px; }
    }
    &:active:not(:disabled) { background-color: var(--sg-primary-soft); color: var(--sg-on-primary-soft); }
  }
  .sg-publish { background-color: var(--sg-primary); color: var(--sg-on-primary); }
  .sg-kinds { flex-basis: 100%; display: flex; flex-wrap: wrap; gap: 24px; }
  .sg-kind { padding: 0; border-radius: 0; color: var(--sg-muted); border-bottom: 2px solid transparent; }
  .sg-kind[aria-pressed='true'] { border-color: currentColor; color: var(--sg-primary); font-weight: 600; }
  .sg-feed { container: feed / inline-size; max-width: 848px; margin-inline: auto; }
  .sg-feed.is-map { max-width: 1248px; }
  .sg-results-grid { display: block; }
  .sg-results--map .sg-results-grid { display: none; }
  .sg-clue { position: relative; container: clue / inline-size; padding-block: 16px 8px; }
  .sg-clue + .sg-clue { border-block-start: 1px solid var(--sg-line); }
  .sg-clue.sg-selected::before {
    content: ''; position: absolute; inset-inline-start: -10px; inset-block-start: 24px;
    width: 3px; height: 24px; background: var(--sg-primary); pointer-events: none;
  }
  .sg-clue-body { --photo: 96px; }
  .sg-clue-body.is-coverless { --photo: 64px; }
  .sg-clue-head {
    display: grid; grid-template-columns: minmax(0, 1fr) var(--photo);
    column-gap: 12px; align-items: start;
  }
  .sg-clue-visual {
    display: grid; position: relative; place-items: center; width: 100%; aspect-ratio: 4 / 3;
    margin-block-start: 8px; border: 0; padding: 0; border-radius: var(--sg-radius-media);
    background: var(--sg-surface-muted); color: var(--sg-muted); font-size: .75rem;
  }
  .sg-clue-visual img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; border-radius: inherit; }
  .sg-clue-title, .sg-clue-foot { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; }
  .sg-clue-name { min-width: 0; margin: 0; font-size: 1rem; line-height: 1.5; font-weight: 600; }
  .sg-clue-name button {
    display: block; max-width: 100%; min-width: 44px; min-height: 44px; padding: 0;
    border: 0; background: none; color: inherit; font: inherit; font-variant-numeric: inherit; text-align: start; cursor: pointer;
  }
  .sg-clue-name span, .sg-summary {
    display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2;
    overflow: hidden; overflow-wrap: anywhere; white-space: pre-wrap;
  }
  .sg-place, .sg-clue-status { font-size: .875rem; line-height: 1.43; font-weight: 500; }
  .sg-clue-status.is-processing { color: var(--sg-primary); font-weight: 600; }
  .sg-clue-status.is-resolved { color: var(--sg-success); }
  .sg-time, .sg-clue-foot { font-size: .8125rem; line-height: 1.54; color: var(--sg-muted); }
  .sg-time, .sg-clue-foot { margin-block-start: 4px; }
  .sg-clue-foot { min-height: 44px; grid-column: 1 / -1; }
  .sg-clue-foot .sg-type { background: transparent; border-radius: 0; padding: 0; }
  .sg-summary { margin: 8px 0 0; font-size: .9375rem; line-height: 1.6; }
  .sg-bone { display: block; height: 1em; max-width: 100%; border-radius: 4px; background: var(--sg-line); }
  @container clue (width < 300px) {
    .sg-clue-head { grid-template-columns: minmax(0, 1fr); }
    .sg-clue-visual { width: min(100%, var(--photo)); }
  }
  @container clue (min-width: 560px) {
    .sg-clue-body { --photo: 148px; display: grid; grid-template-columns: minmax(0, 1fr) var(--photo); column-gap: 24px; }
    .sg-clue-body.is-coverless { --photo: 72px; }
    .sg-clue-head { display: contents; }
    .sg-clue-visual { grid-column: 2; grid-row: 1 / 3; align-self: start; }
  }
  @container feed (min-width: 944px) {
    .sg-results--map { display: grid; grid-template-columns: minmax(560px, 1fr) clamp(360px, 36cqi, 440px); gap: 24px; }
    .sg-results--map .sg-results-grid { display: block; }
  }
}
@media (prefers-reduced-motion: reduce) {
  .sg-theme { --sg-motion-control: 0ms; --sg-motion-popover: 0ms; }
  .sg-theme .sg-action, .sg-theme .sg-map-summary { transition: none; animation: none; }
}
```

**首屏占位**　在同一个 `ItemCard` 里切换内容槽。骨架根加 `aria-hidden="true"` 和 `inert`，不创建可聚焦按钮、不请求图片。用静态短条落在标题 44px、地点 20px、时间 20px、摘要 24px 和页脚 44px 的同一行盒内，照片保留同一宽高比。未知有无封面时用标准图槽。宽度以容器为准，图槽在 560px 起变大。200% 文字下允许行盒长高。只比较相同内容形态的几何尺寸，不预估每条真实描述的行数，也不把成品锁成等高卡片。

**动效**　控件 120ms，手动选点的摘要 160ms 内最多移动 4px，面板 200ms 内最多 8px。浮层进出只改透明度与位移，反向操作直接接管当前进度，关闭时立即停止拦截点击和焦点。筛选、翻页、重试不重放入场。沿用原减弱动效媒体查询，另在地图控制逻辑中禁用自动平移。主题切换不重新挂载内容。

### 3.3　刷新时保留哪一批数据

[ItemFeed03.vue](../xhl_project/src/pages/bigTasks/ItemFeed03.vue) 现有 `sequence` 能拦截过期响应，但摘要使用正在编辑的 `type`，分页使用请求中的 `page`。把筛选输入与最后一次成功结果分开。下面的 `query` 是已校验的普通对象，含 `type、keyword、page、status、category、latitude、longitude、radius_km`。只保存在当前视图内存。替换现有 `load` 中更新列表的部分，保留身份与位置校验。

```js
const shown = ref(null)
async function fetchPage(query) {
  const request = ++sequence
  const { type, keyword, page, ...filters } = query
  loading.value = true
  failure.value = ''
  try {
    const read = props.mine ? apiGetMyItems : apiGetAllItems
    const rows = await read(type, keyword, { ...filters, skip: (page - 1) * 20, limit: 21 })
    if (request !== sequence) return
    const items = rows.slice(0, 20)
    shown.value = { query: { ...query }, items, hasNext: rows.length > 20 }
    if (!items.some(row => row.id === selectedId.value)) selectedId.value = null
  } catch (error) {
    if (request !== sequence) return
    if ([401, 403, 404].includes(error.response?.status)) {
      shown.value = null
      selectedId.value = null
    }
    failure.value = error.message || '暂时无法加载线索'
  } finally {
    if (request === sequence) loading.value = false
  }
}
```

- **一次只提交一组结果**　摘要、列表、点位、半径与页码全部读 `shown`，包括空数组。输入变动时立即使旧请求失效，合并现有 `watch(page, load)` 和条件监听，避免回到第一页时立刻请求一次、300ms 后再发一次。退出、换账号、停用和卸载时取消定时器并递增 `sequence`。权限变化同步清除私人快照、选中和订阅，重新激活时再读。
- **局部忙碌**　结果容器挂 `:aria-busy="loading"`，播报区 `role="status"` 放在容器外。刷新期间保留旧行和焦点，只将摘要转为“正在更新，仍显示上次的寻物结果”。不要用整区透明度、遮罩或禁用整个列表。翻页短暂锁定，失败后可恢复原条件或重试新条件。删空末页回最近有效页。
- **写入恢复**　[ItemEditor03.vue](../xhl_project/src/pages/bigTasks/ItemEditor03.vue) 的 `save()` 每次都调用 `apiPostItem`。首次保存取得 ID 后锁定已提交字段，重试只调用附图队列，成功一张移除一张。正常编辑已有 ID 也必须保存正文，不能单凭 `data.id` 跳过保存。公开留言同理，沿用 `pendingCommentId`，收到成功回执后再改计数。

| 情况 | 原处反馈 | 可执行操作 |
| --- | --- | --- |
| 首次读取中，没有快照 | “正在加载线索”与静态骨架 | 可继续输入新条件 |
| 首次读取失败 | “暂时无法加载线索”与原因，撤掉骨架 | 重试 |
| 同一身份刷新失败 | “更新失败，仍显示上次的寻物结果”，旧标题与计数保留 | 重试本次查询。网络故障不清空已读内容 |
| 成功且空库 / 无匹配 | “暂无线索” / “没有符合条件的线索” | 发布线索 / 清空筛选 |
| 附图明确失败 / 写入结果不明 | “线索已保存，还有 2 张图片未上传” / “最后一张图片的上传结果待确认” | 只补传失败项 / 先核对已保存记录 |
| 身份失效、对象隐藏或无权读取 | 清除受限内容，按权限显示登录入口或“内容不可用” | 返回安全入口。私人信息不得继续作为旧数据展示 |

### 3.4　逐项复测

- **主题与对比度**　沿用浅色纸底 `#F7F8F5`、墨字 `#18332F`、主绿 `#176D5A`、寻物砖红 `#943F29`，深色依次为 `#101816 / #EFF7F2 / #80DBBD / #FFB49C`。浅深次级字在画布上约 5.27∶1 和 10.19∶1。正文至少 4.5∶1，控件与焦点至少 3∶1。只有跟随系统才响应系统切换，保留输入与焦点。照片、头像和地图不反色，`.sg-type` 在地图上仍有不透明底。退出后检查练习页和 BigTask01/02。不要向 `body`、`:root` 或全局 Quasar 类写产品色。
- **键盘与触控**　手机热区至少 44×44px，输入文字至少 16px。放大至 200% 允许状态换行。弹层一个主滚动区，Esc 走取消流程，未保存时先确认，关闭归还焦点。即时错误用 `role="alert"` 就近关联字段。测试脚本 [phase3-browser-check.cjs](../xhl_project/scripts/phase3-browser-check.cjs) 的 `discoverItem` 依赖“查看详情”，接入后改按物品名定位标题按钮。
- **动作与部分成功**　公开线索、上传、留言、状态修改都以真实响应更新画面。明确失败在原处显示下一步，结果不明要求先核对，不能用“已成功”的短提示掩盖不确定写入。已有帖子 ID 时重试仅补剩余图片。样稿只模拟有/无封面和读取状态，**不代表 Quasar 页面、接口竞态或上传已完成验收**。
- **样稿走查**　在线索列表打开“试排设置”，逐个试“首屏加载、首次失败、刷新中、刷新失败”，再切换“招领”并重试。对比摘要、照片宽高、滚动位置和键盘焦点。样稿为静态状态演示，真实请求竞态、身份切换、地图、上传及 Quasar 弹层需要在正式应用单独验证。

## 四　对照表 5，先补齐基础项再演示创新

表 5 的 A 档为 90–100 分，逐级包含 B、C、D 档。以下按原表条目定位。路线图中关于占位页的描述属于早期基线。当前已有通知、举报、审核、评测和反馈撤回代码。[阶段三验收记录](./phase3-acceptance.md) 仅作历史参考。此表依据源码核对，未为当前版本打分。

| 表 5 条目 | 页面与验收动作 | 当前差距或要留的证据 |
| --- | --- | --- |
| D1–3、6–8　模块化、登录与首页、同步、Pinia、移动适配 | 游客浏览，登录回首页，刷新保留资料，退出后隐藏私人内容。用手机从搜索走到详情 | 结合 `webApi.js`、`authStore.js` 和脱敏请求展示真实读写。首页结构按 C3 升级 |
| D4–5　列表字段与个人信息 | 列表直接核对图片、名称、发布时间、发布人、文字描述。修改昵称、头像并刷新 | 当前列表用 `modify_time`，需加 `create_time`。头像和昵称分别验收 |
| C2、5、7–9　搜索、状态、管理 | 公开和本人列表分别搜名称、描述，编辑、删除、变更认领标识，另一账号核对同步与权限 | 已有主体逻辑，补未知状态与跨视图刷新。已认领和未认领可从文字及样式双重识别 |
| C3–4　我的评论 | 从首页进入独立子页，搜第 21 条以后的本人评论，就地删除后刷新 | **优先补齐。** 个人信息下的首批留言缺独立页、全量翻页、关键词检索和本页删除 |
| C6　招领发布 | 现场发布含物品名称、图、文字、领取地点及联系人信息的招领 | 描述旁补公开交接指引，演示用获准公开的称呼和站内联系途径 |
| B2–3　注册校验、前后端密码保护 | 依次尝试错误邮箱、短密码、确认不符，均应拦截。注册后登录并检查安全配置 | 表 5 明列“前后端用户登录密码加密，不使用明文”。当前 Pinia 的持久化清单排除了密码，开发默认地址为本机 HTTP，表单编码不能证明传输加密。部署应验证端到端 HTTPS、后端带盐密码哈希、日志脱敏。若课程另查应用层加密，单列验证并记录证据，不能据 UI 判通过 |
| B4–5　图文聊天与两两历史 | 甲乙互发文字、图片，进入按人分组列表，刷新读取历史并追加，丙无法访问 | **优先补齐。** 现有按线索的公开留言及通知缺少双人分组、历史与续写契约。补头像、昵称、时间、左右方向和图片 |
| B6　地图 | 发布选点，详情看标记，列表按附近查，拒绝定位后仍手动选点 | 真地图和降级分开验收，补定位错误分离以及双向选中 |
| B7　AI 赋能 | 用经授权的图片和描述发起查询，看实际图像分项及候选，另演示服务不可用时走规则 | 原表将图片生成描述、按图或文字推荐列作示例。选择可解释图文推荐，保留真实增强调用证据，规则成功只证明降级路径 |
| A2　作品、功能与技术创新 | 一条线索从发布到推荐、查看候选、联系、反馈、作者确认 | 展示两种类型、图片与距离如何缩小候选，以及反馈可以改选和撤回 |
| A3　UI 渲染创新 | 同一 ID 在列表与地图双向聚焦，切换候选显示实际分项，手机返回仍定位原行 | 录下选中、摘要过渡、详情返回和减弱动效。说明每次变化帮助核对哪条线索 |
| A4　前后端技术创新 | 展示服务端图文/规则路径、分项、反馈回执与持久化，图片部分失败只补剩余文件 | 提供脱敏请求响应、刷新复查、权限拒绝和断网恢复证据。固定评测、真实模型联调、独立图文准确性分开说明 |

**路线图建议的取舍**　日期筛选、发布后引导匹配、具体地图动效和 3–5 分钟演示顺序属于项目方案。表 5 未指定某一种动画或某一种模型。发布后可自动准备查询草稿，外发图片需用户主动确认。断网时可回放已标明来源的历史录像，正式页面不回退到示例结果。

### 建议开发和演示顺序

1. 先补发布时间、交接文案、我的评论和两人留言。并行核验密码保护与访问权限。这些会改变字段、导航与后端契约。
2. 替换共享线索行、详情与表单，统一地图选中和匹配说明。用 360、390×844、768、1440px、944px 内容宽临界值和 200% 缩放检查。测长标题、无封面有附图、真实 0、双主题、键盘返回、断网补传、拒绝定位和跨账号隔离。离开拾光检查 BigTask01/02 与练习页。
3. **约四分钟演示**　前 40 秒注册校验与登录，接着 50 秒用两账号发布带图和交接信息的寻物、招领。用 45 秒展示关键词和地图联动，再用 50 秒展示图文理由与反馈。最后 55 秒演示公开评论检索删除、两人图文历史续写和作者标记已认领。预先准备真实测试记录，权限、降级与评测证据单独备查。

