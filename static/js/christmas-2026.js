(() => {
    'use strict';

    const root = document.documentElement;
    if (!root.hasAttribute('data-christmas-active')) return;

    const statusUrl = '/api/seasonal-theme-status';
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let timer = null;
    let poll = null;
    let frame = null;
    let canvas = null;
    let context = null;
    let drawSnow = null;
    let resizeSnow = null;

    function removeSeason() {
        if (!root.hasAttribute('data-christmas-active')) return;
        root.removeAttribute('data-christmas-active');
        root.removeAttribute('data-christmas-remaining-ms');
        document.querySelectorAll('[data-seasonal], #christmasSnowfall').forEach((node) => node.remove());
        document.getElementById('christmas2026Stylesheet')?.remove();
        document.querySelectorAll('[data-mascot]').forEach((node) => { node.style.visibility = 'visible'; });
        if (timer) window.clearTimeout(timer);
        if (poll) window.clearInterval(poll);
        if (frame) window.cancelAnimationFrame(frame);
        document.dispatchEvent(new Event('desertcubs:christmas-expired'));
    }

    function scheduleExpiry(remainingMs) {
        if (timer) window.clearTimeout(timer);
        if (remainingMs <= 0) {
            removeSeason();
            return;
        }
        timer = window.setTimeout(() => checkStatus(), remainingMs);
    }

    async function checkStatus() {
        if (document.hidden) return;
        try {
            const response = await fetch(statusUrl, { cache: 'no-store', credentials: 'same-origin' });
            if (!response.ok) return;
            const status = await response.json();
            if (!status.active) {
                removeSeason();
                return;
            }
            scheduleExpiry(status.remaining_ms);
        } catch (_) {
            // Keep the server-provided deadline timer as a safe offline fallback.
        }
    }

    function startSnowfall() {
        if (reducedMotion.matches || document.hidden) return;
        if (!canvas) {
            canvas = document.createElement('canvas');
            canvas.id = 'christmasSnowfall';
            canvas.setAttribute('aria-hidden', 'true');
            document.body.prepend(canvas);
            context = canvas.getContext('2d', { alpha: true });
            if (!context) { canvas.remove(); canvas = null; return; }

            let width = 0;
            let height = 0;
            let flakes = [];
            resizeSnow = () => {
                width = window.innerWidth;
                height = window.innerHeight;
                const dpr = Math.min(window.devicePixelRatio || 1, 1.25);
                canvas.width = Math.round(width * dpr);
                canvas.height = Math.round(height * dpr);
                context.setTransform(dpr, 0, 0, dpr, 0, 0);
                const count = window.innerWidth < 600 ? 18 : (window.innerWidth < 1000 ? 28 : 42);
                flakes = Array.from({ length: count }, () => ({
                    x: Math.random() * width,
                    y: Math.random() * height,
                    radius: .7 + Math.random() * 1.7,
                    speed: .28 + Math.random() * .55,
                    drift: (Math.random() - .5) * .28,
                    alpha: .22 + Math.random() * .34,
                }));
            };
            drawSnow = () => {
                if (!canvas || document.hidden || reducedMotion.matches) { frame = null; return; }
                context.clearRect(0, 0, width, height);
                for (const flake of flakes) {
                    context.beginPath();
                    context.fillStyle = `rgba(224, 241, 255, ${flake.alpha})`;
                    context.arc(flake.x, flake.y, flake.radius, 0, Math.PI * 2);
                    context.fill();
                    flake.y += flake.speed;
                    flake.x += flake.drift;
                    if (flake.y > height + 4) { flake.y = -4; flake.x = Math.random() * width; }
                    if (flake.x < -4) flake.x = width + 4;
                    if (flake.x > width + 4) flake.x = -4;
                }
                frame = window.requestAnimationFrame(drawSnow);
            };
            resizeSnow();
            window.addEventListener('resize', resizeSnow, { passive: true });
        }
        if (!frame) frame = window.requestAnimationFrame(drawSnow);
    }

    const initialRemaining = Number(root.getAttribute('data-christmas-remaining-ms') || 0);
    scheduleExpiry(initialRemaining);
    if (!reducedMotion.matches) startSnowfall();
    poll = window.setInterval(checkStatus, 15000);
    document.addEventListener('visibilitychange', () => {
        if (document.hidden && frame) {
            window.cancelAnimationFrame(frame);
            frame = null;
        } else {
            checkStatus();
            if (!reducedMotion.matches && !frame) startSnowfall();
        }
    });
    window.addEventListener('focus', checkStatus);
    reducedMotion.addEventListener?.('change', (event) => {
        if (event.matches) {
            if (frame) window.cancelAnimationFrame(frame);
            frame = null;
            canvas?.remove();
            canvas = null;
            context = null;
            drawSnow = null;
            if (resizeSnow) window.removeEventListener('resize', resizeSnow);
            resizeSnow = null;
        } else if (!document.hidden && !canvas) {
            startSnowfall();
        }
    });
})();
