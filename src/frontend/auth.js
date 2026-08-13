const loginView = document.querySelector('#login-view');
const registerView = document.querySelector('#register-view');
const authThemeButton = document.querySelector('#theme-toggle');

function setAuthTheme(theme) {
  const dark = theme === 'dark';
  document.body.classList.toggle('dark-theme', dark);
  authThemeButton.textContent = dark ? '☀' : '☾';
  authThemeButton.setAttribute('aria-label', dark ? '切换亮色模式' : '切换暗色模式');
  localStorage.setItem('smart-recruit-theme', dark ? 'dark' : 'light');
}

function showView(view) {
  const registering = view === 'register';
  loginView.hidden = registering;
  registerView.hidden = !registering;
  document.title = `Smart Recruit · ${registering ? '注册' : '登录'}`;
}

function validPhone(value) { return /^(?:\+?86)?1[3-9]\d{9}$/.test(value.replace(/[\s-]/g, '')); }
function validPassword(value) { return /^(?=.*[A-Za-z])(?=.*\d).{8,}$/.test(value); }
function message(id, text, success = false) { const el = document.querySelector(id); el.textContent = text; el.classList.toggle('success', success); }

setAuthTheme(localStorage.getItem('smart-recruit-theme') || 'light');
authThemeButton.addEventListener('click', () => setAuthTheme(document.body.classList.contains('dark-theme') ? 'light' : 'dark'));
document.querySelectorAll('[data-auth-view]').forEach(button => button.addEventListener('click', () => showView(button.dataset.authView)));

document.querySelector('#register-form').addEventListener('submit', event => {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  const name = data.get('name').trim();
  const phone = data.get('phone').trim();
  const password = data.get('password');
  const confirmPassword = data.get('confirmPassword');
  if (!name || !validPhone(phone) || !validPassword(password) || password !== confirmPassword) {
    message('#register-message', !name ? '请输入姓名。' : !validPhone(phone) ? '请输入有效的中国大陆手机号。' : !validPassword(password) ? '密码至少 8 位，并同时包含字母和数字。' : '两次输入的密码不一致。');
    return;
  }
  message('#register-message', '注册成功，正在返回登录页面…', true);
  event.currentTarget.reset();
  setTimeout(() => { showView('login'); message('#login-message', '注册成功，请使用手机号和密码登录。', true); }, 900);
});

document.querySelector('#login-form').addEventListener('submit', event => {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  if (!validPhone(data.get('phone').trim()) || !data.get('password')) { message('#login-message', '请输入有效手机号和密码。'); return; }
  message('#login-message', '登录验证将在后端接入后启用。', true);
});

// Backend login override. Capture phase prevents the earlier prototype handler.
document.querySelector('#login-form').addEventListener('submit', async event => {
  event.preventDefault();
  event.stopImmediatePropagation();
  const data = new FormData(event.currentTarget);
  try {
    const response = await fetch('/api/auth/login', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin',
      body: JSON.stringify({ phone: data.get('phone').trim(), password: data.get('password') })
    });
    const result = await response.json();
    if (!response.ok) { message('#login-message', result.error || 'Login failed.'); return; }
    if (result.role === 'applicant') { window.location.href = './applicant.html'; return; }
    if (result.role === 'interviewer') { window.location.href = './interviewer.html'; return; }
    if (result.role === 'admin') { window.location.href = './admin.html'; return; }
    if (result.role === 'recruiter') { window.location.href = './candidates.html'; return; }
    message('#login-message', 'This portal is not available for the current role.', true);
  } catch { message('#login-message', 'Cannot connect to the local service.'); }
}, true);
