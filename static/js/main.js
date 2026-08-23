/**
 * Inspiro - Frontend JavaScript
 * Handles UI interactions, API calls, and rendering.
 */

(function () {
    'use strict';

    // --- State ---
    let currentTab = 'capture';
    let currentFilter = 'new';
    let libraryOffset = 0;
    let libraryCategory = '全部';
    let librarySearch = '';
    let searchDebounce = null;

    // --- DOM Elements ---
    const $ = (id) => document.getElementById(id);

    const tabs = document.querySelectorAll('.tab');
    const tabContents = document.querySelectorAll('.tab-content');

    const inspirationTitle = $('inspirationTitle');
    const inspirationContent = $('inspirationContent');
    const saveInspirationBtn = $('saveInspirationBtn');
    const charCount = $('charCount');
    const classificationResult = $('classificationResult');
    const recentList = $('recentList');

    const searchInput = $('searchInput');
    const categoryFilter = $('categoryFilter');
    const categoryOverview = $('categoryOverview');
    const libraryList = $('libraryList');
    const loadMoreBtn = $('loadMoreBtn');
    const loadMoreWrap = $('loadMoreWrap');

    const topicsList = $('topicsList');
    const generateTopicsBtn = $('generateTopicsBtn');
    const filterBtns = document.querySelectorAll('.filter-btn');

    const themeToggle = $('themeToggle');
    const notificationBtn = $('notificationBtn');
    const notifBadge = $('notifBadge');
    const notifModal = $('notifModal');
    const notifModalBody = $('notifModalBody');
    const closeNotifModal = $('closeNotifModal');

    const saveSettingsBtn = $('saveSettingsBtn');
    const triggerNowBtn = $('triggerNowBtn');
    const statsContent = $('statsContent');
    const toast = $('toast');

    // === Category info (mirrored from backend) ===
    const CATEGORY_INFO = {
        '科技创新': { icon: '🚀', color: '#6366f1' },
        '商业创业': { icon: '💼', color: '#f59e0b' },
        '生活感悟': { icon: '🌱', color: '#10b981' },
        '学习教育': { icon: '📚', color: '#3b82f6' },
        '健康运动': { icon: '💪', color: '#ef4444' },
        '旅行探索': { icon: '🌍', color: '#06b6d4' },
        '美食烹饪': { icon: '🍜', color: '#f97316' },
        '金融理财': { icon: '💰', color: '#eab308' },
        '创意设计': { icon: '🎨', color: '#ec4899' },
        '职场发展': { icon: '🎯', color: '#8b5cf6' },
        '其他': { icon: '📝', color: '#6b7280' },
    };

    // === Init ===
    function init() {
        initTheme();
        bindEvents();
        loadRecent();
        loadLibrary();
        loadTopics();
        loadSettings();
        loadStats();
        checkNewTopics();
        // Poll for new topics every 2 minutes
        setInterval(checkNewTopics, 120000);
    }

    // === Theme ===
    function initTheme() {
        const saved = localStorage.getItem('inspiro-theme');
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        if (saved === 'dark' || (!saved && prefersDark)) {
            document.documentElement.setAttribute('data-theme', 'dark');
        }
    }

    // === Events ===
    function bindEvents() {
        // Tab switching
        tabs.forEach(tab => {
            tab.addEventListener('click', () => switchTab(tab.dataset.tab));
        });

        // Save inspiration
        saveInspirationBtn.addEventListener('click', saveInspiration);
        inspirationContent.addEventListener('input', updateCharCount);
        inspirationContent.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                e.preventDefault();
                saveInspiration();
            }
        });

        // View all button
        $('viewAllBtn').addEventListener('click', () => switchTab('library'));

        // Library
        searchInput.addEventListener('input', () => {
            clearTimeout(searchDebounce);
            searchDebounce = setTimeout(() => {
                librarySearch = searchInput.value.trim();
                libraryOffset = 0;
                loadLibrary(false);
            }, 300);
        });

        categoryFilter.addEventListener('change', () => {
            libraryCategory = categoryFilter.value;
            libraryOffset = 0;
            loadLibrary(false);
        });

        loadMoreBtn.addEventListener('click', () => loadLibrary(true));

        // Topics
        generateTopicsBtn.addEventListener('click', generateTopics);
        filterBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                filterBtns.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                currentFilter = btn.dataset.filter;
                loadTopics();
            });
        });

        // Theme
        themeToggle.addEventListener('click', () => {
            const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
            if (isDark) {
                document.documentElement.removeAttribute('data-theme');
                localStorage.setItem('inspiro-theme', 'light');
            } else {
                document.documentElement.setAttribute('data-theme', 'dark');
                localStorage.setItem('inspiro-theme', 'dark');
            }
        });

        // Notifications
        notificationBtn.addEventListener('click', showNotifModal);
        closeNotifModal.addEventListener('click', () => {
            notifModal.style.display = 'none';
        });
        notifModal.addEventListener('click', (e) => {
            if (e.target === notifModal) notifModal.style.display = 'none';
        });

        // Settings
        saveSettingsBtn.addEventListener('click', saveSettings);
        triggerNowBtn.addEventListener('click', triggerScheduler);
    }

    // === Tab Switching ===
    function switchTab(tabName) {
        currentTab = tabName;
        tabs.forEach(t => t.classList.toggle('active', t.dataset.tab === tabName));
        tabContents.forEach(c => c.classList.toggle('active', c.id === `tab-${tabName}`));
    }

    // === API Helpers ===
    async function api(url, options = {}) {
        const resp = await fetch(url, {
            headers: { 'Content-Type': 'application/json' },
            ...options,
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.error || 'Request failed');
        return data;
    }

    // === Save Inspiration ===
    async function saveInspiration() {
        const content = inspirationContent.value.trim();
        if (!content) {
            showToast('请输入灵感内容');
            return;
        }

        saveInspirationBtn.disabled = true;
        saveInspirationBtn.textContent = '⏳ 分析中...';

        try {
            const result = await api('/api/inspirations', {
                method: 'POST',
                body: JSON.stringify({
                    content: content,
                    title: inspirationTitle.value.trim(),
                }),
            });

            // Show classification result
            showClassification(result.classification);

            // Clear form
            inspirationContent.value = '';
            inspirationTitle.value = '';
            updateCharCount();

            showToast('✨ 灵感已记录！');
            loadRecent();
            loadStats();
        } catch (err) {
            showToast('❌ ' + err.message);
        } finally {
            saveInspirationBtn.disabled = false;
            saveInspirationBtn.textContent = '✨ 记录灵感';
        }
    }

    function showClassification(cls) {
        classificationResult.style.display = 'block';
        const info = CATEGORY_INFO[cls.category] || CATEGORY_INFO['其他'];

        const catChip = $('resultCategory');
        catChip.innerHTML = `<span class="cat-icon">${info.icon}</span><span class="cat-name">${cls.category}</span>`;
        catChip.style.color = info.color;
        catChip.style.borderColor = info.color;
        catChip.style.background = info.color + '15';

        const confPct = Math.round(cls.confidence * 100);
        $('resultConfidence').style.width = confPct + '%';
        $('confidenceText').textContent = `置信度 ${confPct}%`;

        const tagsWrap = $('resultTags');
        tagsWrap.innerHTML = '';
        if (cls.tags && cls.tags.length > 0) {
            cls.tags.forEach(tag => {
                const chip = document.createElement('span');
                chip.className = 'tag-chip';
                chip.textContent = tag;
                tagsWrap.appendChild(chip);
            });
        } else {
            tagsWrap.innerHTML = '<span class="tag-chip" style="opacity:0.5">无标签</span>';
        }

        classificationResult.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    function updateCharCount() {
        const len = inspirationContent.value.length;
        charCount.textContent = `${len} / 5000`;
        charCount.style.color = len > 4500 ? 'var(--danger)' : '';
    }

    // === Recent Inspirations ===
    async function loadRecent() {
        try {
            const data = await api('/api/inspirations?limit=5');
            renderInspirations(recentList, data.inspirations, false);
        } catch (err) {
            console.error('Failed to load recent:', err);
        }
    }

    function renderInspirations(container, inspirations, showActions = true) {
        if (!inspirations || inspirations.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <p>暂无记录</p>
                    <span>开始记录你的灵感吧！</span>
                </div>`;
            return;
        }

        container.innerHTML = '';
        inspirations.forEach(insp => {
            const info = CATEGORY_INFO[insp.category] || CATEGORY_INFO['其他'];
            const time = formatTime(insp.created_at);

            const item = document.createElement('div');
            item.className = 'inspiration-item';
            item.innerHTML = `
                <div class="insp-main">
                    ${insp.title ? `<div class="insp-title">${escapeHtml(insp.title)}</div>` : ''}
                    <div class="insp-content">${escapeHtml(insp.content)}</div>
                    <div class="insp-meta">
                        <span class="insp-category" style="background:${info.color}15;color:${info.color}">
                            ${info.icon} ${insp.category}
                        </span>
                        <span class="insp-time">${time}</span>
                    </div>
                </div>
                ${showActions ? `
                <div class="insp-actions">
                    <button class="action-btn" title="删除" onclick="deleteInspiration(${insp.id})">🗑</button>
                </div>` : ''}
            `;
            container.appendChild(item);
        });
    }

    // Global delete function (needed for inline onclick)
    window.deleteInspiration = async function (id) {
        if (!confirm('确定删除这条灵感吗？')) return;
        try {
            await api(`/api/inspirations/${id}`, { method: 'DELETE' });
            showToast('已删除');
            loadRecent();
            loadLibrary(false);
            loadStats();
        } catch (err) {
            showToast('❌ ' + err.message);
        }
    };

    // === Library ===
    async function loadLibrary(append = false) {
        if (!append) libraryOffset = 0;
        const params = new URLSearchParams({
            limit: 20,
            offset: libraryOffset,
            category: libraryCategory,
        });
        if (librarySearch) params.set('search', librarySearch);

        try {
            const data = await api(`/api/inspirations?${params}`);

            if (append) {
                const existing = libraryList.querySelectorAll('.inspiration-item').length;
                if (existing === 0) {
                    renderInspirations(libraryList, data.inspirations);
                } else {
                    appendInspirations(libraryList, data.inspirations);
                }
            } else {
                renderInspirations(libraryList, data.inspirations);
            }

            libraryOffset += data.inspirations.length;
            const hasMore = libraryOffset < data.total;
            loadMoreWrap.style.display = hasMore ? 'block' : 'none';
        } catch (err) {
            console.error('Failed to load library:', err);
        }
    }

    function appendInspirations(container, inspirations) {
        inspirations.forEach(insp => {
            const info = CATEGORY_INFO[insp.category] || CATEGORY_INFO['其他'];
            const time = formatTime(insp.created_at);
            const item = document.createElement('div');
            item.className = 'inspiration-item';
            item.innerHTML = `
                <div class="insp-main">
                    ${insp.title ? `<div class="insp-title">${escapeHtml(insp.title)}</div>` : ''}
                    <div class="insp-content">${escapeHtml(insp.content)}</div>
                    <div class="insp-meta">
                        <span class="insp-category" style="background:${info.color}15;color:${info.color}">
                            ${info.icon} ${insp.category}
                        </span>
                        <span class="insp-time">${time}</span>
                    </div>
                </div>
                <div class="insp-actions">
                    <button class="action-btn" title="删除" onclick="deleteInspiration(${insp.id})">🗑</button>
                </div>
            `;
            container.appendChild(item);
        });
    }

    async function loadCategoryStats() {
        try {
            const data = await api('/api/stats');
            const overview = categoryOverview;
            overview.innerHTML = '';

            // "All" chip
            const allChip = document.createElement('div');
            allChip.className = `cat-stat ${libraryCategory === '全部' ? 'active' : ''}`;
            allChip.innerHTML = `📋 全部 <span class="count">${data.total_inspirations}</span>`;
            allChip.addEventListener('click', () => {
                libraryCategory = '全部';
                categoryFilter.value = '全部';
                loadLibrary(false);
                loadCategoryStats();
            });
            overview.appendChild(allChip);

            // Category chips
            data.category_stats.forEach(stat => {
                const info = CATEGORY_INFO[stat.category] || CATEGORY_INFO['其他'];
                const chip = document.createElement('div');
                chip.className = `cat-stat ${libraryCategory === stat.category ? 'active' : ''}`;
                chip.innerHTML = `${info.icon} ${stat.category} <span class="count">${stat.count}</span>`;
                chip.addEventListener('click', () => {
                    libraryCategory = stat.category;
                    categoryFilter.value = stat.category;
                    loadLibrary(false);
                    loadCategoryStats();
                });
                overview.appendChild(chip);
            });

            // Update library badge
            $('libraryBadge').textContent = data.total_inspirations || '';
        } catch (err) {
            console.error('Failed to load stats:', err);
        }
    }

    // === Topics ===
    async function loadTopics() {
        const params = currentFilter ? `?status=${currentFilter}` : '';
        try {
            const data = await api(`/api/topics${params}`);
            renderTopics(data.topics);
            updateTopicsBadge();
        } catch (err) {
            console.error('Failed to load topics:', err);
        }
    }

    function renderTopics(topics) {
        if (!topics || topics.length === 0) {
            topicsList.innerHTML = `
                <div class="empty-state" style="grid-column: 1/-1">
                    <p>暂无选题推荐</p>
                    <span>积累更多灵感后，AI 将自动生成选题建议</span>
                </div>`;
            return;
        }

        topicsList.innerHTML = '';
        topics.forEach((topic, idx) => {
            const info = CATEGORY_INFO[topic.category] || CATEGORY_INFO['其他'];
            const scorePct = Math.round(topic.score * 100);
            const time = formatTime(topic.created_at);

            const card = document.createElement('div');
            card.className = 'topic-card';
            card.style.animationDelay = `${idx * 0.06}s`;
            card.innerHTML = `
                <div class="topic-header">
                    <div class="topic-title">${escapeHtml(topic.title)}</div>
                    <div class="topic-score" title="推荐指数">
                        ${scorePct}<small>指数</small>
                    </div>
                </div>
                <span class="topic-category" style="background:${info.color}15;color:${info.color}">
                    ${info.icon} ${topic.category}
                </span>
                <div class="topic-desc">${escapeHtml(topic.description)}</div>
                <div class="topic-meta">📅 ${time}</div>
                <div class="topic-actions">
                    ${topic.status === 'new' ? `
                        <button class="btn btn-primary" onclick="updateTopicStatus(${topic.id}, 'approved')">✅ 采纳</button>
                        <button class="btn btn-secondary" onclick="updateTopicStatus(${topic.id}, 'rejected')">❌ 忽略</button>
                    ` : `
                        <span class="status-badge ${topic.status}">${statusText(topic.status)}</span>
                        ${topic.status === 'approved' ? `
                            <button class="btn btn-secondary" onclick="updateTopicStatus(${topic.id}, 'used')">📝 标记已使用</button>
                        ` : ''}
                    `}
                    <button class="action-btn" title="删除" onclick="deleteTopic(${topic.id})">🗑</button>
                </div>
            `;
            topicsList.appendChild(card);
        });
    }

    function statusText(status) {
        const map = { new: '新推荐', approved: '已采纳', rejected: '已忽略', used: '已使用' };
        return map[status] || status;
    }

    window.updateTopicStatus = async function (id, status) {
        try {
            await api(`/api/topics/${id}/status`, {
                method: 'PUT',
                body: JSON.stringify({ status: status }),
            });
            showToast('状态已更新');
            loadTopics();
        } catch (err) {
            showToast('❌ ' + err.message);
        }
    };

    window.deleteTopic = async function (id) {
        if (!confirm('确定删除这个选题吗？')) return;
        try {
            await api(`/api/topics/${id}`, { method: 'DELETE' });
            showToast('已删除');
            loadTopics();
            updateTopicsBadge();
        } catch (err) {
            showToast('❌ ' + err.message);
        }
    };

    async function generateTopics() {
        generateTopicsBtn.disabled = true;
        generateTopicsBtn.textContent = '⏳ 生成中...';

        try {
            const result = await api('/api/topics/generate', { method: 'POST' });
            if (result.topics.length > 0) {
                showToast(`✨ 生成了 ${result.topics.length} 个新选题！`);
            } else {
                showToast('暂时没有足够的新灵感生成选题，先去记录更多灵感吧');
            }
            loadTopics();
        } catch (err) {
            showToast('❌ ' + err.message);
        } finally {
            generateTopicsBtn.disabled = false;
            generateTopicsBtn.textContent = '🔄 手动生成选题';
        }
    }

    async function updateTopicsBadge() {
        try {
            const data = await api('/api/topics?status=new&limit=1');
            const count = data.total;
            const badge = $('topicsBadge');
            if (count > 0) {
                badge.textContent = count > 99 ? '99+' : count;
                badge.style.display = 'inline-block';
            } else {
                badge.style.display = 'none';
            }
        } catch (err) { /* ignore */ }
    }

    // === New topic notification ===
    let lastNotifiedCount = -1;

    async function checkNewTopics() {
        try {
            const data = await api('/api/topics?status=new&limit=5');
            if (data.total > 0) {
                notifBadge.style.display = 'block';
                // Browser notification - only when the count actually changed
                if (data.total !== lastNotifiedCount &&
                    'Notification' in window && Notification.permission === 'granted') {
                    new Notification('✨ Inspiro 新选题推荐', {
                        body: `你有 ${data.total} 个新的选题建议，点击查看！`,
                    });
                }
            } else {
                notifBadge.style.display = 'none';
            }
            lastNotifiedCount = data.total;
        } catch (err) { /* ignore */ }
    }

    function showNotifModal() {
        notifModal.style.display = 'flex';
        notifBadge.style.display = 'none';

        api('/api/topics?status=new&limit=10')
            .then(data => {
                if (data.topics.length === 0) {
                    notifModalBody.innerHTML = `
                        <div class="empty-state">
                            <p>暂无新推荐</p>
                            <span>积累灵感后 AI 将自动推送选题</span>
                        </div>`;
                    return;
                }
                notifModalBody.innerHTML = '';
                data.topics.forEach(t => {
                    const div = document.createElement('div');
                    div.className = 'notif-topic';
                    div.innerHTML = `
                        <h4>${escapeHtml(t.title)}</h4>
                        <p>${escapeHtml(t.description)}</p>
                    `;
                    div.addEventListener('click', () => {
                        notifModal.style.display = 'none';
                        switchTab('topics');
                    });
                    notifModalBody.appendChild(div);
                });
            })
            .catch(() => {
                notifModalBody.innerHTML = '<div class="empty-state"><p>加载失败</p></div>';
            });
    }

    // Request notification permission
    if ('Notification' in window && Notification.permission === 'default') {
        setTimeout(() => Notification.requestPermission(), 3000);
    }

    // === Settings ===
    async function loadSettings() {
        try {
            const settings = await api('/api/settings');
            $('autoPushEnabled').checked = settings.auto_push_enabled === 'true';
            $('pushInterval').value = settings.auto_push_interval_hours || '6';
            $('topicsPerPush').value = settings.topics_per_push || '5';
            $('minInspirations').value = settings.min_inspirations_for_topic || '2';
        } catch (err) {
            console.error('Failed to load settings:', err);
        }
    }

    async function saveSettings() {
        const settings = {
            auto_push_enabled: $('autoPushEnabled').checked ? 'true' : 'false',
            auto_push_interval_hours: $('pushInterval').value,
            topics_per_push: $('topicsPerPush').value,
            min_inspirations_for_topic: $('minInspirations').value,
        };
        try {
            await api('/api/settings', {
                method: 'PUT',
                body: JSON.stringify(settings),
            });
            showToast('✅ 设置已保存');
        } catch (err) {
            showToast('❌ ' + err.message);
        }
    }

    async function triggerScheduler() {
        triggerNowBtn.disabled = true;
        try {
            const result = await api('/api/scheduler/trigger', { method: 'POST' });
            showToast(`✨ 已触发推送，当前有 ${result.new_topics} 个新选题`);
            loadTopics();
        } catch (err) {
            showToast('❌ ' + err.message);
        } finally {
            triggerNowBtn.disabled = false;
        }
    }

    // === Stats ===
    async function loadStats() {
        try {
            const data = await api('/api/stats');
            statsContent.innerHTML = `
                <div class="stat-box">
                    <div class="value">${data.total_inspirations}</div>
                    <div class="label">灵感总数</div>
                </div>
                <div class="stat-box">
                    <div class="value">${data.total_topics}</div>
                    <div class="label">累计选题</div>
                </div>
                <div class="stat-box">
                    <div class="value">${data.new_topics}</div>
                    <div class="label">新待处理选题</div>
                </div>
                <div class="stat-box">
                    <div class="value">${data.category_stats.length}</div>
                    <div class="label">涉及分类数</div>
                </div>
            `;
            loadCategoryStats();
        } catch (err) {
            console.error('Failed to load stats:', err);
        }
    }

    // === Helpers ===
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function formatTime(isoString) {
        try {
            const date = new Date(isoString);
            const now = new Date();
            const diffMs = now - date;
            const diffMin = Math.floor(diffMs / 60000);

            if (diffMin < 1) return '刚刚';
            if (diffMin < 60) return `${diffMin} 分钟前`;

            const diffHour = Math.floor(diffMin / 60);
            if (diffHour < 24) return `${diffHour} 小时前`;

            const diffDay = Math.floor(diffHour / 24);
            if (diffDay < 7) return `${diffDay} 天前`;

            const y = date.getFullYear();
            const m = String(date.getMonth() + 1).padStart(2, '0');
            const d = String(date.getDate()).padStart(2, '0');
            return `${y}-${m}-${d}`;
        } catch {
            return '';
        }
    }

    function showToast(message) {
        toast.textContent = message;
        toast.classList.add('show');
        clearTimeout(toast._timer);
        toast._timer = setTimeout(() => toast.classList.remove('show'), 2500);
    }

    // === Start ===
    init();
})();
