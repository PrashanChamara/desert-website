(() => {
    const overlay = document.getElementById('dcVideoOverlay');
    const player = document.getElementById('dcVideoPlayer');
    const title = document.getElementById('dcVideoTitle');
    const close = overlay?.querySelector('.dc-video-close');
    let lastTrigger = null;

    function closeVideo() {
        if (!overlay || !player) return;
        player.pause();
        player.removeAttribute('src');
        player.removeAttribute('poster');
        player.load();
        overlay.hidden = true;
        document.body.style.overflow = '';
        lastTrigger?.focus();
    }

    document.querySelectorAll('[data-video-src]').forEach((trigger) => {
        trigger.addEventListener('click', () => {
            if (!overlay || !player) return;
            lastTrigger = trigger;
            const videoUrl = trigger.dataset.videoSrc;
            const label = trigger.dataset.videoTitle || 'Desert Cubs video';
            player.pause();
            player.src = videoUrl;
            player.poster = trigger.querySelector('img')?.src || '';
            player.setAttribute('aria-label', label);
            title.textContent = label;
            overlay.hidden = false;
            document.body.style.overflow = 'hidden';
            player.load();
            close?.focus();
            const playRequest = player.play();
            if (playRequest && typeof playRequest.catch === 'function') playRequest.catch(() => { if (!overlay.hidden) player.focus(); });
        });
    });

    close?.addEventListener('click', closeVideo);
    overlay?.addEventListener('keydown', (event) => {
        if (event.key !== 'Tab' || !player || !close) return;
        if (event.shiftKey && document.activeElement === close) {
            event.preventDefault();
            player.focus();
        } else if (!event.shiftKey && document.activeElement === player) {
            event.preventDefault();
            close.focus();
        }
    });
    overlay?.addEventListener('click', (event) => {
        if (event.target === overlay) closeVideo();
    });
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && overlay && !overlay.hidden) closeVideo();
    });

    const mascot = document.querySelector('[data-mascot]');
    const mascotVideo = mascot?.querySelector('video');
    const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
    if (mascot && mascotVideo) {
        function useStaticFallback() {
            mascotVideo.pause();
            mascot.classList.add('is-static');
        }

        function startMascotVideo() {
            if (document.hidden || motionPreference.matches) {
                useStaticFallback();
                return;
            }
            mascotVideo.play().then(() => mascot.classList.remove('is-static')).catch(useStaticFallback);
        }

        mascotVideo.addEventListener('error', useStaticFallback);
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) mascotVideo.pause();
            else startMascotVideo();
        });
        motionPreference.addEventListener?.('change', (event) => {
            if (event.matches) useStaticFallback();
            else startMascotVideo();
        });
        if (document.documentElement.hasAttribute('data-christmas-active')) {
            document.addEventListener('desertcubs:christmas-expired', startMascotVideo, { once: true });
        } else {
            startMascotVideo();
        }
    }

})();
