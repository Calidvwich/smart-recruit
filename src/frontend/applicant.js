const applicantRoot = document.querySelector('#applicant-root');
const applicantTitle = document.querySelector('#portal-title');
const applicantDescription = document.querySelector('#portal-description');
const applicantCrumb = document.querySelector('#portal-crumb');
const applicantTheme = document.querySelector('#theme-toggle');
const timeLabel = document.querySelector('#portal-time');
const dialog = document.querySelector('#dialog');

let resume = null;
let selectedJob = null;
const jobs = [
  { id: 'frontend', title: '高级前端工程师', department: '技术中心', location: '上海 · 混合办公', type: '全职', summary: '参与核心招聘平台的前端架构与体验优化。', description: '负责招聘管理平台的网页端开发，与产品和后端同学协作，持续打磨高效率的招聘体验。', requirements: ['3 年以上 Web 前端开发经验', '熟悉 JavaScript、TypeScript 与现代前端工程化', '具备良好的沟通能力与产品意识'] },
  { id: 'pm', title: '产品经理', department: '产品部', location: '上海 · 现场办公', type: '全职', summary: '负责招聘流程工具的规划、设计和持续迭代。', description: '深入理解招聘团队和候选人的使用场景，推动从需求分析到上线复盘的完整产品闭环。', requirements: ['2 年以上 B 端产品经验', '具备清晰的结构化表达能力', '有招聘或人力资源产品经验优先'] },
  { id: 'analyst', title: '数据分析师', department: '商业分析', location: '上海 · 混合办公', type: '全职', summary: '用数据帮助招聘团队发现流程和人才策略机会。', description: '建设招聘数据指标与分析体系，为职位、渠道和候选人流程提供可靠的决策支持。', requirements: ['熟悉 SQL 和数据可视化', '具备业务分析与沟通能力', '统计学或相关背景优先'] },
  { id: 'designer', title: '产品设计师', department: '设计部', location: '上海 · 混合办公', type: '全职', summary: '设计清晰、可信赖的人才体验与招聘工具界面。', description: '参与候选人和招聘团队两端体验设计，建立一致且易用的产品界面。', requirements: ['具备完整的产品设计作品集', '熟悉 Figma 等设计工具', '能独立完成调研、交互和视觉设计'] },
];
const applications = [{ title: '数据分析师', department: '商业分析', state: '筛选中', type: 'blue' }];

function setTheme(theme) { const dark = theme === 'dark'; document.body.classList.toggle('dark-theme', dark); applicantTheme.textContent = dark ? '☀' : '☾'; applicantTheme.setAttribute('aria-label', dark ? '切换亮色模式' : '切换暗色模式'); localStorage.setItem('smart-recruit-theme', dark ? 'dark' : 'light'); }
function updateTime() { const formatter = new Intl.DateTimeFormat('zh-CN', { timeZone:'Asia/Shanghai', weekday:'long', year:'numeric', month:'long', day:'numeric', hour:'2-digit', minute:'2-digit', hour12:false }); timeLabel.textContent = `${formatter.format(new Date())} · 东八区`; }
function setPage(name, title, description) { applicantCrumb.textContent = name; applicantTitle.textContent = title; applicantDescription.textContent = description; }
function renderProfile() { setPage('个人中心', '你好，林思远', '维护个人资料与简历，让机会主动找到你。'); applicantRoot.innerHTML = `<div class="grid-two"><section class="panel"><div class="panel-head"><div><h2>个人资料</h2><p>这些信息会随你的职位投递一同展示</p></div><button class="text-button" data-view="account">编辑资料 →</button></div><div class="profile-card"><div class="profile-avatar">林</div><div><b>林思远</b><small>139 ···· 4821</small></div></div><div class="info-list"><div class="info-row"><span>邮箱</span><b>lin.siyuan@example.com</b></div><div class="info-row"><span>当前状态</span><b>正在寻找合适机会</b></div><div class="info-row"><span>加入时间</span><b>2026 年 8 月</b></div></div></section><section class="panel"><div class="panel-head"><div><h2>我的简历</h2><p>投递职位时将默认使用当前简历</p></div></div><div class="resume-drop" id="resume-drop"><div class="pdf-icon">PDF</div><b>上传 PDF 简历</b><p>仅支持 .pdf 文件，最大 10 MB</p><input id="resume-input" type="file" accept="application/pdf,.pdf" hidden /><button class="upload-button" id="resume-button">选择文件</button></div><div class="resume-current ${resume ? 'show' : ''}" id="resume-current"><span class="pdf-icon">PDF</span><div><b>${resume?.name || ''}</b><small>${resume ? formatBytes(resume.size) : ''} · 当前投递简历</small></div><button id="replace-resume">替换</button></div><p class="upload-message" id="upload-message"></p></section></div><section class="panel" style="margin-top:16px"><div class="panel-head"><div><h2>投递进展</h2><p>查看已投递职位的当前状态</p></div><button class="text-button" data-view="applications">查看全部 →</button></div><div class="application-list">${applicationRows()}</div></section>`; bindProfile(); }
function applicationRows() { return applications.length ? applications.map(app => `<div class="application-item"><span class="pdf-icon" style="width:32px;height:32px;margin:0;border-radius:8px">▱</span><div><b>${app.title}</b><small>${app.department} · 最近更新于今天</small></div><span class="status ${app.type}">${app.state}</span></div>`).join('') : `<div class="application-item"><div><b>还没有投递记录</b><small>浏览开放职位，找到合适的机会后开始投递。</small></div></div>`; }
function bindProfile() { const input = document.querySelector('#resume-input'); const drop = document.querySelector('#resume-drop'); document.querySelector('#resume-button').addEventListener('click', () => input.click()); document.querySelector('#replace-resume')?.addEventListener('click', () => input.click()); input.addEventListener('change', () => handleResume(input.files[0])); ['dragenter','dragover'].forEach(event => drop.addEventListener(event, e => { e.preventDefault(); drop.classList.add('drag'); })); ['dragleave','drop'].forEach(event => drop.addEventListener(event, e => { e.preventDefault(); drop.classList.remove('drag'); })); drop.addEventListener('drop', event => handleResume(event.dataTransfer.files[0])); bindViewButtons(); }
function handleResume(file) { const message = document.querySelector('#upload-message'); if (!file) return; const valid = file.type === 'application/pdf' && file.name.toLowerCase().endsWith('.pdf'); if (!valid) { message.textContent = '仅可上传 PDF 格式的简历。'; message.classList.remove('success'); return; } if (file.size > 10 * 1024 * 1024) { message.textContent = '文件超过 10 MB，请上传更小的 PDF 简历。'; message.classList.remove('success'); return; } resume = { name:file.name, size:file.size }; renderProfile(); requestAnimationFrame(() => { const notice = document.querySelector('#upload-message'); notice.textContent = '简历已准备好，投递时将默认使用此文件。'; notice.classList.add('success'); }); }
function renderJobs() { setPage('职位一览', '寻找适合你的机会', '浏览当前开放招聘的职位，并使用当前简历直接投递。'); applicantRoot.innerHTML = `<div class="job-grid">${jobs.map(job => `<article class="job-card"><span class="tag">开放招聘</span><h2>${job.title}</h2><p>${job.summary}</p><div class="job-meta"><span>${job.department}</span><span>${job.location}</span><span>${job.type}</span></div><button class="text-button" data-job="${job.id}">查看职位说明 →</button></article>`).join('')}</div>`; document.querySelectorAll('[data-job]').forEach(button => button.addEventListener('click', () => renderJobDetail(button.dataset.job))); }
function renderJobDetail(id) { const job = jobs.find(item => item.id === id); setPage('职位说明', job.title, `${job.department} · ${job.location}`); applicantRoot.innerHTML = `<section class="panel job-detail"><button class="detail-back" id="back-jobs">← 返回职位一览</button><div class="detail-title"><div><span class="tag">开放招聘</span><h2>${job.title}</h2><p>${job.department} · ${job.location} · ${job.type}</p></div></div><div class="detail-section"><h3>职位说明</h3><p>${job.description}</p></div><div class="detail-section"><h3>任职要求</h3><ul>${job.requirements.map(item => `<li>${item}</li>`).join('')}</ul></div><div class="apply-bar"><p><b>${resume ? resume.name : '尚未上传简历'}</b>${resume ? '投递将默认使用当前 PDF 简历' : '请先在个人中心上传 PDF 简历'}</p><button class="primary-action" id="apply-job" ${resume ? '' : 'disabled'}>投递该职位</button></div></section>`; document.querySelector('#back-jobs').addEventListener('click', renderJobs); document.querySelector('#apply-job')?.addEventListener('click', () => openApply(job)); }
function openApply(job) { selectedJob = job; document.querySelector('#dialog-title').textContent = `投递 ${job.title}`; document.querySelector('#dialog-copy').textContent = '确认后将创建一条新的职位投递记录。'; document.querySelector('#dialog-resume').textContent = resume.name; document.querySelector('#dialog-message').textContent = ''; dialog.hidden = false; }
function renderApplications() { setPage('我的投递', '我的投递', '随时了解每个职位的最新招聘状态。'); applicantRoot.innerHTML = `<section class="panel"><div class="panel-head"><div><h2>投递记录</h2><p>当前共 ${applications.length} 条投递记录</p></div><button class="text-button" data-view="jobs">浏览职位 →</button></div><div class="application-list">${applicationRows()}</div></section>`; bindViewButtons(); }
function renderAccount() { setPage('账户安全', '账户安全', '修改手机号、密码，或安全退出当前账户。'); applicantRoot.innerHTML = `<div class="grid-two"><section class="panel"><div class="panel-head"><div><h2>修改手机号</h2><p>手机号是你的唯一登录标识</p></div></div><form class="account-form" id="phone-form"><label>新手机号<input name="phone" inputmode="numeric" placeholder="请输入新手机号" required /></label><label>当前密码<input name="password" type="password" placeholder="请输入当前密码" required /></label><p class="form-message" id="phone-message"></p><button class="primary-action" type="submit">更新手机号</button></form></section><section class="panel"><div class="panel-head"><div><h2>修改密码</h2><p>建议使用至少 8 位且含字母和数字的密码</p></div></div><form class="account-form" id="password-form"><label>当前密码<input name="currentPassword" type="password" required /></label><label>新密码<input name="newPassword" type="password" required /></label><label>确认新密码<input name="confirmPassword" type="password" required /></label><p class="form-message" id="password-message"></p><button class="primary-action" type="submit">更新密码</button></form></section></div>`; bindAccount(); }
function validPhone(value) { return /^(?:\+?86)?1[3-9]\d{9}$/.test(value.replace(/[\s-]/g,'')); } function validPassword(value) { return /^(?=.*[A-Za-z])(?=.*\d).{8,}$/.test(value); } function setMessage(id,text,ok=false) { const el=document.querySelector(id); el.textContent=text; el.classList.toggle('success',ok); }
function bindAccount() { document.querySelector('#phone-form').addEventListener('submit', event => { event.preventDefault(); const data = new FormData(event.currentTarget); setMessage('#phone-message', validPhone(data.get('phone')) && data.get('password') ? '手机号更新将在后端验证当前密码后生效。' : '请输入有效手机号和当前密码。', validPhone(data.get('phone')) && data.get('password')); }); document.querySelector('#password-form').addEventListener('submit', event => { event.preventDefault(); const data = new FormData(event.currentTarget); const ok = data.get('currentPassword') && validPassword(data.get('newPassword')) && data.get('newPassword') === data.get('confirmPassword'); setMessage('#password-message', ok ? '密码更新将在后端完成安全哈希后生效。' : '请确认当前密码，并输入两次相同的新密码（至少 8 位，含字母和数字）。', ok); }); }
function formatBytes(bytes) { return `${(bytes / 1024 / 1024).toFixed(bytes > 1024 * 1024 ? 1 : 2)} MB`; } function bindViewButtons() { document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => switchView(button.dataset.view))); } function switchView(view) { document.querySelectorAll('.portal-nav-item').forEach(item => item.classList.toggle('active', item.dataset.view === view)); ({ profile:renderProfile, jobs:renderJobs, applications:renderApplications, account:renderAccount }[view] || renderProfile)(); }
applicantTheme.addEventListener('click', () => setTheme(document.body.classList.contains('dark-theme') ? 'light' : 'dark')); document.querySelector('#logout-button').addEventListener('click', () => { if (confirm('确认退出当前账户？')) window.location.href = './auth.html'; }); document.querySelector('[data-close-dialog]').addEventListener('click', () => { dialog.hidden = true; }); dialog.addEventListener('click', event => { if (event.target === dialog) dialog.hidden = true; }); document.querySelector('#confirm-apply').addEventListener('click', () => { if (!selectedJob || !resume) return; applications.unshift({ title:selectedJob.title, department:selectedJob.department, state:'已投递', type:'green' }); dialog.hidden = true; renderApplications(); });
setTheme(localStorage.getItem('smart-recruit-theme') || 'light'); updateTime(); setInterval(updateTime,30000); bindViewButtons(); renderProfile();

// Database-backed resume upload/download overrides for the prototype page.
async function handleResume(file) {
  const message = document.querySelector('#upload-message');
  if (!file) return;
  if (!file.name.toLowerCase().endsWith('.pdf') || !['application/pdf', 'application/octet-stream', ''].includes(file.type)) {
    message.textContent = 'Only PDF files are allowed.'; message.classList.remove('success'); return;
  }
  if (file.size < 1 || file.size > 10 * 1024 * 1024) {
    message.textContent = 'The PDF must be between 1 B and 10 MB.'; message.classList.remove('success'); return;
  }
  message.textContent = 'Uploading resume securely...';
  try {
    const form = new FormData(); form.append('resume', file);
    const response = await fetch('/api/resume', { method: 'POST', credentials: 'same-origin', body: form });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Upload failed.');
    resume = { name: result.original_filename, size: result.file_size };
    renderProfile();
    requestAnimationFrame(() => { const notice = document.querySelector('#upload-message'); notice.textContent = 'Resume saved in the database.'; notice.classList.add('success'); });
  } catch (error) { message.textContent = error.message || 'Upload failed.'; message.classList.remove('success'); }
}

function bindProfile() {
  const input = document.querySelector('#resume-input'); const drop = document.querySelector('#resume-drop');
  document.querySelector('#resume-button').addEventListener('click', () => input.click());
  document.querySelector('#replace-resume')?.addEventListener('click', () => input.click());
  input.addEventListener('change', () => handleResume(input.files[0]));
  ['dragenter', 'dragover'].forEach(event => drop.addEventListener(event, e => { e.preventDefault(); drop.classList.add('drag'); }));
  ['dragleave', 'drop'].forEach(event => drop.addEventListener(event, e => { e.preventDefault(); drop.classList.remove('drag'); }));
  drop.addEventListener('drop', event => handleResume(event.dataTransfer.files[0]));
  if (resume) {
    const download = document.createElement('button'); download.type = 'button'; download.textContent = 'Download';
    download.addEventListener('click', () => window.location.assign('/api/resume/download'));
    document.querySelector('#resume-current')?.append(download);
  }
  bindViewButtons();
}

async function loadStoredResume() {
  try { const response = await fetch('/api/resume', { credentials: 'same-origin' }); if (!response.ok) return; const stored = await response.json(); if (stored.original_filename) resume = { name: stored.original_filename, size: stored.file_size }; } catch {}
}
loadStoredResume().finally(renderProfile);
