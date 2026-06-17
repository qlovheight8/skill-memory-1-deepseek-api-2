# ruff: noqa: E501
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.version import __version__

router = APIRouter(tags=["ui"])


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
@router.get("/ui", response_class=HTMLResponse, include_in_schema=False)
def dashboard_ui() -> HTMLResponse:
    return HTMLResponse(HTML.replace("__VERSION__", __version__))


HTML = r"""
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>写作助手测试后台</title>
  <style>
    :root { --bg:#f6f7fb; --card:#fff; --text:#1f2937; --muted:#6b7280; --line:#e5e7eb; --brand:#4f46e5; --ok:#047857; --bad:#b91c1c; --warn:#b45309; }
    * { box-sizing:border-box; }
    body { margin:0; background:var(--bg); color:var(--text); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif; }
    header { padding:24px 28px; color:white; background:linear-gradient(135deg,#312e81,#4f46e5); }
    header h1 { margin:0 0 8px; font-size:26px; }
    header p { margin:0; opacity:.9; }
    main { display:grid; grid-template-columns:260px minmax(0,1fr); gap:18px; padding:18px; }
    nav, section { background:var(--card); border:1px solid var(--line); border-radius:14px; box-shadow:0 8px 24px rgba(15,23,42,.05); }
    nav { align-self:start; position:sticky; top:18px; padding:14px; }
    nav a { display:block; padding:10px 12px; color:var(--text); text-decoration:none; border-radius:10px; font-size:14px; }
    nav a:hover { background:#eef2ff; color:#3730a3; }
    .content { display:grid; gap:18px; }
    section { padding:18px; }
    h2 { margin:0 0 12px; font-size:20px; }
    h3 { margin:16px 0 8px; font-size:16px; }
    label { display:block; margin:10px 0 6px; color:var(--muted); font-size:13px; }
    input, textarea, select { width:100%; padding:10px 11px; border:1px solid var(--line); border-radius:10px; font:inherit; }
    textarea { min-height:90px; resize:vertical; }
    button { border:0; border-radius:10px; padding:10px 14px; background:var(--brand); color:white; cursor:pointer; font-weight:600; margin:10px 8px 0 0; }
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
    .badge { display:inline-block; padding:3px 8px; border-radius:999px; background:#eef2ff; color:#3730a3; font-size:12px; margin:0 4px 4px 0; }
    .copy { white-space:pre-wrap; line-height:1.7; background:#f9fafb; border-radius:10px; padding:12px; }
    .result { white-space:pre-wrap; background:#0f172a; color:#e5e7eb; border-radius:12px; padding:12px; overflow:auto; max-height:380px; }
    @media (max-width:900px) { main { grid-template-columns:1fr; } nav { position:static; } .grid,.stats { grid-template-columns:1fr; } }
  </style>
</head>
<body>
  <header>
    <h1>写作助手测试后台</h1>
    <p>剧本杀文案智能体测试后台 · v__VERSION__ · 助手、专家、案例、记忆和文章生成的极简真人测试页</p>
  </header>
  <main>
    <nav>
      <a href="#settings">1. 连接设置</a>
      <a href="#dashboard">2. 看板</a>
      <a href="#assistants">3. 助手管理</a>
      <a href="#experts">4. 专家管理</a>
      <a href="#cases">5. 案例投喂</a>
      <a href="#article">6. 通用文章生成</a>
      <a href="#script">7. 剧本杀分支</a>
      <a href="#feedback">8. 反馈成长</a>
      <a href="#memories">9. 记忆审核</a>
    </nav>
    <div class="content">
      <section id="settings">
        <h2>1. 连接设置</h2>
        <div class="notice">如果 `.env` 没有配置 `APP_API_KEY`，这里可以留空；如果配置了，把密钥填在这里。</div>
        <label>API Key</label>
        <input id="apiKey" type="password" placeholder="可留空，或填写 APP_API_KEY" />
        <button onclick="saveApiKey()">保存</button>
        <button class="secondary" onclick="clearApiKey()">清空</button>
        <p id="apiKeyStatus" class="muted"></p>
      </section>

      <section id="dashboard">
        <h2>2. 看板</h2>
        <button onclick="loadDashboard()">刷新看板</button>
        <div id="stats" class="stats"></div>
      </section>

      <section id="assistants">
        <h2>3. 助手管理</h2>
        <div class="grid">
          <div><label>助手名称</label><input id="assistantName" placeholder="例如：今日头条新闻助手" /></div>
          <div><label>平台</label><input id="assistantPlatform" placeholder="toutiao / baijiahao / wechat_mp / script_kill" /></div>
          <div><label>默认字数</label><input id="assistantWordCount" type="number" value="1200" /></div>
          <div><label>目标读者</label><input id="assistantAudience" placeholder="例如：关心本地生活和AI工具的普通读者" /></div>
        </div>
        <label>助手整体风格</label><textarea id="assistantStyle" placeholder="例如：观点明确，信息密度高，段落短，适合信息流阅读。"></textarea>
        <label>禁忌规则，英文逗号分隔</label><input id="assistantForbidden" placeholder="标题党过度,虚假承诺,绝对化表达" />
        <button onclick="createAssistant()">创建助手</button>
        <button class="secondary" onclick="loadAssistants()">刷新助手</button>
        <h3>当前助手</h3>
        <select id="currentAssistantId" onchange="syncAssistantSelection()"></select>
        <div id="assistantList"></div>
      </section>

      <section id="experts">
        <h2>4. 专家管理</h2>
        <div class="notice">专家必须挂在某个助手下面。例如“今日头条新闻助手”下面可以有“热点新闻评论专家”“搞笑解读专家”。</div>
        <div class="grid">
          <div><label>所属助手</label><select id="expertAssistantId"></select></div>
          <div><label>专家名称</label><input id="expertName" placeholder="例如：热点新闻评论专家" /></div>
          <div><label>专家类型</label><input id="expertType" placeholder="news_commentary / comedy / emotional" /></div>
          <div><label>状态</label><select id="expertStatus"><option value="active">active</option><option value="disabled">disabled</option></select></div>
        </div>
        <label>专家风格</label><textarea id="expertStyle" placeholder="例如：开头先给判断，再补背景，最后给普通读者可理解的影响。"></textarea>
        <label>结构规则，英文逗号分隔</label><input id="expertStructure" placeholder="先结论,讲背景,讲影响,给建议" />
        <label>禁忌规则，英文逗号分隔</label><input id="expertForbidden" placeholder="未经证实不下结论,不夸大恐慌" />
        <button onclick="createExpert()">创建专家</button>
        <button class="secondary" onclick="loadExperts()">刷新专家</button>
        <h3>数据库专家</h3>
        <select id="currentExpertId" onchange="syncExpertSelection()"></select>
        <div id="expertList"></div>
      </section>

      <section id="cases">
        <h2>5. 案例投喂</h2>
        <div class="notice">选择“助手级”会影响该助手下所有专家；选择“专家级”只影响当前专家。提炼出的记忆默认是候选，需要人工批准后才会参与生成。</div>
        <div class="grid">
          <div><label>所属助手</label><select id="caseAssistantId"></select></div>
          <div><label>投喂层级</label><select id="caseScope" onchange="toggleCaseExpert()"><option value="assistant">助手级</option><option value="expert">专家级</option><option value="global">全局</option></select></div>
          <div><label>所属专家</label><select id="caseExpertId"></select></div>
          <div><label>平台</label><input id="casePlatform" placeholder="toutiao / baijiahao / wechat_mp" /></div>
        </div>
        <label>案例标题</label><input id="caseTitle" placeholder="例如：头条高赞新闻评论案例" />
        <label>案例标签，英文逗号分隔</label><input id="caseTags" placeholder="热点,新闻,观点" />
        <label>案例质量分 0-10</label><input id="caseQuality" type="number" value="9" />
        <label>案例正文</label><textarea id="caseContent" placeholder="把优秀文章或你认可的风格案例粘贴到这里。"></textarea>
        <button onclick="createCase()">保存案例</button>
        <button onclick="createCaseAndExtract()">保存并提炼候选记忆</button>
        <button class="secondary" onclick="loadCases()">刷新案例</button>
        <div id="caseList"></div>
      </section>

      <section id="article">
        <h2>6. 通用文章生成</h2>
        <div class="grid">
          <div><label>助手</label><select id="articleAssistantId"></select></div>
          <div><label>专家</label><select id="articleExpertId"></select></div>
          <div><label>规定字数</label><input id="articleWordCount" type="number" value="1200" /></div>
          <div><label>联网搜索</label><select id="articleAllowSearch"><option value="false">不联网</option><option value="true">允许联网</option></select></div>
        </div>
        <label>标题或主题</label><input id="articleTopic" placeholder="例如：AI写作工具进入本地生活行业" />
        <label>补充要求</label><textarea id="articleRequirements" placeholder="例如：今日头条风格，先给观点，再讲3个影响，结尾引导评论。"></textarea>
        <button onclick="generateArticle()">生成标题与文章</button>
        <div id="articleResult"></div>
      </section>

      <section id="script">
        <h2>7. 剧本杀分支</h2>
        <div class="notice">这一块保留旧能力：创建剧本资料，然后生成抖音风格剧本杀文案。</div>
        <div class="grid">
          <div><label>剧本名</label><input id="scriptName" placeholder="例如：童话镇" /></div>
          <div><label>标签，英文逗号分隔</label><input id="scriptTags" placeholder="情感,沉浸" /></div>
        </div>
        <label>一句话简介</label><textarea id="scriptSummary"></textarea>
        <button onclick="createScript()">创建剧本</button>
        <div class="grid">
          <div><label>剧本 ID</label><input id="materialScriptId" placeholder="创建剧本后自动填入" /></div>
          <div><label>资料类型</label><select id="spoilerLevel"><option value="public">公开资料</option><option value="spoiler">剧透资料</option><option value="internal">内部资料</option></select></div>
        </div>
        <label>资料标题</label><input id="materialTitle" value="测试资料" />
        <label>资料内容</label><textarea id="materialContent"></textarea>
        <button onclick="addMaterial()">添加资料</button>
        <div class="grid">
          <div><label>剧本名</label><input id="genScriptName" placeholder="例如：童话镇" /></div>
          <div><label>旧专家</label><select id="legacyExpertId"><option value="">自动</option><option value="emotion">情感</option><option value="horror">恐怖</option><option value="comedy">搞笑</option><option value="reasoning">推理</option><option value="general">通用</option></select></div>
        </div>
        <label>生成要求</label><textarea id="legacyInstruction" placeholder="帮我写《童话镇》的抖音风格文案。"></textarea>
        <button onclick="generateLegacyCopy()">生成剧本杀文案</button>
        <div id="legacyResult"></div>
      </section>

      <section id="feedback">
        <h2>8. 反馈成长</h2>
        <div class="grid">
          <div><label>内容 ID</label><input id="feedbackContentId" placeholder="生成结果里的 content_id" /></div>
          <div><label>评分</label><select id="feedbackRating"><option value="good">好评</option><option value="neutral">中性</option><option value="bad">差评</option></select></div>
        </div>
        <label>原因标签，英文逗号分隔</label><input id="feedbackTags" placeholder="开头好,观点强,太长,语气不符" />
        <label>评论</label><textarea id="feedbackComment"></textarea>
        <label>人工修改版，可选</label><textarea id="editedContent" placeholder="如果你改了一版，贴在这里，系统会提炼候选记忆。"></textarea>
        <button onclick="submitFeedback()">提交反馈</button>
      </section>

      <section id="memories">
        <h2>9. 记忆审核</h2>
        <button onclick="loadCandidateMemories()">刷新候选记忆</button>
        <div id="memoryList"></div>
      </section>

      <section>
        <h2>请求日志</h2>
        <pre id="log" class="result">等待操作...</pre>
      </section>
    </div>
  </main>
  <script>
    let assistants = [];
    let experts = [];

    function init() {
      document.getElementById("apiKey").value = localStorage.getItem("scriptCopywriterApiKey") || "";
      updateApiKeyStatus();
      loadDashboard();
      loadAssistants();
    }

    function headers() {
      const key = localStorage.getItem("scriptCopywriterApiKey");
      const result = {"Content-Type": "application/json"};
      if (key) result["X-API-Key"] = key;
      return result;
    }

    async function request(path, options = {}) {
      const response = await fetch(path, {...options, headers: {...headers(), ...(options.headers || {})}});
      const text = await response.text();
      let data;
      try { data = text ? JSON.parse(text) : null; } catch { data = text; }
      log(`${options.method || "GET"} ${path}\n状态：${response.status}\n${JSON.stringify(data, null, 2)}`);
      if (!response.ok) throw new Error(`请求失败：${response.status}`);
      return data;
    }

    function log(value) { document.getElementById("log").textContent = value; }
    function saveApiKey() { localStorage.setItem("scriptCopywriterApiKey", document.getElementById("apiKey").value.trim()); updateApiKeyStatus(); }
    function clearApiKey() { localStorage.removeItem("scriptCopywriterApiKey"); document.getElementById("apiKey").value = ""; updateApiKeyStatus(); }
    function updateApiKeyStatus() { document.getElementById("apiKeyStatus").textContent = localStorage.getItem("scriptCopywriterApiKey") ? "已保存 API Key。" : "当前未填写 API Key。"; }
    function tags(id) { return document.getElementById(id).value.split(",").map(x => x.trim()).filter(Boolean); }
    function escapeHtml(value) { return String(value ?? "").replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch])); }
    function selectedAssistantId() { const v = document.getElementById("currentAssistantId").value; return v ? Number(v) : null; }
    function selectedExpertId() { const v = document.getElementById("currentExpertId").value; return v ? Number(v) : null; }

    async function loadDashboard() {
      try {
        const data = await request("/api/v1/admin/dashboard");
        const counts = data.counts || {};
        document.getElementById("stats").innerHTML = Object.entries(counts).map(([k,v]) => `<div class="stat"><strong>${v}</strong><span>${escapeHtml(k)}</span></div>`).join("");
      } catch (error) {
        document.getElementById("stats").innerHTML = `<p class="muted">${escapeHtml(error.message)}</p>`;
      }
    }

    async function createAssistant() {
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
      await loadDashboard();
    }

    async function loadAssistants(preferredId = null) {
      assistants = await request("/api/v1/assistants");
      const options = [`<option value="">请选择助手</option>`].concat(assistants.map(item => `<option value="${item.id}">ID ${item.id} · ${escapeHtml(item.name)} · ${escapeHtml(item.platform)}</option>`)).join("");
      ["currentAssistantId","expertAssistantId","caseAssistantId","articleAssistantId"].forEach(id => {
        const node = document.getElementById(id);
        const previous = preferredId || node.value;
        node.innerHTML = options;
        if (previous) node.value = String(previous);
      });
      renderAssistants();
      await loadExperts();
      await loadCases();
      await loadCandidateMemories();
    }

    function renderAssistants() {
      document.getElementById("assistantList").innerHTML = assistants.map(item => `<div class="card"><strong>ID ${item.id} · ${escapeHtml(item.name)}</strong><p>平台：${escapeHtml(item.platform)} · 默认字数：${item.default_word_count}</p><p>${escapeHtml(item.style_profile || "未设置风格")}</p><button class="secondary" onclick="selectAssistant(${item.id})">选择</button></div>`).join("") || "<p class='muted'>暂无助手。</p>";
    }

    function selectAssistant(id) {
      ["currentAssistantId","expertAssistantId","caseAssistantId","articleAssistantId"].forEach(field => document.getElementById(field).value = String(id));
      syncAssistantSelection();
    }

    async function syncAssistantSelection() {
      const id = selectedAssistantId();
      ["expertAssistantId","caseAssistantId","articleAssistantId"].forEach(field => { if (id) document.getElementById(field).value = String(id); });
      await loadExperts();
      await loadCases();
      await loadCandidateMemories();
    }

    async function createExpert() {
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
      await loadDashboard();
    }

    async function loadExperts(preferredId = null) {
      const assistantId = selectedAssistantId() || document.getElementById("expertAssistantId").value;
      const suffix = assistantId ? `?assistant_id=${assistantId}` : "";
      experts = await request(`/api/v1/experts${suffix}`);
      const options = [`<option value="">请选择专家</option>`].concat(experts.map(item => `<option value="${item.id}">ID ${item.id} · ${escapeHtml(item.name)} · ${escapeHtml(item.expert_type)}</option>`)).join("");
      ["currentExpertId","caseExpertId","articleExpertId"].forEach(id => {
        const node = document.getElementById(id);
        const previous = preferredId || node.value;
        node.innerHTML = options;
        if (previous) node.value = String(previous);
      });
      document.getElementById("expertList").innerHTML = experts.map(item => `<div class="card"><strong>ID ${item.id} · ${escapeHtml(item.name)}</strong><p>助手 ID：${item.assistant_id} · 类型：${escapeHtml(item.expert_type)} · 状态：${escapeHtml(item.status)}</p><p>${escapeHtml(item.style_profile || "未设置风格")}</p></div>`).join("") || "<p class='muted'>当前助手暂无专家。</p>";
    }

    function syncExpertSelection() {
      const id = selectedExpertId();
      ["caseExpertId","articleExpertId"].forEach(field => { if (id) document.getElementById(field).value = String(id); });
    }

    function toggleCaseExpert() {
      if (document.getElementById("caseScope").value !== "expert") document.getElementById("caseExpertId").value = "";
    }

    function casePayload() {
      const scope = document.getElementById("caseScope").value;
      return {
        assistant_id: document.getElementById("caseAssistantId").value ? Number(document.getElementById("caseAssistantId").value) : null,
        expert_id: scope === "expert" && document.getElementById("caseExpertId").value ? Number(document.getElementById("caseExpertId").value) : null,
        memory_scope: scope,
        title: document.getElementById("caseTitle").value.trim(),
        content: document.getElementById("caseContent").value.trim(),
        platform: document.getElementById("casePlatform").value.trim() || "custom",
        script_tags: tags("caseTags"),
        quality_score: document.getElementById("caseQuality").value ? Number(document.getElementById("caseQuality").value) : null,
      };
    }

    async function createCase() {
      const item = await request("/api/v1/cases", {method:"POST", body:JSON.stringify(casePayload())});
      await loadCases();
      return item;
    }

    async function createCaseAndExtract() {
      const item = await createCase();
      await request(`/api/v1/cases/${item.id}/extract`, {method:"POST", body:"{}"});
      await loadCandidateMemories();
      await loadDashboard();
    }

    async function loadCases() {
      const assistantId = document.getElementById("caseAssistantId").value || selectedAssistantId();
      const suffix = assistantId ? `?assistant_id=${assistantId}` : "";
      const items = await request(`/api/v1/cases${suffix}`);
      document.getElementById("caseList").innerHTML = items.map(item => `<div class="card"><strong>ID ${item.id} · ${escapeHtml(item.title)}</strong><p>助手：${item.assistant_id || "全局"} · 专家：${item.expert_id || "-"} · 层级：${escapeHtml(item.memory_scope)}</p><button class="secondary" onclick="extractCase(${item.id})">提炼候选记忆</button></div>`).join("") || "<p class='muted'>暂无案例。</p>";
    }

    async function extractCase(id) {
      await request(`/api/v1/cases/${id}/extract`, {method:"POST", body:"{}"});
      await loadCandidateMemories();
    }

    async function generateArticle() {
      const payload = {
        assistant_id: Number(document.getElementById("articleAssistantId").value),
        expert_id: Number(document.getElementById("articleExpertId").value),
        topic: document.getElementById("articleTopic").value.trim(),
        word_count: Number(document.getElementById("articleWordCount").value || 1200),
        requirements: document.getElementById("articleRequirements").value.trim() || null,
        allow_web_search: document.getElementById("articleAllowSearch").value === "true",
      };
      const data = await request("/api/v1/articles/generate", {method:"POST", body:JSON.stringify(payload)});
      document.getElementById("feedbackContentId").value = data.content_id;
      document.getElementById("articleResult").innerHTML = `<div class="notice">任务 ID：${data.task_id} · 内容 ID：${data.content_id} · 状态：${escapeHtml(data.status)}</div><div class="card"><strong>候选标题</strong><p>${data.titles.map(escapeHtml).map(x => `<span class="badge">${x}</span>`).join("")}</p><div class="copy">${escapeHtml(data.content)}</div><button class="good" onclick="quickFeedback(${data.content_id}, 'good')">好评</button><button class="bad" onclick="quickFeedback(${data.content_id}, 'bad')">差评</button><button class="secondary" onclick="quickFeedback(${data.content_id}, 'neutral')">中性</button></div>`;
      await loadDashboard();
    }

    async function createScript() {
      const payload = {name:document.getElementById("scriptName").value.trim(), summary:document.getElementById("scriptSummary").value.trim(), tags:tags("scriptTags")};
      const item = await request("/api/v1/scripts", {method:"POST", body:JSON.stringify(payload)});
      document.getElementById("materialScriptId").value = item.id;
      document.getElementById("genScriptName").value = item.name;
    }

    async function addMaterial() {
      const id = document.getElementById("materialScriptId").value.trim();
      const payload = {content:document.getElementById("materialContent").value.trim(), spoiler_level:document.getElementById("spoilerLevel").value, source_title:document.getElementById("materialTitle").value.trim() || "测试资料", is_verified:true};
      await request(`/api/v1/scripts/${id}/materials`, {method:"POST", body:JSON.stringify(payload)});
    }

    async function generateLegacyCopy() {
      const expert = document.getElementById("legacyExpertId").value;
      const payload = {script_name:document.getElementById("genScriptName").value.trim(), platform:"douyin", user_instruction:document.getElementById("legacyInstruction").value.trim(), expert_id:expert || null, variant_count:3};
      const data = await request("/api/v1/generations", {method:"POST", body:JSON.stringify(payload)});
      document.getElementById("legacyResult").innerHTML = (data.variants || []).map(item => `<div class="card"><strong>内容 ID ${item.id} · ${escapeHtml(item.review_status)}</strong><div class="copy">${escapeHtml(item.content)}</div><button class="good" onclick="quickFeedback(${item.id}, 'good')">好评</button><button class="bad" onclick="quickFeedback(${item.id}, 'bad')">差评</button></div>`).join("");
    }

    function quickFeedback(id, rating) {
      document.getElementById("feedbackContentId").value = id;
      document.getElementById("feedbackRating").value = rating;
      location.hash = "#feedback";
    }

    async function submitFeedback() {
      const id = document.getElementById("feedbackContentId").value.trim();
      const payload = {rating:document.getElementById("feedbackRating").value, reason_tags:tags("feedbackTags"), comment:document.getElementById("feedbackComment").value.trim() || null, edited_content:document.getElementById("editedContent").value.trim() || null};
      await request(`/api/v1/generated-contents/${id}/feedback`, {method:"POST", body:JSON.stringify(payload)});
      await loadCandidateMemories();
      await loadDashboard();
    }

    async function loadCandidateMemories() {
      const assistantId = selectedAssistantId();
      const suffix = assistantId ? `&assistant_id=${assistantId}` : "";
      const items = await request(`/api/v1/memories?status=candidate${suffix}`);
      document.getElementById("memoryList").innerHTML = items.map(item => `<div class="card"><strong>记忆 ID ${item.id} · ${escapeHtml(item.memory_type)}</strong><p>${escapeHtml(item.content)}</p><p>助手：${item.assistant_id || "全局"} · 专家：${item.expert_id || "-"} · 层级：${escapeHtml(item.scope)} · 置信度：${item.confidence}</p><button class="good" onclick="transitionMemory(${item.id}, 'approve')">批准</button><button class="bad" onclick="transitionMemory(${item.id}, 'reject')">拒绝</button><button class="warn" onclick="transitionMemory(${item.id}, 'disable')">停用</button></div>`).join("") || "<p class='muted'>暂无候选记忆。</p>";
    }

    async function transitionMemory(id, action) {
      await request(`/api/v1/memories/${id}/${action}`, {method:"POST", body:"{}"});
      await loadCandidateMemories();
    }

    window.addEventListener("load", init);
  </script>
</body>
</html>
"""
