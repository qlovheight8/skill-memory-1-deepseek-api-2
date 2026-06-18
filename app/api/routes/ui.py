# ruff: noqa: E501
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse

from app.version import __version__

router = APIRouter(tags=["ui"])


PAGES: list[tuple[str, str]] = [
    ("settings", "1. 连接设置"),
    ("dashboard", "2. 看板"),
    ("assistants", "3. 助手管理"),
    ("experts", "4. 专家管理"),
    ("cases", "5. 案例投喂"),
    ("articles", "6. 助手统一生成"),
    ("scripts", "7. 剧本资料库"),
    ("feedback", "8. 反馈成长"),
    ("memories", "9. 记忆审核"),
    ("trash", "10. 回收站"),
]

PAGES.insert(-1, ("training", "10. 助手训练面板"))
PAGES[-1] = ("trash", "11. 回收站")


@router.get("/", include_in_schema=False)
@router.get("/ui", include_in_schema=False)
def dashboard_ui() -> RedirectResponse:
    return RedirectResponse(url="/ui/dashboard")


@router.get("/ui/{page}", response_class=HTMLResponse, include_in_schema=False)
def dashboard_page(page: str) -> HTMLResponse:
    if page not in CONTENT:
        return HTMLResponse(render_page("dashboard"), status_code=404)
    return HTMLResponse(render_page(page))


def render_page(active_page: str) -> str:
    nav = "\n".join(
        f'<a class="{"active" if slug == active_page else ""}" href="/ui/{slug}">{title}</a>'
        for slug, title in PAGES
    )
    return SHELL.replace("__VERSION__", __version__).replace("__NAV__", nav).replace(
        "__CONTENT__", CONTENT[active_page]
    ).replace("__PAGE__", active_page)


CONTENT = {
    "settings": r"""
<section>
  <h2>1. 连接设置</h2>
  <div class="notice">如果 `.env` 没有配置 `APP_API_KEY`，这里可以留空；如果配置了，把密钥填在这里。保存后浏览器会自动带上 `X-API-Key`。</div>
  <label>API Key</label>
  <input id="apiKey" type="password" placeholder="可留空，或填写 APP_API_KEY" />
  <button id="saveApiKeyBtn" onclick="saveApiKey()">保存 API Key</button>
  <button class="secondary" onclick="clearApiKey()">清空</button>
  <div id="apiKeyStatus" class="muted"></div>
  <div id="pageStatus" class="status"></div>
</section>
""",
    "dashboard": r"""
<section>
  <h2>2. 看板</h2>
  <p class="muted">用于确认系统总体数据、反馈量、记忆量和专家信号。</p>
  <button id="loadDashboardBtn" onclick="loadDashboard()">刷新看板</button>
  <div id="pageStatus" class="status"></div>
  <div id="stats" class="stats"></div>
  <h3>专家反馈信号</h3>
  <div id="expertSignals"></div>
</section>
""",
    "assistants": r"""
<section>
  <h2>3. 助手管理</h2>
  <div class="grid">
    <div><label>助手名称 <span class="required">*</span></label><input id="assistantName" data-label="助手名称" required placeholder="例如：今日头条新闻助手" /></div>
    <div><label>平台 <span class="required">*</span></label><input id="assistantPlatform" data-label="平台" required placeholder="toutiao / baijiahao / wechat_mp / script_kill" /></div>
    <div><label>默认字数</label><input id="assistantWordCount" type="number" value="1200" /></div>
    <div><label>目标读者</label><input id="assistantAudience" placeholder="例如：关心本地生活和 AI 工具的普通读者" /></div>
  </div>
  <label>助手整体风格</label><textarea id="assistantStyle" placeholder="例如：观点明确，信息密度高，段落短，适合信息流阅读。"></textarea>
  <label>禁忌规则，英文逗号分隔</label><input id="assistantForbidden" placeholder="标题党过度,虚假承诺,绝对化表达" />
  <button id="bootstrapDefaultsBtn" onclick="bootstrapDefaults()">初始化默认 A/B 助手</button>
  <button id="createAssistantBtn" onclick="createAssistant()">创建助手</button>
  <button class="secondary" id="loadAssistantsBtn" onclick="loadAssistants()">刷新助手</button>
  <div id="pageStatus" class="status"></div>
  <h3>列表筛选</h3>
  <label>状态</label><select id="assistantListStatus" onchange="loadAssistants()"><option value="active">active</option><option value="disabled">disabled</option><option value="">全部</option></select>
  <h3>助手列表</h3>
  <div id="assistantList"></div>
</section>
""",
    "experts": r"""
<section>
  <h2>4. 专家管理</h2>
  <div class="notice">专家必须挂在某个助手下面。例如“今日头条新闻助手”下面可以有“热点新闻评论专家”“搞笑解读专家”。</div>
  <div class="grid">
    <div><label>所属助手 <span class="required">*</span></label><select id="expertAssistantId" data-label="所属助手" required onchange="loadExperts()"></select></div>
    <div><label>专家名称 <span class="required">*</span></label><input id="expertName" data-label="专家名称" required placeholder="例如：热点新闻评论专家" /></div>
    <div><label>专家类型</label><input id="expertType" placeholder="news_commentary / comedy / emotional" /></div>
    <div><label>状态</label><select id="expertStatus"><option value="active">active</option><option value="disabled">disabled</option></select></div>
  </div>
  <label>专家风格</label><textarea id="expertStyle" placeholder="例如：开头先给判断，再补背景，最后讲普通读者能理解的影响。"></textarea>
  <label>结构规则，英文逗号分隔</label><input id="expertStructure" placeholder="先结论,讲背景,讲影响,给建议" />
  <label>禁忌规则，英文逗号分隔</label><input id="expertForbidden" placeholder="未经证实不下结论,不夸大恐慌" />
  <button id="createExpertBtn" onclick="createExpert()">创建专家</button>
  <button class="secondary" id="loadExpertsBtn" onclick="loadExperts()">刷新专家</button>
  <div id="pageStatus" class="status"></div>
  <h3>列表筛选</h3>
  <label>状态</label><select id="expertListStatus" onchange="loadExperts()"><option value="active">active</option><option value="disabled">disabled</option><option value="">全部</option></select>
  <h3>专家列表</h3>
  <div id="expertList"></div>
</section>
""",
    "cases": r"""
<section>
  <h2>5. 案例投喂</h2>
  <div class="notice">助手级记忆影响该助手下所有专家；专家级记忆只影响当前专家。提炼出的记忆默认是候选，批准后才参与生成。</div>
  <div class="grid">
    <div><label>所属助手 <span class="required">*</span></label><select id="caseAssistantId" data-label="所属助手" required onchange="loadExperts(); loadCases();"></select></div>
    <div><label>投喂层级 <span class="required">*</span></label><select id="caseScope" data-label="投喂层级" required onchange="toggleCaseExpert()"><option value="assistant">助手级</option><option value="expert">专家级</option><option value="global">全局</option></select></div>
    <div><label>所属专家</label><select id="caseExpertId"></select></div>
    <div><label>平台</label><input id="casePlatform" placeholder="toutiao / baijiahao / wechat_mp" /></div>
  </div>
  <label>案例标题 <span class="required">*</span></label><input id="caseTitle" data-label="案例标题" required placeholder="例如：头条高赞新闻评论案例" />
  <label>案例标签，英文逗号分隔</label><input id="caseTags" placeholder="热点,新闻,观点" />
  <label>案例质量分 0-10</label><input id="caseQuality" type="number" value="9" />
  <label>为什么认可这篇案例</label><textarea id="caseReviewNote" placeholder="例如：标题克制但有点击理由，开头快速给出判断，事实边界清楚。"></textarea>
  <label>希望学习的维度，英文逗号分隔；留空表示全部</label><input id="caseLearningFocus" placeholder="title_pattern,opening_hook,body_structure,tone_style,turning_point,cta_style,risk_rule" />
  <label>来源授权状态</label><select id="caseRightsStatus"><option value="owned">自有</option><option value="authorized">已授权</option><option value="public_reference">公开参考</option><option value="unknown">未知</option></select>
  <label>案例正文 <span class="required">*</span></label><textarea id="caseContent" data-label="案例正文" required placeholder="把优秀文章或你认可的风格案例粘贴到这里。"></textarea>
  <button id="createCaseBtn" onclick="createCase(false)">保存案例</button>
  <button id="createCaseExtractBtn" onclick="createCase(true)">保存并提炼记忆</button>
  <button class="secondary" id="loadCasesBtn" onclick="loadCases()">刷新案例</button>
  <div id="pageStatus" class="status"></div>
  <h3>列表筛选</h3>
  <label>状态</label><select id="caseListStatus" onchange="loadCases()"><option value="active">active</option><option value="disabled">disabled</option><option value="">全部</option></select>
  <h3>案例列表</h3>
  <div id="caseList"></div>
</section>
""",
    "articles": r"""
<section>
  <h2>6. 助手统一生成</h2>
  <div class="notice">所有内容都通过“助手 + 专家”生成。写今日头条、百家号、公众号文章，或剧本杀推文，都在这里选择对应助手和专家。</div>
  <div class="grid">
    <div><label>助手 <span class="required">*</span></label><select id="articleAssistantId" data-label="助手" required onchange="loadExperts()"></select></div>
    <div><label>专家 <span class="required">*</span></label><select id="articleExpertId" data-label="专家" required></select></div>
    <div><label>规定字数 <span class="required">*</span></label><input id="articleWordCount" data-label="规定字数" required type="number" value="1200" /></div>
    <div><label>联网搜索</label><select id="articleAllowSearch"><option value="false">不联网</option><option value="true">允许联网</option></select></div>
    <div><label>内容类型</label><select id="articleSourceType"><option value="general">通用文章</option><option value="script">剧本杀文案</option></select></div>
  </div>
  <label>标题 / 主题 / 剧本名 <span class="required">*</span></label><input id="articleTopic" data-label="标题或主题" required placeholder="例如：AI写作工具进入本地生活行业，或：童话镇" />
  <label>补充要求</label><textarea id="articleRequirements" placeholder="例如：今日头条风格，先给观点，再讲3个影响，结尾引导评论。"></textarea>
  <button id="generateArticleBtn" onclick="generateArticle()">生成标题与文章</button>
  <div id="pageStatus" class="status"></div>
  <div id="articleResult"></div>
  <h3>生成追踪</h3>
  <div id="tracePanel" class="trace muted">生成后会显示本次使用的助手、专家、记忆 ID、搜索结果和内容 ID。</div>
</section>
""",
    "scripts": r"""
<section>
  <h2>7. 剧本资料库</h2>
  <div class="notice">这里只管理剧本与资料。生成剧本杀文案请到“助手统一生成”，内容类型选择“剧本杀文案”，再选择你的剧本杀写作助手和专家。</div>
  <div class="grid">
    <div><label>剧本名 <span class="required">*</span></label><input id="scriptName" data-label="剧本名" required placeholder="例如：童话镇" /></div>
    <div><label>标签，英文逗号分隔</label><input id="scriptTags" placeholder="情感,沉浸" /></div>
  </div>
  <label>一句话简介 <span class="required">*</span></label><textarea id="scriptSummary" data-label="一句话简介" required></textarea>
  <button id="createScriptBtn" onclick="createScript()">创建剧本</button>
  <div class="grid">
    <div><label>剧本 ID <span class="required">*</span></label><input id="materialScriptId" data-label="剧本 ID" placeholder="创建剧本后自动填入" /></div>
    <div><label>资料类型</label><select id="spoilerLevel"><option value="public">公开资料</option><option value="spoiler">剧透资料</option><option value="internal">内部资料</option></select></div>
  </div>
  <label>资料标题</label><input id="materialTitle" value="测试资料" />
  <label>资料内容 <span class="required">*</span></label><textarea id="materialContent" data-label="资料内容"></textarea>
  <button id="addMaterialBtn" onclick="addMaterial()">添加资料</button>
  <div id="pageStatus" class="status"></div>
</section>
""",
    "feedback": r"""
<section>
  <h2>8. 反馈成长</h2>
  <div class="notice">反馈提交成功后，如果包含原因标签、评论或人工修改版，系统会生成候选记忆。候选记忆必须批准后才会影响后续生成。</div>
  <div class="grid">
    <div><label>内容 ID <span class="required">*</span></label><input id="feedbackContentId" data-label="内容 ID" required placeholder="生成结果里的 content_id" /></div>
    <div><label>评分 <span class="required">*</span></label><select id="feedbackRating" data-label="评分" required><option value="good">好评</option><option value="neutral">中性</option><option value="bad">差评</option></select></div>
  </div>
  <label>原因标签，英文逗号分隔</label><input id="feedbackTags" placeholder="开头好,观点强,太长,语气不符" />
  <label>评论</label><textarea id="feedbackComment" placeholder="例如：以后开头先下判断，别绕太久。"></textarea>
  <label>人工修改版</label><textarea id="editedContent" placeholder="如果你改了一版，贴在这里，系统会提炼候选记忆。"></textarea>
  <button id="submitFeedbackBtn" onclick="submitFeedback()">提交反馈</button>
  <div id="pageStatus" class="status"></div>
</section>
""",
    "memories": r"""
<section>
  <h2>9. 记忆审核</h2>
  <div class="grid">
    <div><label>按助手筛选</label><select id="memoryAssistantId" onchange="loadExperts(); loadMemories();"></select></div>
    <div><label>按专家筛选</label><select id="memoryExpertId" onchange="loadMemories()"></select></div>
  </div>
  <button id="loadMemoriesBtn" onclick="loadMemories()">刷新记忆</button>
  <div id="pageStatus" class="status"></div>
  <h3>候选记忆 candidate</h3>
  <div id="candidateMemoryList"></div>
  <h3>已启用记忆 active</h3>
  <div id="activeMemoryList"></div>
    <h3>已拒绝 / 已停用 / 已归档 / 已删除</h3>
  <div id="inactiveMemoryList"></div>
</section>
""",
    "training": r"""
<section>
  <h2>助手训练面板</h2>
  <div class="notice">用于确认某个助手是否已经通过案例、记忆和反馈形成自己的写作特色。新增第三个助手后，先投喂案例、批准记忆，再到这里看训练进度。</div>
  <div class="grid">
    <div><label>助手 <span class="required">*</span></label><select id="trainingAssistantId" data-label="助手" required></select></div>
    <div><label>&nbsp;</label><button id="loadTrainingBtn" onclick="loadTraining()">刷新训练面板</button></div>
  </div>
  <div id="pageStatus" class="status"></div>
  <div id="trainingPanel"></div>
</section>
""",
    "trash": r"""
<section>
  <h2>10. 回收站</h2>
  <div class="notice">这里集中显示已归档和已删除的数据。恢复后会变成 disabled，需要你确认后再手动改为 active 使用。</div>
  <button id="loadTrashBtn" onclick="loadTrash()">刷新回收站</button>
  <div id="pageStatus" class="status"></div>
  <h3>助手</h3>
  <div id="trashAssistants"></div>
  <h3>专家</h3>
  <div id="trashExperts"></div>
  <h3>案例</h3>
  <div id="trashCases"></div>
  <h3>记忆</h3>
  <div id="trashMemories"></div>
</section>
""",
}


SHELL = r"""
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>写作助手测试后台</title>
  <style>
    :root { --bg:#f6f7fb; --card:#fff; --text:#1f2937; --muted:#6b7280; --line:#e5e7eb; --brand:#4f46e5; --brand-dark:#3730a3; --ok:#047857; --bad:#b91c1c; --warn:#b45309; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--text); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif; }
    header { padding:22px 28px; color:white; background:linear-gradient(135deg,#312e81,#4f46e5); }
    header h1 { margin:0 0 8px; font-size:26px; }
    header p { margin:0; opacity:.9; }
    main { display:grid; grid-template-columns:260px minmax(0,1fr); gap:18px; padding:18px; }
    nav, section { background:var(--card); border:1px solid var(--line); border-radius:14px; box-shadow:0 8px 24px rgba(15,23,42,.05); }
    nav { align-self:start; position:sticky; top:18px; padding:14px; }
    nav a { display:block; padding:10px 12px; color:var(--text); text-decoration:none; border-radius:10px; font-size:14px; }
    nav a:hover, nav a.active { background:#eef2ff; color:var(--brand-dark); font-weight:700; }
    section { padding:18px; }
    h2 { margin:0 0 12px; font-size:20px; }
    h3 { margin:18px 0 8px; font-size:16px; }
    label { display:block; margin:10px 0 6px; color:var(--muted); font-size:13px; }
    input, textarea, select { width:100%; padding:10px 11px; border:1px solid var(--line); border-radius:10px; font:inherit; background:white; }
    textarea { min-height:88px; resize:vertical; }
    button { border:0; border-radius:10px; padding:10px 14px; background:var(--brand); color:white; cursor:pointer; font-weight:600; margin:10px 8px 0 0; }
    button:hover { background:var(--brand-dark); }
    button:disabled { opacity:.65; cursor:not-allowed; }
    button.secondary { background:#e5e7eb; color:var(--text); }
    button.good { background:var(--ok); }
    button.bad { background:var(--bad); }
    button.warn { background:var(--warn); }
    .grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }
    .stats { display:grid; grid-template-columns:repeat(4,minmax(120px,1fr)); gap:10px; }
    .stat,.card { border:1px solid var(--line); border-radius:12px; padding:12px; background:#fff; margin:10px 0; }
    .stat strong { display:block; font-size:22px; margin-bottom:4px; }
    .notice { border-left:4px solid var(--brand); background:#eef2ff; color:#312e81; padding:10px 12px; border-radius:10px; margin-bottom:12px; }
    .muted { color:var(--muted); font-size:13px; }
    .required { color:var(--bad); font-weight:700; }
    .badge { display:inline-block; padding:3px 8px; border-radius:999px; background:#eef2ff; color:var(--brand-dark); font-size:12px; margin:0 4px 4px 0; }
    .copy { white-space:pre-wrap; line-height:1.7; background:#f9fafb; border-radius:10px; padding:12px; }
    .status { margin-top:12px; border-radius:10px; padding:10px 12px; display:none; }
    .status.ok { display:block; background:#ecfdf5; color:#065f46; border:1px solid #a7f3d0; }
    .status.bad { display:block; background:#fef2f2; color:#991b1b; border:1px solid #fecaca; }
    .status.info { display:block; background:#eff6ff; color:#1e40af; border:1px solid #bfdbfe; }
    .trace { white-space:pre-wrap; border:1px solid var(--line); background:#f9fafb; border-radius:12px; padding:12px; }
    .log { white-space:pre-wrap; background:#0f172a; color:#e5e7eb; border-radius:12px; padding:12px; margin-top:14px; overflow:auto; max-height:260px; }
    @media (max-width:900px) { main { grid-template-columns:1fr; } nav { position:static; } .grid,.stats { grid-template-columns:1fr; } }
  </style>
</head>
<body data-page="__PAGE__">
  <header>
    <h1>写作助手测试后台</h1>
    <p>写作助手测试后台 · v__VERSION__ · v1.6.0 记忆与专家治理增强版</p>
  </header>
  <main>
    <nav>__NAV__</nav>
    <div>
      __CONTENT__
      <section>
        <h2>请求日志</h2>
        <pre id="log" class="log">等待操作...</pre>
      </section>
    </div>
  </main>
  <script>
    const page = document.body.dataset.page;
    let assistants = [];
    let experts = [];

    window.addEventListener("load", init);

    async function init() {
      const apiKey = document.getElementById("apiKey");
      if (apiKey) apiKey.value = localStorage.getItem("scriptCopywriterApiKey") || "";
      updateApiKeyStatus();
      if (["dashboard"].includes(page)) await loadDashboard();
      if (["assistants","experts","cases","articles","memories","training"].includes(page)) await loadAssistants();
      if (page === "cases") await loadCases();
      if (page === "memories") await loadMemories();
      if (page === "training" && valueOf("trainingAssistantId")) await loadTraining();
      if (page === "trash") await loadTrash();
    }

    function headers() {
      const key = localStorage.getItem("scriptCopywriterApiKey");
      const result = {"Content-Type": "application/json"};
      if (key) result["X-API-Key"] = key;
      return result;
    }

    async function request(path, options = {}) {
      const response = await fetch(path, {...options, headers:{...headers(), ...(options.headers || {})}});
      const text = await response.text();
      let data;
      try { data = text ? JSON.parse(text) : null; } catch { data = text; }
      log(`${options.method || "GET"} ${path}\n状态：${response.status}\n${JSON.stringify(data, null, 2)}`);
      if (!response.ok) throw new Error(humanError(data, response.status));
      return data;
    }

    function humanError(data, status) {
      const detail = data && typeof data === "object" ? data.detail : data;
      if (detail) return String(detail);
      return `请求失败，HTTP 状态码：${status}`;
    }

    function log(value) {
      const node = document.getElementById("log");
      if (node) node.textContent = value;
    }

    function setStatus(message, type = "info") {
      const node = document.getElementById("pageStatus");
      if (!node) return;
      node.textContent = message;
      node.className = `status ${type}`;
    }

    async function withButton(buttonId, message, work, successMessage) {
      const button = document.getElementById(buttonId);
      const oldText = button ? button.textContent : "";
      try {
        if (button) { button.disabled = true; button.textContent = "提交中..."; }
        setStatus(message, "info");
        const result = await work();
        setStatus(successMessage, "ok");
        return result;
      } catch (error) {
        setStatus(`失败：${error.message}`, "bad");
        throw error;
      } finally {
        if (button) { button.disabled = false; button.textContent = oldText; }
      }
    }

    function requireFields(ids) {
      const missing = ids
        .map(id => document.getElementById(id))
        .filter(node => node && !String(node.value || "").trim())
        .map(node => node.dataset.label || node.id);
      if (missing.length) {
        throw new Error(`请填写必填项：${missing.join("、")}`);
      }
    }

    function tags(id) {
      const node = document.getElementById(id);
      return node ? node.value.split(",").map(x => x.trim()).filter(Boolean) : [];
    }

    function escapeHtml(value) {
      return String(value ?? "").replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
    }

    function saveApiKey() {
      localStorage.setItem("scriptCopywriterApiKey", document.getElementById("apiKey").value.trim());
      updateApiKeyStatus();
      setStatus("API Key 已保存。", "ok");
    }

    function clearApiKey() {
      localStorage.removeItem("scriptCopywriterApiKey");
      const node = document.getElementById("apiKey");
      if (node) node.value = "";
      updateApiKeyStatus();
      setStatus("API Key 已清空。", "ok");
    }

    function updateApiKeyStatus() {
      const node = document.getElementById("apiKeyStatus");
      if (node) node.textContent = localStorage.getItem("scriptCopywriterApiKey") ? "已保存 API Key。" : "当前未填写 API Key。";
    }

    async function loadDashboard() {
      return withButton("loadDashboardBtn", "正在刷新看板...", async () => {
        const data = await request("/api/v1/admin/dashboard");
        const counts = data.counts || {};
        const stats = document.getElementById("stats");
        if (stats) stats.innerHTML = Object.entries(counts).map(([k,v]) => `<div class="stat"><strong>${v}</strong><span>${escapeHtml(k)}</span></div>`).join("");
        const signals = document.getElementById("expertSignals");
        if (signals) signals.innerHTML = (data.expert_signals || []).map(item => `<div class="card"><strong>${escapeHtml(item.expert_id)}</strong><p>得分：${item.score} · 好评：${item.positive_count} · 差评：${item.negative_count}</p></div>`).join("") || "<p class='muted'>暂无专家反馈信号。</p>";
      }, "看板已刷新。");
    }

    async function loadAssistants(preferredId = null) {
      const query = [];
      if (page === "assistants") {
        const status = valueOf("assistantListStatus");
        if (status) query.push(`status=${status}`);
      } else {
        query.push("status=active");
      }
      assistants = await request(`/api/v1/assistants${query.length ? `?${query.join("&")}` : ""}`);
      const options = [`<option value="">请选择助手</option>`].concat(assistants.map(item => `<option value="${item.id}">ID ${item.id} · ${escapeHtml(item.name)} · ${escapeHtml(item.platform)}</option>`)).join("");
      ["expertAssistantId","caseAssistantId","articleAssistantId","memoryAssistantId","trainingAssistantId"].forEach(id => {
        const node = document.getElementById(id);
        if (!node) return;
        const previous = preferredId || node.value;
        node.innerHTML = options;
        if (previous) node.value = String(previous);
      });
      renderAssistants();
      await loadExperts();
    }

    function renderAssistants() {
      const node = document.getElementById("assistantList");
      if (!node) return;
      node.innerHTML = assistants.map(item => {
        const actions = item.status === "deleted"
          ? `<button class="secondary" onclick="transitionAssistant(${item.id}, 'restore')">恢复为停用</button>`
          : `<button class="warn" onclick="transitionAssistant(${item.id}, 'disable')">停用</button><button class="secondary" onclick="transitionAssistant(${item.id}, 'archive')">归档</button><button class="bad" onclick="transitionAssistant(${item.id}, 'delete')">删除</button>`;
        return `<div class="card"><strong>ID ${item.id} · ${escapeHtml(item.name)}</strong><p>平台：${escapeHtml(item.platform)} · 状态：${escapeHtml(item.status)} · 默认字数：${item.default_word_count}</p><p>${escapeHtml(item.style_profile || "未设置风格")}</p>${actions}</div>`;
      }).join("") || "<p class='muted'>暂无助手。</p>";
    }

    async function createAssistant() {
      return withButton("createAssistantBtn", "正在创建助手...", async () => {
        requireFields(["assistantName", "assistantPlatform"]);
        const payload = {
          name: document.getElementById("assistantName").value.trim(),
          platform: document.getElementById("assistantPlatform").value.trim(),
          default_word_count: Number(document.getElementById("assistantWordCount").value || 1200),
          target_audience: document.getElementById("assistantAudience").value.trim() || null,
          style_profile: document.getElementById("assistantStyle").value.trim() || null,
          forbidden_rules: tags("assistantForbidden"),
        };
        const item = await request("/api/v1/assistants", {method:"POST", body:JSON.stringify(payload)});
        await loadAssistants(item.id);
      }, "助手创建成功。");
    }

    async function bootstrapDefaults() {
      return withButton("bootstrapDefaultsBtn", "正在初始化默认助手...", async () => {
        await request("/api/v1/assistants/bootstrap-defaults", {method:"POST", body:"{}"});
        await loadAssistants();
      }, "默认 A/B 助手已初始化。");
    }

    async function transitionAssistant(id, action) {
      return withButton("loadAssistantsBtn", "正在更新助手状态...", async () => {
        await request(`/api/v1/assistants/${id}/${action}`, {method:"POST", body:"{}"});
        await loadAssistants();
      }, "助手状态已更新。");
    }

    async function loadExperts(preferredId = null) {
      const assistantId = valueOf("expertAssistantId") || valueOf("caseAssistantId") || valueOf("articleAssistantId") || valueOf("memoryAssistantId");
      const query = [];
      if (assistantId) query.push(`assistant_id=${assistantId}`);
      if (page === "experts") {
        const status = valueOf("expertListStatus");
        if (status) query.push(`status=${status}`);
      } else if (["articles","cases"].includes(page)) {
        query.push("status=active");
      }
      const suffix = query.length ? `?${query.join("&")}` : "";
      experts = await request(`/api/v1/experts${suffix}`);
      const options = [`<option value="">请选择专家</option>`].concat(experts.map(item => `<option value="${item.id}">ID ${item.id} · ${escapeHtml(item.name)} · ${escapeHtml(item.expert_type)}</option>`)).join("");
      ["caseExpertId","articleExpertId","memoryExpertId"].forEach(id => {
        const node = document.getElementById(id);
        if (!node) return;
        const previous = preferredId || node.value;
        node.innerHTML = options;
        if (previous) node.value = String(previous);
      });
      renderExperts();
    }

    function renderExperts() {
      const node = document.getElementById("expertList");
      if (!node) return;
      node.innerHTML = experts.map(item => {
        const actions = item.status === "deleted"
          ? `<button class="secondary" onclick="transitionExpert(${item.id}, 'restore')">恢复为停用</button>`
          : `<button class="warn" onclick="transitionExpert(${item.id}, 'disable')">停用</button><button class="secondary" onclick="transitionExpert(${item.id}, 'archive')">归档</button><button class="bad" onclick="transitionExpert(${item.id}, 'delete')">删除</button>`;
        return `<div class="card"><strong>ID ${item.id} · ${escapeHtml(item.name)}</strong><p>助手 ID：${item.assistant_id} · 类型：${escapeHtml(item.expert_type)} · 状态：${escapeHtml(item.status)}</p><p>${escapeHtml(item.style_profile || "未设置风格")}</p>${actions}</div>`;
      }).join("") || "<p class='muted'>暂无专家。</p>";
    }

    async function createExpert() {
      return withButton("createExpertBtn", "正在创建专家...", async () => {
        requireFields(["expertAssistantId", "expertName"]);
        const payload = {
          assistant_id: Number(document.getElementById("expertAssistantId").value),
          name: document.getElementById("expertName").value.trim(),
          expert_type: document.getElementById("expertType").value.trim() || "general",
          style_profile: document.getElementById("expertStyle").value.trim() || null,
          structure_rules: tags("expertStructure"),
          forbidden_rules: tags("expertForbidden"),
          status: document.getElementById("expertStatus").value,
        };
        const item = await request("/api/v1/experts", {method:"POST", body:JSON.stringify(payload)});
        await loadExperts(item.id);
      }, "专家创建成功。");
    }

    async function transitionExpert(id, action) {
      return withButton("loadExpertsBtn", "正在更新专家状态...", async () => {
        await request(`/api/v1/experts/${id}/${action}`, {method:"POST", body:"{}"});
        await loadExperts();
      }, "专家状态已更新。");
    }

    function toggleCaseExpert() {
      const scope = document.getElementById("caseScope").value;
      if (scope !== "expert") document.getElementById("caseExpertId").value = "";
    }

    async function createCase(extract) {
      const buttonId = extract ? "createCaseExtractBtn" : "createCaseBtn";
      return withButton(buttonId, extract ? "正在保存并提炼记忆..." : "正在保存案例...", async () => {
        requireFields(["caseTitle", "caseContent"]);
        const scope = document.getElementById("caseScope").value;
        if (scope !== "global") requireFields(["caseAssistantId"]);
        if (scope === "expert") requireFields(["caseExpertId"]);
        const payload = {
          assistant_id: valueOf("caseAssistantId") ? Number(valueOf("caseAssistantId")) : null,
          expert_id: scope === "expert" ? Number(valueOf("caseExpertId")) : null,
          memory_scope: scope,
          title: document.getElementById("caseTitle").value.trim(),
          content: document.getElementById("caseContent").value.trim(),
          platform: document.getElementById("casePlatform").value.trim() || "custom",
          script_tags: tags("caseTags"),
          quality_score: valueOf("caseQuality") ? Number(valueOf("caseQuality")) : null,
          learning_focus: tags("caseLearningFocus"),
          review_note: valueOf("caseReviewNote") || null,
          rights_status: valueOf("caseRightsStatus") || "unknown",
        };
        const item = await request("/api/v1/cases", {method:"POST", body:JSON.stringify(payload)});
        if (extract) {
          const extraction = await request(`/api/v1/cases/${item.id}/extract`, {method:"POST", body:"{}"});
          const statusNode = document.getElementById("pageStatus");
          if (statusNode) statusNode.textContent = `已提炼 ${extraction.memory_ids.length} 条候选记忆：${extraction.dimensions.join(", ")}`;
        }
        await loadCases();
      }, extract ? "案例已保存，并已提炼候选记忆。" : "案例保存成功。");
    }

    async function loadCases() {
      const assistantId = valueOf("caseAssistantId");
      const query = [];
      if (assistantId) query.push(`assistant_id=${assistantId}`);
      const status = valueOf("caseListStatus") || "active";
      if (status) query.push(`status=${status}`);
      const suffix = query.length ? `?${query.join("&")}` : "";
      const items = await request(`/api/v1/cases${suffix}`);
      const node = document.getElementById("caseList");
      if (!node) return;
      node.innerHTML = items.map(item => {
        const actions = item.status === "active"
          ? `<button class="secondary" onclick="extractCase(${item.id})">提炼候选记忆</button><button class="warn" onclick="transitionCase(${item.id}, 'disable')">停用</button><button class="secondary" onclick="transitionCase(${item.id}, 'archive')">归档</button><button class="bad" onclick="transitionCase(${item.id}, 'delete')">删除</button>`
          : item.status === "deleted" ? `<button class="secondary" onclick="transitionCase(${item.id}, 'restore')">恢复为停用</button>` : `<button class="secondary" onclick="transitionCase(${item.id}, 'restore')">恢复为停用</button><button class="bad" onclick="transitionCase(${item.id}, 'delete')">删除</button>`;
        return `<div class="card"><strong>ID ${item.id} · ${escapeHtml(item.title)}</strong><p>助手：${item.assistant_id || "全局"} · 专家：${item.expert_id || "-"} · 层级：${escapeHtml(item.memory_scope)} · 状态：${escapeHtml(item.status)}</p>${actions}</div>`;
      }).join("") || "<p class='muted'>暂无案例。</p>";
    }

    async function extractCase(id) {
      return withButton("loadCasesBtn", "正在提炼候选记忆...", async () => {
        await request(`/api/v1/cases/${id}/extract`, {method:"POST", body:"{}"});
        await loadCases();
      }, "候选记忆提炼成功。");
    }

    async function transitionCase(id, action) {
      return withButton("loadCasesBtn", "正在更新案例状态...", async () => {
        await request(`/api/v1/cases/${id}/${action}`, {method:"POST", body:"{}"});
        await loadCases();
      }, "案例状态已更新。");
    }

    async function generateArticle() {
      return withButton("generateArticleBtn", "正在生成标题与文章，请勿重复点击...", async () => {
        requireFields(["articleAssistantId", "articleExpertId", "articleWordCount", "articleTopic"]);
        const payload = {
          assistant_id: Number(valueOf("articleAssistantId")),
          expert_id: Number(valueOf("articleExpertId")),
          topic: document.getElementById("articleTopic").value.trim(),
          word_count: Number(document.getElementById("articleWordCount").value || 1200),
          requirements: document.getElementById("articleRequirements").value.trim() || null,
          allow_web_search: document.getElementById("articleAllowSearch").value === "true",
          source_type: document.getElementById("articleSourceType").value,
          script_name: document.getElementById("articleSourceType").value === "script" ? document.getElementById("articleTopic").value.trim() : null,
        };
        const data = await request("/api/v1/articles/generate", {method:"POST", body:JSON.stringify(payload)});
        renderArticle(data);
      }, "文章生成成功。");
    }

    function renderArticle(data) {
      const warnings = (data.warnings || []).map(item => `<div class="status bad">${escapeHtml(item)}</div>`).join("");
      document.getElementById("articleResult").innerHTML = `${warnings}<div class="notice">任务 ID：${data.task_id} · 内容 ID：${data.content_id} · 状态：${escapeHtml(data.status)}</div><div class="card"><strong>候选标题</strong><p>${data.titles.map(escapeHtml).map(x => `<span class="badge">${x}</span>`).join("")}</p><div class="copy">${escapeHtml(data.content)}</div><button class="good" onclick="quickFeedback(${data.content_id}, 'good')">好评</button><button class="bad" onclick="quickFeedback(${data.content_id}, 'bad')">差评</button><button class="secondary" onclick="quickFeedback(${data.content_id}, 'neutral')">中性</button></div>`;
      document.getElementById("tracePanel").textContent = JSON.stringify({
        assistant_id: data.assistant_id,
        expert_id: data.expert_id,
        content_id: data.content_id,
        task_id: data.task_id,
        memory_ids: data.trace.memory_ids || [],
        memory_plan: data.trace.memory_plan || {},
        memory_dimensions: data.trace.memory_dimensions || {},
        avoided_recent_strategies: data.trace.avoided_recent_strategies || [],
        search_result_ids: data.trace.search_result_ids || [],
        diversity_avoidance: data.trace.diversity_avoidance || {},
        diversity_fingerprint: data.trace.diversity_fingerprint || {},
        warnings: data.warnings || [],
      }, null, 2);
    }

    async function createScript() {
      return withButton("createScriptBtn", "正在创建剧本...", async () => {
        requireFields(["scriptName", "scriptSummary"]);
        const payload = {name:valueOf("scriptName"), summary:valueOf("scriptSummary"), tags:tags("scriptTags")};
        const item = await request("/api/v1/scripts", {method:"POST", body:JSON.stringify(payload)});
        document.getElementById("materialScriptId").value = item.id;
      }, "剧本创建成功。");
    }

    async function addMaterial() {
      return withButton("addMaterialBtn", "正在添加资料...", async () => {
        requireFields(["materialScriptId", "materialContent"]);
        const payload = {content:valueOf("materialContent"), spoiler_level:valueOf("spoilerLevel"), source_title:valueOf("materialTitle") || "测试资料", is_verified:true};
        await request(`/api/v1/scripts/${valueOf("materialScriptId")}/materials`, {method:"POST", body:JSON.stringify(payload)});
      }, "资料添加成功。");
    }

    async function generateLegacyCopy() {
      return withButton("generateLegacyBtn", "正在生成剧本杀文案，请勿重复点击...", async () => {
        requireFields(["genScriptName"]);
        const expert = valueOf("legacyExpertId");
        const payload = {script_name:valueOf("genScriptName"), platform:"douyin", user_instruction:valueOf("legacyInstruction") || null, expert_id:expert || null, variant_count:3};
        const data = await request("/api/v1/generations", {method:"POST", body:JSON.stringify(payload)});
        document.getElementById("legacyResult").innerHTML = (data.variants || []).map(item => `<div class="card"><strong>内容 ID ${item.id} · ${escapeHtml(item.review_status)}</strong><div class="copy">${escapeHtml(item.content)}</div><button class="good" onclick="quickFeedback(${item.id}, 'good')">好评</button><button class="bad" onclick="quickFeedback(${item.id}, 'bad')">差评</button></div>`).join("");
      }, "剧本杀文案生成成功。");
    }

    function quickFeedback(id, rating) {
      localStorage.setItem("pendingFeedbackContentId", String(id));
      localStorage.setItem("pendingFeedbackRating", rating);
      window.location.href = "/ui/feedback";
    }

    async function submitFeedback() {
      return withButton("submitFeedbackBtn", "正在提交反馈...", async () => {
        requireFields(["feedbackContentId", "feedbackRating"]);
        const payload = {rating:valueOf("feedbackRating"), reason_tags:tags("feedbackTags"), comment:valueOf("feedbackComment") || null, edited_content:valueOf("editedContent") || null};
        await request(`/api/v1/generated-contents/${valueOf("feedbackContentId")}/feedback`, {method:"POST", body:JSON.stringify(payload)});
      }, "反馈提交成功。请到“记忆审核”查看候选记忆。");
    }

    async function loadMemories() {
      return withButton("loadMemoriesBtn", "正在刷新记忆...", async () => {
        const assistant = valueOf("memoryAssistantId");
        const expert = valueOf("memoryExpertId");
        const base = `${assistant ? `&assistant_id=${assistant}` : ""}${expert ? `&expert_id=${expert}` : ""}`;
        const candidate = await request(`/api/v1/admin/memories/governance?status=candidate${base}`);
        const active = await request(`/api/v1/memories?status=active${base}`);
        const rejected = await request(`/api/v1/memories?status=rejected${base}`);
        const disabled = await request(`/api/v1/memories?status=disabled${base}`);
        const archived = await request(`/api/v1/memories?status=archived${base}`);
        const deleted = await request(`/api/v1/memories?status=deleted${base}`);
        renderMemoryList("candidateMemoryList", candidate);
        renderMemoryList("activeMemoryList", active);
        renderMemoryList("inactiveMemoryList", rejected.concat(disabled, archived, deleted));
      }, "记忆已刷新。");
    }

    function renderMemoryList(id, items) {
      const node = document.getElementById(id);
      if (!node) return;
      node.innerHTML = items.map(item => {
        let actions = "";
        if (item.status === "candidate") actions = `<button class="good" onclick="transitionMemory(${item.id}, 'approve')">批准</button><button class="secondary" onclick="editApproveMemory(${item.id})">编辑后批准</button><button class="secondary" onclick="mergeMemory(${item.id})">合并</button><button class="bad" onclick="transitionMemory(${item.id}, 'reject')">拒绝</button><button class="warn" onclick="transitionMemory(${item.id}, 'disable')">停用</button>`;
        if (item.status === "active") actions = `<button class="warn" onclick="transitionMemory(${item.id}, 'disable')">停用</button>`;
        if (item.status !== "deleted") actions += `<button class="secondary" onclick="transitionMemory(${item.id}, 'archive')">归档</button><button class="bad" onclick="transitionMemory(${item.id}, 'delete')">删除</button>`;
        if (item.status === "deleted" || item.status === "archived") actions += `<button class="secondary" onclick="transitionMemory(${item.id}, 'restore')">恢复为停用</button>`;
        const quality = item.quality_score === undefined ? "" : `<p><span class="badge">质量分 ${item.quality_score}/100</span> <span class="badge">建议：${escapeHtml(item.suggested_action || "-")}</span></p>`;
        const notes = (item.quality_notes || []).map(escapeHtml).join("；") || "";
        const dupes = (item.duplicate_warnings || []).map(w => `#${w.memory_id} ${w.reason}`).join("；") || "-";
        const conflicts = (item.conflict_warnings || []).map(w => `#${w.memory_id} ${w.reason}`).join("；") || "-";
        const risks = (item.risk_warnings || []).map(escapeHtml).join("；") || "-";
        const governance = quality ? `${quality}<p>${escapeHtml(item.impact_preview || "")}</p><p class="muted">${escapeHtml(notes)}</p><p class="muted">重复：${escapeHtml(dupes)}<br>冲突：${escapeHtml(conflicts)}<br>风险：${risks}</p>` : "";
        return `<div class="card"><strong>记忆 ID ${item.id} · ${escapeHtml(item.memory_type)} · ${escapeHtml(item.status)}</strong><p>${escapeHtml(item.content)}</p><p>助手：${item.assistant_id || "全局"} · 专家：${item.expert_id || "-"} · 层级：${escapeHtml(item.scope)} · 置信度：${item.confidence} · 证据数：${item.evidence_count}</p>${governance}${actions}</div>`;
      }).join("") || "<p class='muted'>暂无记忆。</p>";
    }

    async function transitionMemory(id, action) {
      return withButton("loadMemoriesBtn", "正在更新记忆状态...", async () => {
        await request(`/api/v1/memories/${id}/review`, {method:"POST", body:JSON.stringify({action})});
        await loadMemories();
      }, "记忆状态已更新。");
    }

    async function editApproveMemory(id) {
      const content = window.prompt("请输入编辑后要启用的记忆内容");
      if (!content) return;
      return withButton("loadMemoriesBtn", "正在编辑并批准...", async () => {
        await request(`/api/v1/memories/${id}/review`, {method:"POST", body:JSON.stringify({action:"edit_approve", content, note:"testing console edit approve"})});
        await loadMemories();
      }, "记忆已编辑并启用。");
    }

    async function mergeMemory(id) {
      const target = window.prompt("请输入要合并到的目标记忆 ID");
      if (!target) return;
      return withButton("loadMemoriesBtn", "正在合并记忆...", async () => {
        await request(`/api/v1/memories/${id}/review`, {method:"POST", body:JSON.stringify({action:"merge", merge_target_id:Number(target), note:"testing console merge"})});
        await loadMemories();
      }, "记忆已合并。");
    }

    function valueOf(id) {
      const node = document.getElementById(id);
      return node ? String(node.value || "").trim() : "";
    }

    async function loadTraining() {
      return withButton("loadTrainingBtn", "正在刷新训练面板...", async () => {
        requireFields(["trainingAssistantId"]);
        const data = await request(`/api/v1/admin/assistants/${valueOf("trainingAssistantId")}/training`);
        renderTraining(data);
      }, "训练面板已刷新。");
    }

    function renderTraining(data) {
      const node = document.getElementById("trainingPanel");
      if (!node) return;
      const counts = data.counts || {};
      const stats = Object.entries(counts).map(([k,v]) => `<div class="stat"><strong>${v}</strong><span>${escapeHtml(k)}</span></div>`).join("");
      const memories = (data.top_memories || []).map(item => `<div class="card"><strong>记忆 ID ${item.id} · ${escapeHtml(item.memory_type)} · ${escapeHtml(item.scope)}</strong><p>${escapeHtml(item.content)}</p><p>专家：${item.expert_id || "-"} · 置信度：${item.confidence} · 证据数：${item.evidence_count}</p></div>`).join("") || "<p class='muted'>暂无已启用记忆。先投喂案例并批准候选记忆。</p>";
      const generations = (data.recent_generations || []).map(item => `<div class="card"><strong>生成任务 ${item.id} · ${escapeHtml(item.content_type)} · ${escapeHtml(item.status)}</strong><p>专家：${item.writing_expert_id || "-"} · 主题：${escapeHtml(String(item.topic || "-"))}</p><p>使用记忆：${(item.memory_ids || []).join(", ") || "-"}</p></div>`).join("") || "<p class='muted'>暂无生成记录。</p>";
      const usage = (data.memory_usage || []).map(item => `<span class="badge">记忆 ${item.memory_id}: ${item.use_count} 次</span>`).join("") || "<span class='muted'>暂无记忆使用记录。</span>";
      const diversity = data.diversity || {};
      const repeatedTitles = (diversity.repeated_title_patterns || []).map(item => `<span class="badge">${escapeHtml(item.pattern)} × ${item.count}</span>`).join("") || "<span class='muted'>暂无重复标题模式。</span>";
      const repeatedOpenings = (diversity.repeated_opening_patterns || []).map(item => `<span class="badge">${escapeHtml(item.pattern)} × ${item.count}</span>`).join("") || "<span class='muted'>暂无重复开头模式。</span>";
      const structures = (diversity.common_structure_signatures || []).map(item => `<span class="badge">${escapeHtml(String(item[0]))}: ${item[1]}</span>`).join("") || "<span class='muted'>暂无结构统计。</span>";
      const coverage = Object.entries(data.dimension_coverage || {}).map(([key,value]) => `<span class="badge">${escapeHtml(key)}: ${value}</span>`).join("") || "<span class='muted'>暂无已启用维度。</span>";
      const effectiveness = (data.memory_effectiveness || []).map(item => `<div class="card"><strong>记忆 ${item.memory_id}</strong><p>使用 ${item.use_count} 次 · 好评 ${item.good_count} · 差评 ${item.bad_count} · 人工修改 ${item.edited_count}</p></div>`).join("") || "<p class='muted'>暂无记忆效果数据。</p>";
      const recommendations = (data.training_recommendations || []).map(item => `<li>${escapeHtml(item)}</li>`).join("") || "<li>当前没有新的训练建议。</li>";
      node.innerHTML = `
        <div class="notice"><strong>${escapeHtml(data.assistant_name)}</strong> · ${escapeHtml(data.platform)} · 状态：${escapeHtml(data.status)} · 训练阶段：${escapeHtml(data.training_status)} · 训练分：${data.readiness_score}/100</div>
        <div class="stats">${stats}</div>
        <h3>已启用核心记忆</h3>${memories}
        <h3>最近生成</h3>${generations}
        <h3>记忆使用次数</h3><p>${usage}</p>
        <h3>训练维度覆盖</h3><p>${coverage}</p>
        <h3>记忆效果</h3>${effectiveness}
        <h3>训练建议</h3><ul>${recommendations}</ul>
        <h3>去同质化观察</h3>
        <p>重复标题模式：${repeatedTitles}</p>
        <p>重复开头模式：${repeatedOpenings}</p>
        <p>常见结构签名：${structures}</p>
      `;
    }

    async function loadTrash() {
      return withButton("loadTrashBtn", "正在刷新回收站...", async () => {
        const [archivedAssistants, deletedAssistants, archivedExperts, deletedExperts, archivedCases, deletedCases, archivedMemories, deletedMemories] = await Promise.all([
          request("/api/v1/assistants?status=archived"),
          request("/api/v1/assistants?status=deleted"),
          request("/api/v1/experts?status=archived"),
          request("/api/v1/experts?status=deleted"),
          request("/api/v1/cases?status=archived"),
          request("/api/v1/cases?status=deleted"),
          request("/api/v1/memories?status=archived"),
          request("/api/v1/memories?status=deleted"),
        ]);
        renderTrashCards("trashAssistants", archivedAssistants.concat(deletedAssistants), "assistants", item => `${item.name} · ${item.platform}`);
        renderTrashCards("trashExperts", archivedExperts.concat(deletedExperts), "experts", item => `${item.name} · ${item.expert_type}`);
        renderTrashCards("trashCases", archivedCases.concat(deletedCases), "cases", item => `${item.title} · ${item.memory_scope}`);
        renderTrashCards("trashMemories", archivedMemories.concat(deletedMemories), "memories", item => `${item.memory_type} · ${item.scope}`);
      }, "回收站已刷新。");
    }

    function renderTrashCards(id, items, resource, labeler) {
      const node = document.getElementById(id);
      if (!node) return;
      node.innerHTML = items.map(item => `<div class="card"><strong>ID ${item.id} · ${escapeHtml(labeler(item))}</strong><p>状态：${escapeHtml(item.status)}</p><div id="cleanup-${resource}-${item.id}" class="muted">先点“永久删除预检”确认是否能删。</div><button class="secondary" onclick="restoreTrash('${resource}', ${item.id})">恢复为停用</button><button class="secondary" onclick="previewPermanentDelete('${resource}', ${item.id})">永久删除预检</button><button class="bad" onclick="permanentDelete('${resource}', ${item.id})">永久删除</button></div>`).join("") || "<p class='muted'>暂无回收站数据。</p>";
    }

    async function restoreTrash(resource, id) {
      return withButton("loadTrashBtn", "正在恢复...", async () => {
        await request(`/api/v1/${resource}/${id}/restore`, {method:"POST", body:"{}"});
        await loadTrash();
      }, "已恢复为停用状态。");
    }

    async function previewPermanentDelete(resource, id) {
      return withButton("loadTrashBtn", "正在检查依赖...", async () => {
        const data = await request(`/api/v1/cleanup/${resource}/${id}/preview`);
        const node = document.getElementById(`cleanup-${resource}-${id}`);
        const deps = (data.dependencies || []).map(item => `${item.name}: ${item.count}`).join("；") || "无依赖";
        if (node) node.innerHTML = `${data.can_permanently_delete ? "可以永久删除" : "不能永久删除"}<br>依赖：${escapeHtml(deps)}`;
      }, "依赖检查完成。");
    }

    async function permanentDelete(resource, id) {
      return withButton("loadTrashBtn", "正在执行永久删除...", async () => {
        const confirmation = window.prompt("永久删除不可恢复。请输入确认词：永久删除");
        if (confirmation !== "永久删除") throw new Error("确认词不正确，已取消。");
        await request(`/api/v1/cleanup/${resource}/${id}/permanent-delete`, {method:"POST", body:JSON.stringify({confirmation, reason:"manual recycle bin cleanup"})});
        await loadTrash();
      }, "永久删除完成。");
    }

    if (page === "feedback") {
      const pendingId = localStorage.getItem("pendingFeedbackContentId");
      const pendingRating = localStorage.getItem("pendingFeedbackRating");
      window.addEventListener("load", () => {
        if (pendingId && document.getElementById("feedbackContentId")) document.getElementById("feedbackContentId").value = pendingId;
        if (pendingRating && document.getElementById("feedbackRating")) document.getElementById("feedbackRating").value = pendingRating;
      });
    }
  </script>
</body>
</html>
"""
