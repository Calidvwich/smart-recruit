const candidates = [
  { name: '林思远', role: '高级前端工程师', date: '今天 09:42', state: '面试中', type: 'blue', avatar: '林' },
  { name: '周雨桐', role: '产品经理', date: '今天 09:10', state: '筛选中', type: 'orange', avatar: '周' },
  { name: '王子谦', role: '数据分析师', date: '昨天 16:24', state: '已录用', type: 'green', avatar: '王' },
  { name: '赵一鸣', role: '高级前端工程师', date: '昨天 14:08', state: '待面试', type: 'gray', avatar: '赵' },
];

const views = {
  overview: { label: '总览', title: '早上好，陈晓雯', description: '这里是本周招聘进展的快速概览.' },
  candidates: { label: '候选人', title: '候选人', description: '集中查看、筛选和推进所有候选人.' },
  jobs: { label: '职位管理', title: '职位管理', description: '跟踪开放职位和每个职位的招聘进度.' },
  interviews: { label: '面试日程', title: '面试日程', description: '安排面试，并让所有参与者保持同步.' },
  database: { label: '数据库工作台', title: '数据库工作台', description: '连接并管理 PostgreSQL 与 Microsoft SQL Server.' },
  settings: { label: '设置', title: '工作区设置', description: '管理团队成员、通知和系统偏好.' },
};

const root = document.querySelector('#view-root');
const title = document.querySelector('#page-title');
const description = document.querySelector('#page-description');
const breadcrumb = document.querySelector('#breadcrumb');
const themeToggle = document.querySelector('#theme-toggle');
const systemTime = document.querySelector('#system-time');

const shanghaiFormatter = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  weekday: 'long',
  year: 'numeric',
  month: 'long',
  day: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
});

function updateSystemTime() {
  systemTime.textContent = `${shanghaiFormatter.format(new Date())} · 东八区`;
}

updateSystemTime();
setInterval(updateSystemTime, 30_000);

function setTheme(theme) {
  const isDark = theme === 'dark';
  document.body.classList.toggle('dark-theme', isDark);
  themeToggle.textContent = isDark ? '☀' : '☾';
  themeToggle.title = isDark ? '切换亮色模式' : '切换暗色模式';
  themeToggle.setAttribute('aria-label', themeToggle.title);
  localStorage.setItem('smart-recruit-theme', isDark ? 'dark' : 'light');
}

setTheme(localStorage.getItem('smart-recruit-theme') || 'light');
themeToggle.addEventListener('click', () => setTheme(document.body.classList.contains('dark-theme') ? 'light' : 'dark'));

function overviewView() {
  root.innerHTML = `
    <section class="stats-grid">
      <article class="stat-card"><div class="stat-card-top"><span class="stat-label">活跃职位</span><span class="stat-icon">▱</span></div><strong class="stat-value">12</strong><span class="trend"><strong>＋2</strong> 较上周</span></article>
      <article class="stat-card"><div class="stat-card-top"><span class="stat-label">本周新增候选人</span><span class="stat-icon">◎</span></div><strong class="stat-value">48</strong><span class="trend"><strong>＋18.4%</strong> 较上周</span></article>
      <article class="stat-card"><div class="stat-card-top"><span class="stat-label">待处理面试</span><span class="stat-icon">◷</span></div><strong class="stat-value">09</strong><span class="trend neutral">未来 7 天内</span></article>
      <article class="stat-card"><div class="stat-card-top"><span class="stat-label">平均招聘周期</span><span class="stat-icon">⌁</span></div><strong class="stat-value">18<span style="font-size:14px;margin-left:3px">天</span></strong><span class="trend"><strong>−3 天</strong> 较上月</span></article>
    </section>
    <section class="content-grid">
      <article class="panel"><div class="panel-head"><div><h2>招聘漏斗</h2><p>所有活跃职位的候选人状态分布</p></div><button class="text-button">查看报表 →</button></div><div class="pipeline"><div class="pipeline-row"><label>简历投递</label><div class="bar"><i style="width:100%"></i></div><b>248</b></div><div class="pipeline-row"><label>筛选中</label><div class="bar"><i style="width:62%;background:#5b8cff"></i></div><b>154</b></div><div class="pipeline-row"><label>面试中</label><div class="bar"><i style="width:36%;background:#82a8ff"></i></div><b>89</b></div><div class="pipeline-row"><label>录用</label><div class="bar"><i style="width:14%;background:#78c8a5"></i></div><b>36</b></div></div></article>
      <article class="panel"><div class="panel-head"><div><h2>最近动态</h2><p>团队最新的招聘操作</p></div><button class="text-button">全部动态</button></div><div class="activity-list"><div class="activity"><div class="activity-mark">＋</div><div><p><b>陈晓雯</b> 添加了候选人林思远</p><small>高级前端工程师</small></div><time>9 分钟前</time></div><div class="activity"><div class="activity-mark">✓</div><div><p><b>刘子昂</b> 完成了面试评价</p><small>候选人：王子谦</small></div><time>42 分钟前</time></div><div class="activity"><div class="activity-mark">◷</div><div><p>面试提醒已发送给 <b>3 位成员</b></p><small>明日 14:00 · 产品经理</small></div><time>1 小时前</time></div></div></article>
      <article class="panel section-panel"><div class="panel-head" style="padding:21px 21px 0"><div><h2>近期候选人</h2><p>最近更新的候选人记录</p></div><button class="text-button" data-view="candidates">查看全部 →</button></div><div class="toolbar" style="border-bottom:0;padding-top:12px"><div></div><button class="filter-button">最近更新⌄</button></div><table class="data-table"><thead><tr><th>候选人</th><th>应聘职位</th><th>更新时间</th><th>状态</th></tr></thead><tbody>${candidateRows(candidates.slice(0, 3))}</tbody></table></article>
    </section>`;
  bindViewButtons();
}

function candidateRows(items) { return items.map(c => `<tr><td><div class="candidate-name"><span class="mini-avatar">${c.avatar}</span>${c.name}</div></td><td>${c.role}</td><td>${c.date}</td><td><span class="badge ${c.type}">${c.state}</span></td></tr>`).join(''); }

function candidatesView() {
  root.innerHTML = `<article class="panel section-panel"><div class="toolbar"><div class="search-box"><span>⌕</span><input id="candidate-search" placeholder="搜索候选人或职位..." /></div><button class="filter-button">全部状态⌄</button></div><table class="data-table"><thead><tr><th>候选人</th><th>应聘职位</th><th>最近更新</th><th>当前状态</th></tr></thead><tbody id="candidate-rows">${candidateRows(candidates)}</tbody></table></article>`;
  const input = document.querySelector('#candidate-search');
  input.addEventListener('input', () => { const q = input.value.toLowerCase(); document.querySelector('#candidate-rows').innerHTML = candidateRows(candidates.filter(c => `${c.name}${c.role}${c.state}`.toLowerCase().includes(q))); });
}

function jobsView() { root.innerHTML = `<section class="stats-grid"><article class="stat-card"><span class="stat-label">招聘中</span><strong class="stat-value">12</strong><span class="trend">持续招募</span></article><article class="stat-card"><span class="stat-label">本月关闭</span><strong class="stat-value">04</strong><span class="trend neutral">已完成</span></article></section><article class="panel"><div class="panel-head"><div><h2>职位列表</h2><p>每个职位的候选人进展</p></div><button class="primary-button">＋ 新建职位</button></div><table class="data-table"><thead><tr><th>职位</th><th>部门</th><th>候选人</th><th>状态</th></tr></thead><tbody><tr><td><b>高级前端工程师</b></td><td>技术中心</td><td>42</td><td><span class="badge green">招聘中</span></td></tr><tr><td><b>产品经理</b></td><td>产品部</td><td>31</td><td><span class="badge green">招聘中</span></td></tr><tr><td><b>数据分析师</b></td><td>商业分析</td><td>18</td><td><span class="badge orange">暂停</span></td></tr></tbody></table></article>`; }

function interviewsView() {
  const now = new Date();
  const localDay = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Shanghai' }).format(now);
  const [year, month, day] = localDay.split('-').map(Number);
  const days = [-1, 0, 1].map(offset => new Date(Date.UTC(year, month - 1, day + offset, 12)));
  const dayFormatter = new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', weekday: 'short', month: '2-digit', day: '2-digit' });
  const numberFormatter = new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', day: 'numeric' });
  const eventContent = [
    '<div class="calendar-event"><strong>林思远</strong>高级前端 · 10:30</div>',
    '<div class="calendar-event"><strong>周雨桐</strong>产品经理 · 14:00</div>',
    '<div class="calendar-event"><strong>2 场面试</strong>数据分析 · 全天</div>',
  ];
  root.innerHTML = `<article class="panel"><div class="panel-head"><div><h2>本周面试</h2><p>按东八区时间查看团队安排</p></div><button class="primary-button">＋ 安排面试</button></div><div class="calendar-card">${days.map((date, index) => `<div class="calendar-day ${index === 1 ? 'today' : ''}"><small>${index === 1 ? '今天 · ' : ''}${dayFormatter.format(date)}</small><b>${numberFormatter.format(date)}</b>${eventContent[index]}</div>`).join('')}</div></article>`;
}

function databaseView() { root.innerHTML = `<article class="panel"><div class="panel-head"><div><h2>数据库连接</h2><p>选择一个连接进入 SQL 工作台</p></div><button class="text-button">管理连接 →</button></div><div class="database-card"><div class="connection"><div class="connection-head"><div class="db-logo pg">PG</div><div><b>PostgreSQL</b><span>smart_recruit-pg</span></div></div><div class="connection-status"><i></i> 已连接 · localhost:5432</div></div><div class="connection"><div class="connection-head"><div class="db-logo ms">MS</div><div><b>Microsoft SQL Server</b><span>smart_recruit-msql</span></div></div><div class="connection-status"><i></i> 已连接 · SQLEXPRESS</div></div></div></article><article class="panel" style="margin-top:16px"><div class="panel-head"><div><h2>SQL 助手</h2><p>输入查询，获取方言检查和自动补全建议</p></div><span class="badge blue">Tab 补全已开启</span></div><div class="empty-state"><strong>选择数据库连接开始查询</strong><p>支持 PostgreSQL 与 Microsoft SQL Server 方言</p></div></article>`; }

function settingsView() { root.innerHTML = `<article class="panel"><div class="panel-head"><div><h2>工作区设置</h2><p>当前为个人测试工作区</p></div></div><div class="empty-state"><strong>设置模块即将开放</strong><p>后续将在这里管理角色、通知和系统偏好。</p></div></article>`; }

function bindViewButtons() { document.querySelectorAll('[data-view]').forEach(btn => btn.addEventListener('click', () => switchView(btn.dataset.view))); }
function switchView(view) { document.querySelectorAll('.nav-item').forEach(item => item.classList.toggle('active', item.dataset.view === view)); const meta = views[view]; breadcrumb.textContent = meta.label; title.textContent = meta.title; description.textContent = meta.description; ({ overview: overviewView, candidates: candidatesView, jobs: jobsView, interviews: interviewsView, database: databaseView, settings: settingsView }[view] || overviewView)(); }

const modal = document.querySelector('#modal');
document.querySelector('#add-candidate').addEventListener('click', () => { modal.hidden = false; document.querySelector('input[name="name"]').focus(); });
document.querySelector('#close-modal').addEventListener('click', () => { modal.hidden = true; });
modal.addEventListener('click', event => { if (event.target === modal) modal.hidden = true; });
document.querySelector('#candidate-form').addEventListener('submit', event => { event.preventDefault(); modal.hidden = true; alert('候选人已添加到待处理列表。'); });
bindViewButtons();
overviewView();
