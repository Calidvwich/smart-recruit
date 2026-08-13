(() => {
  const applicant = Boolean(document.querySelector('#applicant-root'));
  const root = document.querySelector(applicant ? '#applicant-root' : '#interviewer-root');
  const nav = document.querySelector(applicant ? '.portal-nav' : '.interviewer-nav');
  if (!root || !nav) return;

  const itemClass = applicant ? 'application-item' : 'interview-item';
  const listClass = applicant ? 'application-list' : 'interview-list';
  const setPage = (name, title, description) => {
    const crumb = document.querySelector(applicant ? '#portal-crumb' : '#crumb');
    const heading = document.querySelector(applicant ? '#portal-title' : '#page-title');
    const detail = document.querySelector(applicant ? '#portal-description' : '#page-description');
    if (crumb) crumb.textContent = name;
    if (heading) heading.textContent = title;
    if (detail) detail.textContent = description;
  };
  const relativeTime = value => {
    const seconds = Math.max(0, Math.floor((Date.now() - new Date(value).getTime()) / 1000));
    if (seconds < 60) return '刚刚';
    if (seconds < 3600) return `${Math.floor(seconds / 60)} 分钟前`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)} 小时前`;
    return new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(value));
  };
  const escapeHtml = value => String(value).replace(/[&<>'"]/g, char => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', "'":'&#39;', '"':'&quot;' })[char]);

  async function loadMessages() {
    const list = document.querySelector('#message-list');
    if (!list) return;
    try {
      const response = await fetch('/api/notifications', { credentials: 'same-origin' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || '加载失败。');
      document.querySelector('#message-count').textContent = data.unread_count ? `（${data.unread_count} 条未读）` : '';
      list.innerHTML = data.items.length ? data.items.map(item => `
        <article class="${itemClass}" data-notification="${item.notification_id}">
          <span class="candidate-avatar">●</span><div><b>${escapeHtml(item.content)}</b><small>${relativeTime(item.created_at)} · ${item.state === 'unread' ? '未读' : '已读'}</small></div>
          ${item.state === 'unread' ? '<button class="text-button" type="button">标记已读</button>' : ''}
        </article>`).join('') : `<article class="${itemClass}"><div><b>暂无消息</b><small>面试相关更新会自动显示在这里。</small></div></article>`;
      list.querySelectorAll('[data-notification] button').forEach(button => button.addEventListener('click', async event => {
        const id = event.currentTarget.closest('[data-notification]').dataset.notification;
        const response = await fetch(`/api/notifications/${encodeURIComponent(id)}/read`, { method: 'POST', credentials: 'same-origin' });
        if (response.ok) loadMessages();
      }));
    } catch (error) {
      list.innerHTML = `<article class="${itemClass}"><div><b>无法加载消息</b><small>${escapeHtml(error.message)}</small></div></article>`;
    }
  }
  function renderMessages() {
    setPage('我的消息', '我的消息', '面试相关变更会自动同步到这里。');
    root.innerHTML = `<section class="panel"><div class="panel-head"><div><h2>通知 <span id="message-count"></span></h2><p>仅显示当前登录账户的面试通知。</p></div><button class="text-button" type="button" id="refresh-messages">刷新</button></div><div class="${listClass}" id="message-list"><article class="${itemClass}"><div><b>正在加载…</b></div></article></div></section>`;
    document.querySelector('#refresh-messages').addEventListener('click', loadMessages);
    loadMessages();
  }
  const button = document.createElement('button');
  button.type = 'button';
  button.className = applicant ? 'portal-nav-item' : 'interviewer-nav-item';
  button.innerHTML = '<span>●</span> 我的消息';
  const accountHeading = nav.querySelector('p:nth-of-type(2)');
  nav.insertBefore(button, accountHeading || null);
  button.addEventListener('click', () => {
    nav.querySelectorAll(applicant ? '.portal-nav-item' : '.interviewer-nav-item').forEach(item => item.classList.remove('active'));
    button.classList.add('active'); renderMessages();
  });
  setInterval(() => { if (document.querySelector('#message-list')) loadMessages(); }, 30000);
})();
