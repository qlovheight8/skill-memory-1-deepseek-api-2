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
  <title>剧本杀文案智能体测试后台</title>
  <style>
    :root {
      --bg: #f6f7fb;
      --card: #ffffff;
      --text: #1f2937;
      --muted: #6b7280;
      --line: #e5e7eb;
      --brand: #4f46e5;
      --brand-dark: #3730a3;
      --ok: #047857;
      --bad: #b91c1c;
      --warn: #b45309;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", sans-serif;
    }
    header {
      padding: 24px 28px;
      background: linear-gradient(135deg, #312e81, #4f46e5);
      color: white;
    }
    header h1 { margin: 0 0 8px; font-size: 26px; }
    header p { margin: 0; opacity: .88; }
    main {
      display: grid;
      grid-template-columns: 280px minmax(0, 1fr);
      gap: 18px;
      padding: 18px;
    }
    nav, section {
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 14px;
      box-shadow: 0 8px 24px rgba(15, 23, 42, .05);
    }
    nav {
      align-self: start;
      position: sticky;
      top: 18px;
      padding: 14px;
    }
    nav a {
      display: block;
      padding: 10px 12px;
      color: var(--text);
      text-decoration: none;
      border-radius: 10px;
      font-size: 14px;
    }
    nav a:hover { background: #eef2ff; color: var(--brand-dark); }
    .content {
      display: grid;
      gap: 18px;
    }
    section { padding: 18px; }
    h2 { margin: 0 0 12px; font-size: 20px; }
    h3 { margin: 16px 0 10px; font-size: 16px; }
    label {
      display: block;
      margin: 10px 0 6px;
      color: var(--muted);
      font-size: 13px;
    }
    input, textarea, select {
      width: 100%;
      padding: 10px 11px;
      border: 1px solid var(--line);
      border-radius: 10px;
      background: white;
      color: var(--text);
      font: inherit;
    }
    textarea { min-height: 90px; resize: vertical; }
    button {
      border: 0;
      border-radius: 10px;
      padding: 10px 14px;
      background: var(--brand);
      color: white;
      cursor: pointer;
      font-weight: 600;
      margin: 10px 8px 0 0;
    }
    button:hover { background: var(--brand-dark); }
    button.secondary { background: #e5e7eb; color: var(--text); }
    button.good { background: var(--ok); }
    button.bad { background: var(--bad); }
    button.warn { background: var(--warn); }
    .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
    .stats { display: grid; grid-template-columns: repeat(5, minmax(120px, 1fr)); gap: 10px; }
    .stat {
      padding: 14px;
      border-radius: 12px;
      background: #f9fafb;
      border: 1px solid var(--line);
    }
    .stat strong { display: block; font-size: 22px; margin-bottom: 4px; }
    .muted { color: var(--muted); font-size: 13px; }
    .result {
      white-space: pre-wrap;
      background: #0f172a;
      color: #e5e7eb;
      border-radius: 12px;
      padding: 12px;
      overflow: auto;
      max-height: 360px;
    }
    .card {
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px;
      margin: 10px 0;
      background: #fff;
    }
    .copy {
      white-space: pre-wrap;
      line-height: 1.7;
      background: #f9fafb;
      border-radius: 10px;
      padding: 12px;
    }
    .badge {
      display: inline-block;
      padding: 3px 8px;
      border-radius: 999px;
      background: #eef2ff;
      color: var(--brand-dark);
      font-size: 12px;
      margin: 0 4px 4px 0;
    }
    .notice {
      border-left: 4px solid var(--brand);
      background: #eef2ff;
      padding: 10px 12px;
      border-radius: 10px;
      color: #312e81;
      margin-bottom: 12px;
    }
    @media (max-width: 900px) {
      main { grid-template-columns: 1fr; }
      nav { position: static; }
      .grid, .stats { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <h1>剧本杀文案智能体测试后台</h1>
    <p>v__VERSION__ · 极简真人测试版 · 创建剧本、生成文案、提交反馈、审核记忆</p>
  </header>
  <main>
    <nav>
      <a href="#settings">1. 连接设置</a>
      <a href="#dashboard">2. 首页看板</a>
      <a href="#assistants">3. 助手管理</a>
      <a href="#cases">4. 案例投喂</a>
      <a href="#scripts">3. 剧本管理</a>
      <a href="#materials">4. 添加资料</a>
      <a href="#generate">5. 文案生成</a>
      <a href="#feedback">6. 反馈打分</a>
      <a href="#memories">7. 记忆审核</a>
      <a href="#experts">8. 专家预览</a>
    </nav>
    <div class="content">
      <section id="settings">
        <h2>1. 连接设置</h2>
        <div class="notice">如果 .env 没有配置 APP_API_KEY，这里可以留空。如果配置了，就把密钥填进来，页面会自动放到请求头 X-API-Key。</div>
        <label>API Key</label>
        <input id="apiKey" type="password" placeholder="可留空，或填写 .env 里的 APP_API_KEY" />
        <button onclick="saveApiKey()">保存 API Key</button>
        <button class="secondary" onclick="clearApiKey()">清空</button>
        <p class="muted" id="apiKeyStatus"></p>
      </section>

      <section id="dashboard">
        <h2>2. 首页看板</h2>
        <button onclick="loadDashboard()">刷新看板</button>
        <div class="stats" id="stats"></div>
        <h3>专家反馈信号</h3>
        <div id="expertSignals"></div>
      </section>

      <section id="assistants">
        <h2>3. 助手管理</h2>
        <div class="grid">
          <div>
            <label>助手名称</label>
            <input id="assistantName" placeholder="例如：今日头条文章写作助手" />
          </div>
          <div>
            <label>平台</label>
            <input id="assistantPlatform" placeholder="toutiao / baijiahao / wechat_mp" />
          </div>
        </div>
        <div class="grid">
          <div>
            <label>默认字数</label>
            <input id="assistantWordCount" type="number" value="1200" />
          </div>
          <div>
            <label>目标读者</label>
            <input id="assistantAudience" placeholder="例如：关注AI和副业的普通读者" />
          </div>
        </div>
        <label>风格描述</label>
        <textarea id="assistantStyle" placeholder="例如：观点鲜明，段落短，开头给冲突，适合信息流阅读。"></textarea>
        <label>禁忌表达，用英文逗号分隔</label>
        <input id="assistantForbidden" placeholder="标题党过猛,虚假承诺,绝对化表达" />
        <button onclick="createAssistant()">创建助手</button>
        <button class="secondary" onclick="loadAssistants()">刷新助手列表</button>
        <h3>当前助手</h3>
        <select id="currentAssistantId" onchange="selectAssistantFromDropdown()"></select>
        <div id="assistantList"></div>
      </section>

      <section id="scripts">
        <h2>3. 剧本管理</h2>
        <div class="grid">
          <div>
            <label>所属助手</label>
            <select id="caseAssistantId"></select>
          </div>
          <div>
            <label>剧本名</label>
            <input id="scriptName" placeholder="例如：童话镇" />
          </div>
          <div>
            <label>标签，用英文逗号分隔</label>
            <input id="scriptTags" placeholder="情感,沉浸,还原" />
          </div>
        </div>
        <label>一句话简介</label>
        <textarea id="scriptSummary" placeholder="成年人重回童话世界，面对失去、选择和告别。"></textarea>
        <button onclick="createScript()">创建剧本</button>
        <button class="secondary" onclick="loadScripts()">刷新剧本列表</button>
        <h3>剧本列表</h3>
        <div id="scriptList"></div>
      </section>

      <section id="cases">
        <h2>4. 案例投喂</h2>
        <div class="notice">这里投喂的是长期成长案例。请选择助手后再投喂，系统提炼出的候选记忆只属于这个助手。</div>
        <div class="grid">
          <div>
            <label>所属助手</label>
            <select id="feedAssistantId"></select>
          </div>
          <div>
            <label>平台</label>
            <input id="casePlatform" placeholder="toutiao / baijiahao / wechat_mp" />
          </div>
        </div>
        <label>案例标题</label>
        <input id="caseTitle" placeholder="例如：今日头条爆款案例1" />
        <label>案例标签，用英文逗号分隔</label>
        <input id="caseTags" placeholder="热点,观点,强开头" />
        <label>案例质量分 0-10</label>
        <input id="caseQuality" type="number" value="9" />
        <label>案例正文</label>
        <textarea id="caseContent" placeholder="把优秀文章或差评文章粘贴到这里。"></textarea>
        <button onclick="createCase()">保存案例</button>
        <button onclick="createCaseAndExtract()">保存并提炼候选记忆</button>
        <button class="secondary" onclick="loadCases()">刷新当前助手案例</button>
        <h3>案例列表</h3>
        <div id="caseList"></div>
      </section>

      <section id="materials">
        <h2>4. 添加资料</h2>
        <div class="grid">
          <div>
            <label>剧本 ID</label>
            <input id="materialScriptId" placeholder="从剧本列表复制 ID" />
          </div>
          <div>
            <label>资料类型</label>
            <select id="spoilerLevel">
              <option value="public">公开资料 public</option>
              <option value="spoiler">禁止剧透 spoiler</option>
              <option value="internal">内部资料 internal</option>
            </select>
          </div>
        </div>
        <label>资料标题</label>
        <input id="materialTitle" value="真人测试资料" />
        <label>资料内容</label>
        <textarea id="materialContent" placeholder="公开卖点、适合玩家、不能剧透的信息等"></textarea>
        <button onclick="addMaterial()">添加资料</button>
      </section>

      <section id="generate">
        <h2>5. 文案生成</h2>
        <div class="grid">
          <div>
            <label>写作助手</label>
            <select id="genAssistantId"></select>
          </div>
          <div>
            <label>剧本名</label>
            <input id="genScriptName" placeholder="例如：童话镇" />
          </div>
          <div>
            <label>专家</label>
            <select id="expertId">
              <option value="">自动选择</option>
              <option value="emotion">情感 emotion</option>
              <option value="horror">恐怖 horror</option>
              <option value="comedy">搞笑 comedy</option>
              <option value="reasoning">推理 reasoning</option>
              <option value="general">通用 general</option>
            </select>
          </div>
        </div>
        <label>生成要求</label>
        <textarea id="instruction" placeholder="帮我写《童话镇》的抖音风格文案，情绪克制一点，适合口播。"></textarea>
        <div class="grid">
          <div>
            <label>生成条数</label>
            <select id="variantCount">
              <option value="3">3 条</option>
              <option value="1">1 条</option>
              <option value="5">5 条</option>
            </select>
          </div>
          <div>
            <label>联网搜索</label>
            <select id="allowSearch">
              <option value="false">不联网</option>
              <option value="true">允许联网</option>
            </select>
          </div>
        </div>
        <button onclick="generateCopy()">生成文案</button>
        <h3>生成结果</h3>
        <div id="generationResult"></div>
      </section>

      <section id="feedback">
        <h2>6. 反馈打分</h2>
        <p class="muted">生成文案后，每条结果下面都有“好评/差评/中性”按钮。也可以在这里手动填写内容 ID。</p>
        <div class="grid">
          <div>
            <label>内容 ID</label>
            <input id="feedbackContentId" placeholder="generated content id" />
          </div>
          <div>
            <label>评分</label>
            <select id="feedbackRating">
              <option value="good">好评 good</option>
              <option value="neutral">中性 neutral</option>
              <option value="bad">差评 bad</option>
            </select>
          </div>
        </div>
        <label>原因标签，用英文逗号分隔</label>
        <input id="feedbackTags" placeholder="开头有吸引力,不剧透,符合店铺风格" />
        <label>评论</label>
        <textarea id="feedbackComment" placeholder="这条为什么好/不好"></textarea>
        <label>人工修改版，可选</label>
        <textarea id="editedContent" placeholder="如果你改了一版，贴在这里，系统会提炼候选记忆"></textarea>
        <button onclick="submitFeedback()">提交反馈</button>
      </section>

      <section id="memories">
        <h2>7. 记忆审核</h2>
        <button onclick="loadCandidateMemories()">刷新候选记忆</button>
        <div id="memoryList"></div>
      </section>

      <section id="experts">
        <h2>8. 专家预览</h2>
        <button onclick="loadExperts()">查看专家列表</button>
        <div id="expertList"></div>
      </section>

      <section>
        <h2>请求日志</h2>
        <pre class="result" id="log">等待操作...</pre>
      </section>
    </div>
  </main>
  <script>
    const apiKeyInput = document.getElementById("apiKey");
    const apiKeyStatus = document.getElementById("apiKeyStatus");
    let latestVariants = [];
    let assistants = [];

    function init() {
      apiKeyInput.value = localStorage.getItem("scriptCopywriterApiKey") || "";
      updateApiKeyStatus();
      loadAssistants();
      loadDashboard();
      loadScripts();
      loadCases();
      loadCandidateMemories();
    }

    function headers() {
      const key = localStorage.getItem("scriptCopywriterApiKey");
      const value = {"Content-Type": "application/json"};
      if (key) value["X-API-Key"] = key;
      return value;
    }

    function saveApiKey() {
      localStorage.setItem("scriptCopywriterApiKey", apiKeyInput.value.trim());
      updateApiKeyStatus();
    }

    function clearApiKey() {
      localStorage.removeItem("scriptCopywriterApiKey");
      apiKeyInput.value = "";
      updateApiKeyStatus();
    }

    function updateApiKeyStatus() {
      const key = localStorage.getItem("scriptCopywriterApiKey");
      apiKeyStatus.textContent = key ? "已保存 API Key，请求会自动携带 X-API-Key。" : "当前未填写 API Key。";
    }

    function tagsFromInput(id) {
      return document.getElementById(id).value.split(",").map(x => x.trim()).filter(Boolean);
    }

    function selectedAssistantId() {
      const value = document.getElementById("currentAssistantId")?.value || "";
      return value ? Number(value) : null;
    }

    async function request(path, options = {}) {
      const response = await fetch(path, {
        ...options,
        headers: {...headers(), ...(options.headers || {})},
      });
      const text = await response.text();
      let data;
      try { data = text ? JSON.parse(text) : null; } catch { data = text; }
      log(`${options.method || "GET"} ${path}\n状态：${response.status}\n${JSON.stringify(data, null, 2)}`);
      if (!response.ok) throw new Error(`请求失败：${response.status}`);
      return data;
    }

    function log(value) {
      document.getElementById("log").textContent = value;
    }

    async function loadDashboard() {
      try {
        const data = await request("/api/v1/admin/dashboard");
        const counts = data.counts || {};
        document.getElementById("stats").innerHTML = Object.entries(counts).map(([k, v]) => `<div class="stat"><strong>${v}</strong><span>${k}</span></div>`).join("");
        document.getElementById("expertSignals").innerHTML = (data.expert_signals || []).map(item => `<div class="card"><strong>${item.expert_id}</strong><p>得分：${item.score} · 好评：${item.positive_count} · 差评：${item.negative_count}</p><p>${(item.top_reason_tags || []).map(t => `<span class="badge">${t}</span>`).join("")}</p></div>`).join("") || "<p class='muted'>暂无专家反馈信号。</p>";
      } catch (error) {
        document.getElementById("stats").innerHTML = `<p class="muted">${error.message}</p>`;
      }
    }

    async function createAssistant() {
      const payload = {
        name: document.getElementById("assistantName").value.trim(),
        platform: document.getElementById("assistantPlatform").value.trim(),
        default_word_count: Number(document.getElementById("assistantWordCount").value || 1200),
        target_audience: document.getElementById("assistantAudience").value.trim() || null,
        style_profile: document.getElementById("assistantStyle").value.trim() || null,
        forbidden_rules: tagsFromInput("assistantForbidden"),
      };
      const data = await request("/api/v1/assistants", {method: "POST", body: JSON.stringify(payload)});
      await loadAssistants(data.id);
      await loadDashboard();
    }

    async function loadAssistants(preferredId = null) {
      assistants = await request("/api/v1/assistants");
      const options = [`<option value="">不指定助手（旧全局模式）</option>`].concat(
        assistants.map(item => `<option value="${item.id}">ID ${item.id} · ${escapeHtml(item.name)} · ${escapeHtml(item.platform)}</option>`)
      ).join("");
      ["currentAssistantId", "caseAssistantId", "genAssistantId", "feedAssistantId"].forEach(id => {
        const node = document.getElementById(id);
        if (!node) return;
        const previous = preferredId || node.value;
        node.innerHTML = options;
        if (previous) node.value = String(previous);
      });
      renderAssistants();
    }

    function renderAssistants() {
      document.getElementById("assistantList").innerHTML = assistants.map(item => `
        <div class="card">
          <strong>ID ${item.id} · ${escapeHtml(item.name)}</strong>
          <p>平台：${escapeHtml(item.platform)} · 默认字数：${item.default_word_count}</p>
          <p>${escapeHtml(item.style_profile || "未设置风格")}</p>
          <button class="secondary" onclick="selectAssistant(${item.id})">选择这个助手</button>
        </div>
      `).join("") || "<p class='muted'>暂无助手。先创建今日头条、百家号或公众号助手。</p>";
    }

    function selectAssistant(id) {
      ["currentAssistantId", "caseAssistantId", "genAssistantId", "feedAssistantId"].forEach(field => {
        const node = document.getElementById(field);
        if (node) node.value = String(id);
      });
      loadCandidateMemories();
    }

    function selectAssistantFromDropdown() {
      const id = selectedAssistantId();
      ["caseAssistantId", "genAssistantId", "feedAssistantId"].forEach(field => {
        const node = document.getElementById(field);
        if (node) node.value = id ? String(id) : "";
      });
      loadCandidateMemories();
      loadCases();
    }

    async function createCase() {
      const payload = casePayload();
      const data = await request("/api/v1/cases", {method: "POST", body: JSON.stringify(payload)});
      await loadCases();
      await loadDashboard();
      return data;
    }

    async function createCaseAndExtract() {
      const data = await createCase();
      await request(`/api/v1/cases/${data.id}/extract`, {method: "POST", body: "{}"});
      await loadCandidateMemories();
      await loadDashboard();
    }

    function casePayload() {
      return {
        assistant_id: document.getElementById("feedAssistantId").value ? Number(document.getElementById("feedAssistantId").value) : null,
        title: document.getElementById("caseTitle").value.trim(),
        content: document.getElementById("caseContent").value.trim(),
        platform: document.getElementById("casePlatform").value.trim() || "custom",
        script_tags: tagsFromInput("caseTags"),
        quality_score: document.getElementById("caseQuality").value ? Number(document.getElementById("caseQuality").value) : null,
      };
    }

    async function loadCases() {
      const assistantId = document.getElementById("feedAssistantId")?.value || selectedAssistantId();
      const suffix = assistantId ? `?assistant_id=${assistantId}` : "";
      const cases = await request(`/api/v1/cases${suffix}`);
      document.getElementById("caseList").innerHTML = cases.map(item => `
        <div class="card">
          <strong>ID ${item.id} · ${escapeHtml(item.title)}</strong>
          <p>助手 ID：${item.assistant_id || "全局"} · 平台：${escapeHtml(item.platform)} · 质量分：${item.quality_score ?? "-"}</p>
          <p>${(item.script_tags || []).map(t => `<span class="badge">${escapeHtml(t)}</span>`).join("")}</p>
          <button class="secondary" onclick="extractCase(${item.id})">提炼候选记忆</button>
        </div>
      `).join("") || "<p class='muted'>当前助手暂无案例。</p>";
    }

    async function extractCase(id) {
      await request(`/api/v1/cases/${id}/extract`, {method: "POST", body: "{}"});
      await loadCandidateMemories();
      await loadDashboard();
    }

    async function createScript() {
      const payload = {
        assistant_id: document.getElementById("caseAssistantId").value ? Number(document.getElementById("caseAssistantId").value) : null,
        name: document.getElementById("scriptName").value.trim(),
        summary: document.getElementById("scriptSummary").value.trim(),
        tags: tagsFromInput("scriptTags"),
      };
      const data = await request("/api/v1/scripts", {method: "POST", body: JSON.stringify(payload)});
      document.getElementById("materialScriptId").value = data.id;
      document.getElementById("genScriptName").value = data.name;
      await loadScripts();
      await loadDashboard();
    }

    async function loadScripts() {
      const scripts = await request("/api/v1/scripts");
      document.getElementById("scriptList").innerHTML = scripts.map(item => `<div class="card"><strong>ID ${item.id} · ${item.name}</strong><p>${item.summary}</p><p>${(item.tags || []).map(t => `<span class="badge">${t}</span>`).join("")}</p><button class="secondary" onclick="selectScript(${item.id}, '${escapeAttr(item.name)}')">选择</button></div>`).join("") || "<p class='muted'>暂无剧本。</p>";
    }

    function selectScript(id, name) {
      document.getElementById("materialScriptId").value = id;
      document.getElementById("genScriptName").value = name;
      location.hash = "#materials";
    }

    async function addMaterial() {
      const scriptId = document.getElementById("materialScriptId").value.trim();
      const payload = {
        content: document.getElementById("materialContent").value.trim(),
        spoiler_level: document.getElementById("spoilerLevel").value,
        source_title: document.getElementById("materialTitle").value.trim() || "真人测试资料",
        is_verified: true,
      };
      await request(`/api/v1/scripts/${scriptId}/materials`, {method: "POST", body: JSON.stringify(payload)});
    }

    async function generateCopy() {
      const expert = document.getElementById("expertId").value;
      const payload = {
        script_name: document.getElementById("genScriptName").value.trim(),
        assistant_id: document.getElementById("genAssistantId").value ? Number(document.getElementById("genAssistantId").value) : null,
        platform: "douyin",
        user_instruction: document.getElementById("instruction").value.trim(),
        expert_id: expert || null,
        allow_web_search: document.getElementById("allowSearch").value === "true",
        variant_count: Number(document.getElementById("variantCount").value),
      };
      const data = await request("/api/v1/generations", {method: "POST", body: JSON.stringify(payload)});
      latestVariants = data.variants || [];
      renderVariants(data);
      await loadDashboard();
    }

    function renderVariants(data) {
      const expert = data.selected_expert || {};
      document.getElementById("generationResult").innerHTML = `
        <div class="notice">任务 ID：${data.task_id} · 专家：${expert.id || "-"} · 状态：${data.status}</div>
        ${latestVariants.map(item => `
          <div class="card">
            <strong>内容 ID ${item.id} · 审核：${item.review_status}</strong>
            <div class="copy">${escapeHtml(item.content)}</div>
            <button class="good" onclick="quickFeedback(${item.id}, 'good')">好评</button>
            <button class="bad" onclick="quickFeedback(${item.id}, 'bad')">差评</button>
            <button class="secondary" onclick="quickFeedback(${item.id}, 'neutral')">中性</button>
          </div>
        `).join("")}
      `;
    }

    function quickFeedback(id, rating) {
      document.getElementById("feedbackContentId").value = id;
      document.getElementById("feedbackRating").value = rating;
      location.hash = "#feedback";
    }

    async function submitFeedback() {
      const id = document.getElementById("feedbackContentId").value.trim();
      const payload = {
        rating: document.getElementById("feedbackRating").value,
        reason_tags: tagsFromInput("feedbackTags"),
        comment: document.getElementById("feedbackComment").value.trim() || null,
        edited_content: document.getElementById("editedContent").value.trim() || null,
      };
      await request(`/api/v1/generated-contents/${id}/feedback`, {method: "POST", body: JSON.stringify(payload)});
      await loadDashboard();
      await loadCandidateMemories();
    }

    async function loadCandidateMemories() {
      const assistantId = selectedAssistantId();
      const suffix = assistantId ? `&assistant_id=${assistantId}` : "";
      const memories = await request(`/api/v1/memories?status=candidate${suffix}`);
      document.getElementById("memoryList").innerHTML = memories.map(item => `<div class="card"><strong>记忆 ID ${item.id} · ${item.memory_type}</strong><p>${escapeHtml(item.content)}</p><p>置信度：${item.confidence} · 证据数：${item.evidence_count}</p><button class="good" onclick="transitionMemory(${item.id}, 'approve')">批准</button><button class="bad" onclick="transitionMemory(${item.id}, 'reject')">拒绝</button><button class="warn" onclick="transitionMemory(${item.id}, 'disable')">停用</button></div>`).join("") || "<p class='muted'>暂无候选记忆。</p>";
    }

    async function transitionMemory(id, action) {
      await request(`/api/v1/memories/${id}/${action}`, {method: "POST", body: "{}"});
      await loadCandidateMemories();
      await loadDashboard();
    }

    async function loadExperts() {
      const experts = await request("/api/v1/admin/experts");
      document.getElementById("expertList").innerHTML = experts.map(item => `<div class="card"><strong>${item.id} · ${item.name}</strong><p>${item.description}</p><p>使用次数：${item.task_count} · 信号分：${item.signal_score} · 好评：${item.positive_signals} · 差评：${item.negative_signals}</p><p>${(item.routing.script_tags || []).map(t => `<span class="badge">${t}</span>`).join("")}</p></div>`).join("");
    }

    function escapeHtml(value) {
      return String(value).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
    }

    function escapeAttr(value) {
      return String(value).replace(/'/g, "\\'");
    }

    window.addEventListener("load", init);
  </script>
</body>
</html>
"""
