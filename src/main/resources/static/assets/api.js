/* =========================================================================
   api.js —— 与后端交互的唯一出口
   1) 统一带上 Authorization: Bearer <token>
   2) 统一解析 {code, message, data} 三段式响应
   3) 统一处理 401（令牌失效）与业务错误（code != 200）
   ========================================================================= */

const API = (function () {
    const TOKEN_KEY = 'co_token';
    const USER_KEY = 'co_user';

    let token = localStorage.getItem(TOKEN_KEY) || '';
    let user = null;
    try {
        user = JSON.parse(localStorage.getItem(USER_KEY) || 'null');
    } catch (e) {
        user = null;
    }

    /** 发请求：path 形如 /api/students/page，params 会自动拼到查询串 */
    async function request(path, options) {
        const opt = options || {};
        const url = new URL(path, window.location.origin);
        if (opt.params) {
            Object.keys(opt.params).forEach(function (k) {
                const v = opt.params[k];
                if (v !== null && v !== undefined && v !== '') {
                    url.searchParams.set(k, v);
                }
            });
        }
        const headers = {};
        if (opt.body) headers['Content-Type'] = 'application/json; charset=utf-8';
        if (token) headers['Authorization'] = 'Bearer ' + token;

        const res = await fetch(url.toString(), {
            method: opt.method || 'GET',
            headers: headers,
            body: opt.body ? JSON.stringify(opt.body) : undefined
        });

        let payload;
        try {
            payload = await res.json();
        } catch (e) {
            throw new Error('服务器返回了无法解析的内容（HTTP ' + res.status + '）');
        }

        // 401：令牌过期或无效，直接退回登录页
        if (payload.code === 401) {
            clear();
            if (typeof onUnauthorized === 'function') onUnauthorized();
        }
        if (payload.code !== 200) {
            const err = new Error(payload.message || '请求失败');
            err.code = payload.code;
            throw err;
        }
        return payload.data;
    }

    function save(data) {
        token = data.token;
        user = data.user;
        localStorage.setItem(TOKEN_KEY, token);
        localStorage.setItem(USER_KEY, JSON.stringify(user));
    }

    function clear() {
        token = '';
        user = null;
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
    }

    function has(permission) {
        return !!(user && user.permissions && user.permissions.indexOf(permission) >= 0);
    }

    return {
        get: function (path, params) { return request(path, { params: params }); },
        post: function (path, body) { return request(path, { method: 'POST', body: body }); },
        put: function (path, body) { return request(path, { method: 'PUT', body: body }); },
        del: function (path) { return request(path, { method: 'DELETE' }); },
        login: async function (username, password) {
            const data = await request('/api/auth/login', { method: 'POST', body: { username: username, password: password } });
            save(data);
            return data.user;
        },
        me: function () { return user; },
        setUser: function (u) { user = u; localStorage.setItem(USER_KEY, JSON.stringify(u)); },
        token: function () { return token; },
        has: has,
        logout: clear
    };
})();

/** 顶部短提示。type: ok / err / warn */
function toast(message, type) {
    const root = document.getElementById('toast-root');
    const el = document.createElement('div');
    el.className = 'toast ' + (type || 'ok');
    el.textContent = message;
    root.appendChild(el);
    setTimeout(function () {
        el.style.opacity = '0';
        el.style.transform = 'translateY(-6px)';
        el.style.transition = 'all .25s ease';
        setTimeout(function () { el.remove(); }, 260);
    }, 2600);
}
