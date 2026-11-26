/* =========================================================================
   charts.js —— 手写 SVG 图表
   为什么不用 ECharts：本机没有网络，拿不到 ECharts 的脚本；
   而且参考图的风格是「轻、透、圆角」，手写 SVG 反而更容易贴合配色。
   每个函数只做一件事：接收数据 → 返回一串 SVG 字符串，由调用方塞进 DOM。
   ========================================================================= */

const Charts = (function () {

    // 与 style.css 里的变量保持一致（SVG 里不能直接用 CSS 变量做属性时用这些常量）
    const COLORS = ['#2b6be8', '#7fd9ee', '#ff8a3d', '#dce867', '#ff9ec4', '#9db8d8'];

    function esc(s) {
        return String(s == null ? '' : s)
            .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    /** 环形图：用于「学籍状态分布」 */
    function donut(data, opt) {
        const options = opt || {};
        const size = options.size || 220;
        const stroke = options.stroke || 24;
        const r = (size - stroke) / 2 - 6;
        const cx = size / 2, cy = size / 2;
        const total = data.reduce(function (a, d) { return a + d.value; }, 0) || 1;
        const C = 2 * Math.PI * r;

        let offset = 0;
        let arcs = '';
        data.forEach(function (d, i) {
            const frac = d.value / total;
            const len = frac * C;
            const color = COLORS[i % COLORS.length];
            // stroke-dashoffset 用负数实现顺时针推进，避免每段都旋转
            arcs += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="' + color +
                '" stroke-width="' + stroke + '" stroke-dasharray="' + len.toFixed(2) + ' ' + (C - len).toFixed(2) +
                '" stroke-dashoffset="' + (-offset * C).toFixed(2) + '" transform="rotate(-90 ' + cx + ' ' + cy + ')" ' +
                'stroke-linecap="butt"/>';
            offset += frac;
        });

        return '<svg viewBox="0 0 ' + size + ' ' + size + '" width="' + size + '" height="' + size + '">' +
            '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="#eef5fd" stroke-width="' + stroke + '"/>' +
            arcs +
            '<text x="' + cx + '" y="' + (cy - 2) + '" text-anchor="middle" font-size="30" font-weight="800" fill="#14345f">' + total + '</text>' +
            '<text x="' + cx + '" y="' + (cy + 20) + '" text-anchor="middle" font-size="11" fill="#8aa3c4" letter-spacing="2">STUDENTS</text>' +
            '</svg>';
    }

    /** 纵向柱状图：用于「成绩分布」 */
    function vbars(data, opt) {
        const options = opt || {};
        const W = 340, H = 200, padL = 34, padB = 30, padT = 16;
        const innerW = W - padL - 12;
        const innerH = H - padB - padT;
        const max = Math.max.apply(null, data.map(function (d) { return d.value; }).concat([1]));
        const top = max * 1.18;
        const step = innerW / data.length;
        const bw = Math.min(34, step * 0.52);

        let grid = '';
        [0, 0.25, 0.5, 0.75, 1].forEach(function (p) {
            const y = padT + innerH - innerH * p;
            grid += '<line x1="' + padL + '" y1="' + y + '" x2="' + (W - 8) + '" y2="' + y +
                '" stroke="#e8f1fb" stroke-dasharray="3 5"/>' +
                '<text x="' + (padL - 8) + '" y="' + (y + 3.5) + '" text-anchor="end" font-size="9.5" fill="#a9bcd4">' +
                Math.round(top * p) + '</text>';
        });

        let bars = '';
        data.forEach(function (d, i) {
            const h = Math.max(2, innerH * (d.value / top));
            const x = padL + step * i + (step - bw) / 2;
            const y = padT + innerH - h;
            bars += '<rect x="' + x + '" y="' + y + '" width="' + bw + '" height="' + h + '" rx="7" fill="url(#barGrad)"/>' +
                '<text x="' + (x + bw / 2) + '" y="' + (y - 6) + '" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1b52c4">' + d.value + '</text>' +
                '<text x="' + (x + bw / 2) + '" y="' + (H - 10) + '" text-anchor="middle" font-size="10" fill="#8aa3c4">' + esc(d.name) + '</text>';
        });

        return '<svg viewBox="0 0 ' + W + ' ' + H + '">' +
            '<defs><linearGradient id="barGrad" x1="0" y1="0" x2="0" y2="1">' +
            '<stop offset="0%" stop-color="#6ea3ff"/><stop offset="100%" stop-color="#2b6be8"/>' +
            '</linearGradient></defs>' + grid + bars + '</svg>';
    }

    /** 折线面积图：用于「异动趋势」 */
    function line(data, opt) {
        const options = opt || {};
        const W = 340, H = 190, padL = 34, padR = 14, padB = 28, padT = 18;
        const innerW = W - padL - padR;
        const innerH = H - padB - padT;
        const max = Math.max.apply(null, data.map(function (d) { return d.value; }).concat([1]));
        const top = max * 1.35;
        const n = Math.max(data.length, 1);
        const stepX = n > 1 ? innerW / (n - 1) : 0;

        const pts = data.map(function (d, i) {
            const x = padL + stepX * i;
            const y = padT + innerH - innerH * (d.value / top);
            return { x: x, y: y, d: d };
        });

        let grid = '';
        [0, 0.5, 1].forEach(function (p) {
            const y = padT + innerH - innerH * p;
            grid += '<line x1="' + padL + '" y1="' + y + '" x2="' + (W - padR) + '" y2="' + y +
                '" stroke="#e8f1fb" stroke-dasharray="3 5"/>';
        });

        const linePath = pts.map(function (p, i) { return (i === 0 ? 'M' : 'L') + p.x + ' ' + p.y; }).join(' ');
        const areaPath = linePath + ' L' + (pts[n - 1].x) + ' ' + (padT + innerH) + ' L' + pts[0].x + ' ' + (padT + innerH) + ' Z';

        let dots = '';
        pts.forEach(function (p) {
            dots += '<circle cx="' + p.x + '" cy="' + p.y + '" r="3.6" fill="#fff" stroke="#2b6be8" stroke-width="2.2"/>' +
                '<text x="' + p.x + '" y="' + (p.y - 11) + '" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1b52c4">' + p.d.value + '</text>' +
                '<text x="' + p.x + '" y="' + (H - 9) + '" text-anchor="middle" font-size="9.5" fill="#8aa3c4">' + esc(p.d.name) + '</text>';
        });

        return '<svg viewBox="0 0 ' + W + ' ' + H + '">' +
            '<defs><linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">' +
            '<stop offset="0%" stop-color="#2b6be8" stop-opacity=".28"/>' +
            '<stop offset="100%" stop-color="#2b6be8" stop-opacity="0"/>' +
            '</linearGradient></defs>' +
            grid +
            '<path d="' + areaPath + '" fill="url(#areaGrad)"/>' +
            '<path d="' + linePath + '" fill="none" stroke="#2b6be8" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>' +
            dots + '</svg>';
    }

    /** 横向条形图：用于「各专业人数」，专业名较长时比柱状图好读 */
    function hbars(data, opt) {
        const options = opt || {};
        const rowH = 30;
        const W = 340, padL = 96, padR = 42;
        const H = Math.max(80, data.length * rowH + 14);
        const max = Math.max.apply(null, data.map(function (d) { return d.value; }).concat([1]));
        const innerW = W - padL - padR;

        let rows = '';
        data.forEach(function (d, i) {
            const y = 10 + i * rowH;
            const w = Math.max(4, innerW * (d.value / max));
            const color = i % 2 === 0 ? '#2b6be8' : '#7fd9ee';
            rows += '<text x="' + (padL - 10) + '" y="' + (y + 13) + '" text-anchor="end" font-size="10.5" fill="#4a6b96">' + esc(d.name) + '</text>' +
                '<rect x="' + padL + '" y="' + (y + 3) + '" width="' + innerW + '" height="13" rx="7" fill="#f0f6fd"/>' +
                '<rect x="' + padL + '" y="' + (y + 3) + '" width="' + w.toFixed(1) + '" height="13" rx="7" fill="' + color + '"/>' +
                '<text x="' + (padL + w + 8) + '" y="' + (y + 13.5) + '" font-size="10.5" font-weight="700" fill="#1b52c4">' + d.value + '</text>';
        });
        return '<svg viewBox="0 0 ' + W + ' ' + H + '">' + rows + '</svg>';
    }

    /** 学分进度环：用于学生详情 */
    function ring(percent, opt) {
        const options = opt || {};
        const size = 116, stroke = 10;
        const r = (size - stroke) / 2 - 2;
        const C = 2 * Math.PI * r;
        const p = Math.max(0, Math.min(100, percent));
        const len = C * p / 100;
        const color = options.color || '#2b6be8';
        return '<svg viewBox="0 0 ' + size + ' ' + size + '" width="' + size + '" height="' + size + '">' +
            '<circle cx="' + size / 2 + '" cy="' + size / 2 + '" r="' + r + '" fill="none" stroke="#edf4fc" stroke-width="' + stroke + '"/>' +
            '<circle cx="' + size / 2 + '" cy="' + size / 2 + '" r="' + r + '" fill="none" stroke="' + color +
            '" stroke-width="' + stroke + '" stroke-linecap="round" stroke-dasharray="' + len.toFixed(1) + ' ' + (C - len).toFixed(1) +
            '" transform="rotate(-90 ' + size / 2 + ' ' + size / 2 + ')"/>' +
            '</svg>';
    }

    return { donut: donut, vbars: vbars, line: line, hbars: hbars, ring: ring, colors: COLORS };
})();
