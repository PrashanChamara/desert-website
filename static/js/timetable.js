(() => {
    const tabs = Array.from(document.querySelectorAll('[data-centre-tab]'));
    const panels = Array.from(document.querySelectorAll('.dc-schedule-panel[data-centre]'));
    const today = new Intl.DateTimeFormat("en-GB", {weekday: "long", timeZone: "Asia/Dubai"}).format(new Date());
    document.querySelectorAll(".dc-day-card h4").forEach(day => {
        if (day.textContent.trim() === today) day.setAttribute("aria-current", "date");
    });
    const requestedCentre = new URLSearchParams(window.location.search).get('centre')?.toUpperCase();
    const requestedTab = tabs.find((tab) => tab.dataset.centreTab === requestedCentre);

    const category = document.querySelector('#session-filter');
    const group = document.querySelector('#group-filter');
    function filterDays() {
        const panel = panels.find(item => !item.hidden);
        // Individual coaching has no age labels. Never infer a squad from its time.
        const sessions = Array.from(panel.querySelectorAll('[data-programme]'));
        const available = new Set(sessions.map(session => session.dataset.programme.split(' · '))
            .filter(([kind]) => !category.value || kind === category.value)
            .map(([, label]) => label).filter(Boolean));
        group.disabled = available.size === 0;
        if (!available.has(group.value)) group.value = '';
        for (const option of group.options) {
            option.disabled = Boolean(option.value) && !available.has(option.value);
        }
        let matches = 0;
        for (const day of panel.querySelectorAll('.dc-day-card:not(.dc-day-closed)')) {
            const previous = matches;
            for (const session of day.querySelectorAll('[data-programme]')) {
                const [kind, label] = session.dataset.programme.split(' · ');
                session.hidden = (category.value && category.value !== kind) ||
                    (group.value && group.value !== label);
                if (!session.hidden) matches++;
            }
            day.querySelector('.no-match').hidden = previous !== matches;
        }
        document.querySelector('#sessions-found').textContent =
            panel.dataset.centre + ' · ' + matches + (matches === 1 ? ' session' : ' sessions');
    }
    category.addEventListener('change', filterDays);
    group.addEventListener('change', filterDays);
    document.querySelector('#clear-filters').addEventListener('click', () => {
        category.value = group.value = '';
        filterDays();
    });

    function selectCentre(tab, moveFocus = false, updateUrl = true) {
        const centre = tab.dataset.centreTab;
        tabs.forEach((item) => {
            const selected = item === tab;
            item.setAttribute('aria-selected', String(selected));
            item.tabIndex = selected ? 0 : -1;
        });
        panels.forEach((panel) => {
            panel.hidden = panel.dataset.centre !== centre;
        });
        filterDays();
        if (updateUrl) {
            const url = new URL(location.href);
            url.searchParams.set('centre', centre);
            url.hash = 'weekly-schedule';
            history.replaceState(history.state, '', url);
        }
        if (moveFocus) tab.focus();
    }

    tabs.forEach((tab, index) => {
        tab.addEventListener('click', () => selectCentre(tab));
        tab.addEventListener('keydown', (event) => {
            let next = index;
            if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (index + 1) % tabs.length;
            else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (index - 1 + tabs.length) % tabs.length;
            else if (event.key === 'Home') next = 0;
            else if (event.key === 'End') next = tabs.length - 1;
            else return;
            event.preventDefault();
            selectCentre(tabs[next], true);
        });
    });
    if (tabs.length) selectCentre(requestedTab || tabs.find((tab) => tab.getAttribute('aria-selected') === 'true') || tabs[0], false, false);

})();
