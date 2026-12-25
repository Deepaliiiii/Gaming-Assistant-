/**
 * AeroVision AI - Cognitive Telemetry & Analytics Dashboard Logic
 * Don Bosco Institute of Technology - VTU Final Year Major Project
 */

// Application State
const state = {
    activeUser: null,
    users: [],
    analytics: null,
    comparison: null,
    leaderboard: [],
    charts: {
        scores: null,
        reaction: null,
        gestures: null,
        radar: null
    }
};

// DOM Elements
const el = {
    tabs: document.querySelectorAll('.nav-tab'),
    panes: document.querySelectorAll('.tab-pane'),
    navUserAvatar: document.getElementById('nav-user-avatar'),
    navUserName: document.getElementById('nav-user-name'),
    navUserTier: document.getElementById('nav-user-tier'),
    quickProfileList: document.getElementById('quick-profile-list'),
    btnLaunch: document.getElementById('btn-launch-game'),
    btnOpenAuth: document.getElementById('btn-open-auth'),
    authModal: document.getElementById('auth-modal'),
    btnCloseModal: document.getElementById('btn-close-modal'),
    modalTabs: document.querySelectorAll('.modal-tab'),
    formLogin: document.getElementById('form-login'),
    formRegister: document.getElementById('form-register'),
    toast: document.getElementById('toast'),
    compareU1: document.getElementById('compare-user-1'),
    compareU2: document.getElementById('compare-user-2'),
    btnRunCompare: document.getElementById('btn-run-compare'),
    leaderboardBody: document.getElementById('leaderboard-table-body'),
    sessionsBody: document.getElementById('sessions-table-body'),
    compareTableBody: document.getElementById('compare-table-body'),
    mongoBadge: document.getElementById('mongo-status-badge'),
    mongoDot: document.getElementById('mongo-status-dot'),
    mongoText: document.getElementById('mongo-status-text'),
    mongoModal: document.getElementById('mongo-modal'),
    btnCloseMongoModal: document.getElementById('btn-close-mongo-modal'),
    formMongoConfig: document.getElementById('form-mongo-config'),
    mongoUriInput: document.getElementById('mongo-uri-input'),
    mongoResult: document.getElementById('mongo-test-result')
};

// ============================================================================
// Initialization
// ============================================================================
document.addEventListener('DOMContentLoaded', async () => {
    setupTabNavigation();
    setupAuthModal();
    setupGameLauncher();
    setupCompareControls();
    setupMongoModal();
    setupLeaderboardSearch();
    checkMongoStatus();
    
    await loadUsers();
    
    // Check if backend already has an active pilot set by main.py
    try {
        const activeRes = await fetch('/api/active-user');
        const activeData = await activeRes.json();
        if (activeData.status === 'success' && activeData.user) {
            selectActiveUser(activeData.user);
        } else {
            const savedUserId = localStorage.getItem('aerovision_user_id');
            const defaultUser = state.users.find(u => u.id == savedUserId) || state.users[0];
            if (defaultUser) selectActiveUser(defaultUser);
        }
    } catch (_) {
        const savedUserId = localStorage.getItem('aerovision_user_id');
        const defaultUser = state.users.find(u => u.id == savedUserId) || state.users[0];
        if (defaultUser) selectActiveUser(defaultUser);
    }

    // Periodic real-time background refresh (syncs charts when a game session is completed in main.py)
    setInterval(() => {
        if (state.activeUser) {
            loadUserAnalytics(state.activeUser.id);
            loadLeaderboard();
        }
    }, 4500);
});

function showToast(message, duration = 3500) {
    el.toast.textContent = message;
    el.toast.classList.remove('hidden');
    setTimeout(() => {
        el.toast.classList.add('hidden');
    }, duration);
}

// ============================================================================
// Navigation Tabs
// ============================================================================
function setupTabNavigation() {
    el.tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            el.tabs.forEach(t => t.classList.remove('active'));
            el.panes.forEach(p => p.classList.remove('active'));

            tab.classList.add('active');
            const targetPane = document.getElementById(tab.dataset.tab);
            if (targetPane) {
                targetPane.classList.add('active');
            }

            // Trigger re-render of charts if switching to compare
            if (tab.dataset.tab === 'tab-compare' && state.comparison) {
                renderRadarChart(state.comparison);
            } else if (tab.dataset.tab === 'tab-leaderboard') {
                loadLeaderboard();
            }
        });
    });
}

// ============================================================================
// Data Fetching: Users & Profiles
// ============================================================================
async function loadUsers() {
    try {
        const res = await fetch('/api/users');
        const data = await res.json();
        if (data.status === 'success') {
            state.users = data.users;
            renderQuickProfiles();
            populateCompareDropdowns();
        }
    } catch (err) {
        console.error('Failed to load users:', err);
        showToast('Error connecting to telemetry server.');
    }
}

function renderQuickProfiles() {
    el.quickProfileList.innerHTML = '';
    state.users.forEach(u => {
        const chip = document.createElement('div');
        chip.className = `quick-chip ${state.activeUser && state.activeUser.id === u.id ? 'active' : ''}`;
        chip.innerHTML = `<span>${u.avatar || '⚡'}</span> <strong>${u.display_name || u.username}</strong> (${u.high_score || 0} pts)`;
        chip.addEventListener('click', () => selectActiveUser(u));
        el.quickProfileList.appendChild(chip);
    });
}

function selectActiveUser(user) {
    state.activeUser = user;
    localStorage.setItem('aerovision_user_id', user.id);

    // Sync selected pilot with backend & running Pygame game
    fetch('/api/active-user', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: user.username, user_id: user.id })
    }).catch(() => {});

    // Update Header Profile Chip
    el.navUserAvatar.textContent = user.avatar || '⚡';
    el.navUserName.textContent = user.display_name || user.username;
    el.navUserTier.textContent = user.skill_tier || 'Bronze';
    el.navUserTier.className = `user-tier tier-${(user.skill_tier || 'bronze').toLowerCase()}`;

    renderQuickProfiles();
    loadUserAnalytics(user.id);
    loadLeaderboard();
}

// ============================================================================
// User Analytics & Chart Visualizations
// ============================================================================
async function loadUserAnalytics(userId) {
    try {
        const res = await fetch(`/api/user/${userId}/analytics`);
        const data = await res.json();
        if (data.status === 'success') {
            state.analytics = data.analytics;
            renderKpiMetrics(data.analytics);
            renderScoreChart(data.analytics);
            renderReactionChart(data.analytics);
            renderGestureChart(data.analytics);
            renderSessionsTable(data.analytics.recent_sessions);
            
            // Auto-trigger comparison if Player 1 is active user
            if (el.compareU1) {
                el.compareU1.value = userId;
                runComparison();
            }
        }
    } catch (err) {
        console.error('Error fetching analytics:', err);
    }
}

function renderKpiMetrics(a) {
    document.getElementById('kpi-high-score').textContent = a.high_score;
    document.getElementById('kpi-avg-score').textContent = a.avg_score;
    document.getElementById('kpi-std-score').textContent = `±${a.std_score} σ`;

    document.getElementById('kpi-reaction-time').textContent = `${a.avg_reaction_time_ms} ms`;
    document.getElementById('kpi-min-reaction').textContent = `${a.min_reaction_time_ms} ms`;
    
    // Reaction Zone label
    const zoneEl = document.getElementById('kpi-reaction-zone');
    if (a.avg_reaction_time_ms < 260) {
        zoneEl.textContent = 'Pro Reflex (<260ms)';
        zoneEl.className = 'kpi-tag benchmark-tag';
    } else if (a.avg_reaction_time_ms < 350) {
        zoneEl.textContent = 'Competitive (<350ms)';
        zoneEl.className = 'kpi-tag';
    } else {
        zoneEl.textContent = 'Developing (>350ms)';
        zoneEl.className = 'kpi-tag';
    }

    document.getElementById('kpi-accuracy').textContent = `${a.avg_accuracy}%`;
    document.getElementById('kpi-combo').textContent = `${a.best_combo}x`;
    document.getElementById('kpi-grade-tag').textContent = `Grade: ${a.cognitive_grade}`;

    document.getElementById('kpi-skill-index').textContent = a.skill_index;
    document.getElementById('kpi-total-games').textContent = a.total_games;
    const tierBadge = document.getElementById('kpi-tier-badge');
    tierBadge.textContent = a.user.skill_tier || 'Bronze';
    tierBadge.className = `kpi-tier-badge tier-${(a.user.skill_tier || 'bronze').toLowerCase()}`;
}

// Chart 1: Scores Trend Line Chart
function renderScoreChart(a) {
    const ctx = document.getElementById('chart-scores').getContext('2d');
    if (state.charts.scores) {
        state.charts.scores.destroy();
    }

    const labels = a.dates_series.length ? a.dates_series : ['Run 1', 'Run 2', 'Run 3', 'Run 4', 'Run 5'];
    const scores = a.scores_series.length ? a.scores_series : [300, 450, 600, 800, 950];

    // Calculate moving average
    const movingAvg = scores.map((val, idx, arr) => {
        const slice = arr.slice(Math.max(0, idx - 2), idx + 1);
        return Math.round(slice.reduce((acc, c) => acc + c, 0) / slice.length);
    });

    state.charts.scores = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Session Score',
                    data: scores,
                    borderColor: '#00f0ff',
                    backgroundColor: 'rgba(0, 240, 255, 0.12)',
                    fill: true,
                    tension: 0.35,
                    borderWidth: 2.5,
                    pointBackgroundColor: '#00f0ff',
                    pointBorderColor: '#ffffff',
                    pointRadius: 5,
                    pointHoverRadius: 8
                },
                {
                    label: 'Trend Moving Avg',
                    data: movingAvg,
                    borderColor: '#f59e0b',
                    borderDash: [5, 5],
                    borderWidth: 2,
                    fill: false,
                    pointRadius: 0
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(15, 23, 42, 0.9)',
                    titleColor: '#00f0ff',
                    borderColor: 'rgba(0, 240, 255, 0.4)',
                    borderWidth: 1
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8', font: { family: 'Outfit' } }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8', font: { family: 'JetBrains Mono' } }
                }
            }
        }
    });
}

// Chart 2: Reaction Latency Chart
function renderReactionChart(a) {
    const ctx = document.getElementById('chart-reaction').getContext('2d');
    if (state.charts.reaction) {
        state.charts.reaction.destroy();
    }

    const rx = a.reaction_series.length ? a.reaction_series : [320, 290, 270, 250, 235];
    const labels = rx.map((_, i) => `Run #${i + 1}`);

    state.charts.reaction = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Latency (ms)',
                    data: rx,
                    backgroundColor: rx.map(v => v < 250 ? 'rgba(16, 185, 129, 0.7)' : (v < 320 ? 'rgba(0, 240, 255, 0.7)' : 'rgba(245, 158, 11, 0.7)')),
                    borderColor: rx.map(v => v < 250 ? '#10b981' : (v < 320 ? '#00f0ff' : '#f59e0b')),
                    borderWidth: 1.5,
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: (ctx) => `Reaction Time: ${ctx.raw} ms`
                    }
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8', font: { family: 'Outfit' } }
                },
                y: {
                    beginAtZero: false,
                    min: 150,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8', font: { family: 'JetBrains Mono' } }
                }
            }
        }
    });
}

// Chart 3: Gesture Distribution Doughnut Chart
function renderGestureChart(a) {
    const ctx = document.getElementById('chart-gestures').getContext('2d');
    if (state.charts.gestures) {
        state.charts.gestures.destroy();
    }

    // Heuristic estimation based on hazards and coins
    const totalHazards = a.recent_sessions.reduce((s, r) => s + (r.hazards_cleared || 5), 0);
    const jumpCount = Math.round(totalHazards * 0.45);
    const shootCount = Math.round(totalHazards * 0.30);
    const slideCount = Math.round(totalHazards * 0.25);
    const startCount = a.total_games * 2;

    state.charts.gestures = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Thumb Up (Jump)', 'Index Point (Shoot)', 'Two Down (Slide)', 'Open Palm (Start)', 'Fist (Pause)'],
            datasets: [{
                data: [jumpCount || 24, shootCount || 16, slideCount || 12, startCount || 8, Math.round(startCount * 0.5) || 4],
                backgroundColor: ['#00f0ff', '#8b5cf6', '#10b981', '#f59e0b', '#ef4444'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#94a3b8', boxWidth: 10, font: { family: 'Outfit', size: 11 } }
                }
            },
            cutout: '65%'
        }
    });
}

// Session Logs Table
function renderSessionsTable(sessions) {
    el.sessionsBody.innerHTML = '';
    if (!sessions || sessions.length === 0) {
        el.sessionsBody.innerHTML = `<tr><td colspan="10" style="text-align:center;color:#64748b;">No gameplay sessions recorded yet. Launch the game to log your first run!</td></tr>`;
        return;
    }

    sessions.forEach(s => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>#${s.id}</td>
            <td>${s.played_at || 'Just now'}</td>
            <td><strong class="neon-cyan">${s.score}</strong></td>
            <td>${s.duration_seconds}s</td>
            <td><span class="${s.reaction_time_ms < 250 ? 'neon-green' : 'neon-amber'}">${s.reaction_time_ms} ms</span></td>
            <td>${s.accuracy_pct}%</td>
            <td>${s.hazards_cleared || 0}</td>
            <td>${s.coins_collected || 0}</td>
            <td>${s.max_combo || 1}x</td>
            <td style="color:#f43f5e;">${s.death_reason || 'Spike Impact'}</td>
        `;
        el.sessionsBody.appendChild(tr);
    });
}

// ============================================================================
// Head-to-Head Comparison Studio
// ============================================================================
function populateCompareDropdowns() {
    el.compareU1.innerHTML = '';
    el.compareU2.innerHTML = '';

    state.users.forEach((u, i) => {
        const opt1 = new Option(`${u.display_name || u.username} (${u.skill_tier})`, u.id);
        const opt2 = new Option(`${u.display_name || u.username} (${u.skill_tier})`, u.id);
        el.compareU1.add(opt1);
        el.compareU2.add(opt2);
    });

    if (state.users.length >= 2) {
        el.compareU1.selectedIndex = 0;
        el.compareU2.selectedIndex = 1;
    }
}

function setupCompareControls() {
    el.btnRunCompare.addEventListener('click', runComparison);
    el.compareU1.addEventListener('change', runComparison);
    el.compareU2.addEventListener('change', runComparison);
}

async function runComparison() {
    const u1 = el.compareU1.value;
    const u2 = el.compareU2.value;
    if (!u1 || !u2) return;

    try {
        const res = await fetch(`/api/compare?user1=${u1}&user2=${u2}`);
        const data = await res.json();
        if (data.status === 'success') {
            state.comparison = data.comparison;
            renderComparisonCards(data.comparison);
            renderRadarChart(data.comparison);
            renderComparisonTable(data.comparison);
        }
    } catch (err) {
        console.error('Error running comparison:', err);
    }
}

function renderComparisonCards(comp) {
    const u1 = comp.user1;
    const u2 = comp.user2;
    const d = comp.comparison_deltas;

    // Player 1 Card
    document.getElementById('p1-avatar').textContent = u1.avatar || '⚡';
    document.getElementById('p1-name').textContent = u1.display_name || u1.username;
    document.getElementById('p1-tier').textContent = u1.skill_tier;
    document.getElementById('p1-score').textContent = u1.high_score;
    document.getElementById('p1-rx').textContent = `${u1.avg_reaction_time_ms} ms`;
    document.getElementById('p1-acc').textContent = `${u1.avg_accuracy}%`;
    document.getElementById('p1-index').textContent = u1.skill_index;

    // Player 2 Card
    document.getElementById('p2-avatar').textContent = u2.avatar || '🎯';
    document.getElementById('p2-name').textContent = u2.display_name || u2.username;
    document.getElementById('p2-tier').textContent = u2.skill_tier;
    document.getElementById('p2-score').textContent = u2.high_score;
    document.getElementById('p2-rx').textContent = `${u2.avg_reaction_time_ms} ms`;
    document.getElementById('p2-acc').textContent = `${u2.avg_accuracy}%`;
    document.getElementById('p2-index').textContent = u2.skill_index;

    // Deltas
    const deltaScoreEl = document.getElementById('delta-score');
    deltaScoreEl.textContent = `${d.high_score_diff >= 0 ? '+' : ''}${d.high_score_diff} pts`;
    deltaScoreEl.style.color = d.high_score_diff >= 0 ? '#00f0ff' : '#ec4899';

    const deltaRxEl = document.getElementById('delta-rx');
    deltaRxEl.textContent = `${d.reaction_speed_diff_ms >= 0 ? '+' : ''}${d.reaction_speed_diff_ms} ms faster`;
    deltaRxEl.style.color = d.reaction_speed_diff_ms >= 0 ? '#00f0ff' : '#ec4899';

    const deltaAccEl = document.getElementById('delta-acc');
    deltaAccEl.textContent = `${d.accuracy_diff_pct >= 0 ? '+' : ''}${d.accuracy_diff_pct}%`;
    deltaAccEl.style.color = d.accuracy_diff_pct >= 0 ? '#00f0ff' : '#ec4899';

    document.getElementById('delta-leader').textContent = comp.overall_leader;
}

function renderRadarChart(comp) {
    const ctx = document.getElementById('chart-radar').getContext('2d');
    if (state.charts.radar) {
        state.charts.radar.destroy();
    }

    state.charts.radar = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: comp.radar_labels,
            datasets: [
                {
                    label: comp.user1.display_name,
                    data: comp.user1.radar,
                    backgroundColor: 'rgba(0, 240, 255, 0.25)',
                    borderColor: '#00f0ff',
                    pointBackgroundColor: '#00f0ff',
                    borderWidth: 2
                },
                {
                    label: comp.user2.display_name,
                    data: comp.user2.radar,
                    backgroundColor: 'rgba(236, 72, 153, 0.25)',
                    borderColor: '#ec4899',
                    pointBackgroundColor: '#ec4899',
                    borderWidth: 2
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    angleLines: { color: 'rgba(255, 255, 255, 0.1)' },
                    grid: { color: 'rgba(255, 255, 255, 0.08)' },
                    pointLabels: { color: '#94a3b8', font: { family: 'Outfit', size: 12, weight: 'bold' } },
                    suggestedMin: 10,
                    suggestedMax: 100,
                    ticks: { display: false }
                }
            },
            plugins: {
                legend: {
                    labels: { color: '#f8fafc', font: { family: 'Outfit', weight: '600' } }
                }
            }
        }
    });
}

function renderComparisonTable(comp) {
    const u1 = comp.user1;
    const u2 = comp.user2;
    document.getElementById('th-p1').textContent = u1.display_name;
    document.getElementById('th-p2').textContent = u2.display_name;

    const metrics = [
        { label: 'High Score (Peak Peak)', m1: u1.high_score, m2: u2.high_score, delta: `${comp.comparison_deltas.high_score_diff} pts` },
        { label: 'Mean Score (μ)', m1: u1.avg_score, m2: u2.avg_score, delta: `${comp.comparison_deltas.avg_score_diff} pts` },
        { label: 'Score Standard Deviation (σ)', m1: `±${u1.std_score}`, m2: `±${u2.std_score}`, delta: 'Stability Indicator' },
        { label: 'Cognitive Reaction Latency', m1: `${u1.avg_reaction_time_ms} ms`, m2: `${u2.avg_reaction_time_ms} ms`, delta: `${comp.comparison_deltas.reaction_speed_diff_ms} ms` },
        { label: 'Gesture Accuracy Precision', m1: `${u1.avg_accuracy}%`, m2: `${u2.avg_accuracy}%`, delta: `${comp.comparison_deltas.accuracy_diff_pct}%` },
        { label: 'Cognitive Reflex Grade', m1: u1.cognitive_grade, m2: u2.cognitive_grade, delta: 'Reflex Tier' },
        { label: 'Composite Skill Index', m1: u1.skill_index, m2: u2.skill_index, delta: `${comp.comparison_deltas.skill_index_diff}` },
        { label: 'Total Recorded Sessions (N)', m1: u1.total_games, m2: u2.total_games, delta: `${u1.total_games - u2.total_games} sessions` }
    ];

    el.compareTableBody.innerHTML = '';
    metrics.forEach(m => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><strong>${m.label}</strong></td>
            <td style="color:#00f0ff;">${m.m1}</td>
            <td style="color:#ec4899;">${m.m2}</td>
            <td style="color:#f59e0b;">${m.delta}</td>
        `;
        el.compareTableBody.appendChild(tr);
    });
}

// ============================================================================
// Global Leaderboard
// ============================================================================
async function loadLeaderboard() {
    try {
        const res = await fetch('/api/leaderboard');
        const data = await res.json();
        if (data.status === 'success') {
            state.leaderboard = data.leaderboard;
            filterLeaderboard();
        }
    } catch (err) {
        console.error('Error fetching leaderboard:', err);
    }
}

function filterLeaderboard() {
    const searchInput = document.getElementById('leaderboard-search');
    const clearBtn = document.getElementById('btn-clear-search');
    const countBadge = document.getElementById('search-count-badge');
    const query = (searchInput ? searchInput.value : '').trim().toLowerCase();

    if (clearBtn) {
        clearBtn.classList.toggle('hidden', !query);
    }

    if (!state.leaderboard) return;

    if (!query) {
        renderLeaderboardTable(state.leaderboard);
        if (countBadge) countBadge.textContent = `Showing all ${state.leaderboard.length} pilots`;
        return;
    }

    const filtered = state.leaderboard.filter(row => {
        const u = (row.username || '').toLowerCase();
        const d = (row.display_name || '').toLowerCase();
        const t = (row.skill_tier || '').toLowerCase();
        return u.includes(query) || d.includes(query) || t.includes(query);
    });

    renderLeaderboardTable(filtered);
    if (countBadge) {
        countBadge.textContent = `Found ${filtered.length} of ${state.leaderboard.length} pilots`;
    }
}

function renderLeaderboardTable(board) {
    el.leaderboardBody.innerHTML = '';
    if (!board || board.length === 0) {
        el.leaderboardBody.innerHTML = `
            <tr>
                <td colspan="10" style="text-align:center;padding:32px;color:#94a3b8;font-size:14px;">
                    🔍 No pilots found matching your search query.
                </td>
            </tr>
        `;
        return;
    }
    board.forEach(row => {
        const tr = document.createElement('tr');
        const rankClass = row.rank === 1 ? 'rank-1' : (row.rank === 2 ? 'rank-2' : (row.rank === 3 ? 'rank-3' : ''));
        tr.innerHTML = `
            <td><span class="rank-badge ${rankClass}">#${row.rank}</span></td>
            <td>
                <div style="display:flex;align-items:center;gap:8px;">
                    <span style="font-size:18px;">${row.avatar || '⚡'}</span>
                    <div>
                        <strong>${row.display_name || row.username}</strong>
                        <div style="font-size:11px;color:#64748b;">@${row.username}</div>
                    </div>
                </div>
            </td>
            <td><span class="user-tier tier-${(row.skill_tier || 'bronze').toLowerCase()}">${row.skill_tier}</span></td>
            <td><strong class="neon-cyan" style="font-size:15px;">${row.high_score}</strong></td>
            <td>${row.avg_score}</td>
            <td><span class="${row.avg_reaction_time_ms < 260 ? 'neon-green' : 'neon-amber'}">${row.avg_reaction_time_ms} ms</span></td>
            <td>${row.avg_accuracy}%</td>
            <td><span class="kpi-tag">${row.cognitive_grade}</span></td>
            <td><strong class="neon-purple">${row.skill_index}</strong></td>
            <td>${row.total_games}</td>
        `;
        el.leaderboardBody.appendChild(tr);
    });
}

function setupLeaderboardSearch() {
    const searchInput = document.getElementById('leaderboard-search');
    const clearBtn = document.getElementById('btn-clear-search');
    if (searchInput) {
        searchInput.addEventListener('input', () => filterLeaderboard());
    }
    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            searchInput.value = '';
            filterLeaderboard();
            searchInput.focus();
        });
    }
}

// ============================================================================
// Game Launcher
// ============================================================================
function setupGameLauncher() {
    el.btnLaunch.addEventListener('click', async () => {
        const username = state.activeUser ? state.activeUser.username : 'alex_cyber';
        showToast(`🚀 Initializing Vision Engine for ${username}...`);
        
        try {
            const res = await fetch('/api/launch-game', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username: username })
            });
            const data = await res.json();
            if (data.status === 'success') {
                showToast(`🎮 Pygame Vision Game launched! Play using hand gestures.`);
            } else {
                showToast(`Failed: ${data.detail || 'Could not launch process'}`);
            }
        } catch (err) {
            showToast('Note: Starting game locally via python process.');
        }
    });
}

// ============================================================================
// Authentication & Profile Switcher Modal
// ============================================================================
function validateUsernameRules(username) {
    if (!username || username.trim().length === 0) {
        return { valid: false, message: 'Username cannot be empty.' };
    }
    const trimmed = username.trim();
    if (trimmed.length < 3) {
        return { valid: false, message: 'Username must be at least 3 characters long.' };
    }
    if (trimmed.length > 18) {
        return { valid: false, message: 'Username cannot exceed 18 characters.' };
    }
    if (!/[a-zA-Z0-9]/.test(trimmed)) {
        return { valid: false, message: 'Username must contain at least one letter or number.' };
    }
    if (!/^[a-zA-Z0-9_\-\.@]+$/.test(trimmed)) {
        return { valid: false, message: 'Only letters, numbers, and special characters [ _ - . @ ] are allowed.' };
    }
    return { valid: true, message: '' };
}

function setupAuthModal() {
    el.btnOpenAuth.addEventListener('click', () => {
        el.authModal.classList.remove('hidden');
    });

    el.btnCloseModal.addEventListener('click', () => {
        el.authModal.classList.add('hidden');
    });

    el.authModal.addEventListener('click', (e) => {
        if (e.target === el.authModal) {
            el.authModal.classList.add('hidden');
        }
    });

    el.modalTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            el.modalTabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            if (tab.dataset.authMode === 'login') {
                el.formLogin.classList.remove('hidden');
                el.formRegister.classList.add('hidden');
            } else {
                el.formLogin.classList.add('hidden');
                el.formRegister.classList.remove('hidden');
            }
        });
    });

    const regUserInput = document.getElementById('reg-username');
    const regUserErr = document.getElementById('reg-username-error');
    if (regUserInput && regUserErr) {
        regUserInput.addEventListener('input', () => {
            const val = regUserInput.value;
            if (!val) {
                regUserErr.classList.add('hidden');
                regUserErr.textContent = '';
                regUserInput.classList.remove('input-error');
                return;
            }
            const check = validateUsernameRules(val);
            if (!check.valid) {
                regUserErr.textContent = `⚠ ${check.message}`;
                regUserErr.classList.remove('hidden');
                regUserInput.classList.add('input-error');
            } else {
                regUserErr.classList.add('hidden');
                regUserErr.textContent = '';
                regUserInput.classList.remove('input-error');
            }
        });
    }

    const loginUserInput = document.getElementById('login-username');
    const loginUserErr = document.getElementById('login-username-error');
    if (loginUserInput && loginUserErr) {
        loginUserInput.addEventListener('input', () => {
            loginUserErr.classList.add('hidden');
            loginUserErr.textContent = '';
            loginUserInput.classList.remove('input-error');
        });
    }

    // Login Form Submit
    el.formLogin.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('login-username').value.trim();
        const password = document.getElementById('login-password').value;

        const check = validateUsernameRules(username);
        if (!check.valid) {
            if (loginUserErr) {
                loginUserErr.textContent = `⚠ ${check.message}`;
                loginUserErr.classList.remove('hidden');
            }
            loginUserInput?.classList.add('input-error');
            showToast(`Username Rule Violation: ${check.message}`);
            return;
        }

        try {
            const res = await fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });
            const data = await res.json();
            if (res.ok && data.status === 'success') {
                if (loginUserErr) loginUserErr.classList.add('hidden');
                loginUserInput?.classList.remove('input-error');
                selectActiveUser(data.user);
                el.authModal.classList.add('hidden');
                showToast(`Welcome back, Pilot ${data.user.display_name}!`);
            } else {
                const errMsg = data.detail || 'Invalid credentials';
                if (loginUserErr) {
                    loginUserErr.textContent = `⚠ ${errMsg}`;
                    loginUserErr.classList.remove('hidden');
                }
                loginUserInput?.classList.add('input-error');
                showToast(`Authentication Error: ${errMsg}`);
            }
        } catch (err) {
            showToast('Server communication error.');
        }
    });

    // Register Form Submit
    el.formRegister.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('reg-username').value.trim();
        const display_name = document.getElementById('reg-display-name').value;
        const password = document.getElementById('reg-password').value;
        const avatar = document.getElementById('reg-avatar').value || '⚡';

        const check = validateUsernameRules(username);
        if (!check.valid) {
            if (regUserErr) {
                regUserErr.textContent = `⚠ ${check.message}`;
                regUserErr.classList.remove('hidden');
            }
            regUserInput?.classList.add('input-error');
            showToast(`Username Error: ${check.message}`);
            return;
        }

        try {
            const res = await fetch('/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, display_name, password, avatar })
            });
            const data = await res.json();
            if (res.ok && data.status === 'success') {
                if (regUserErr) regUserErr.classList.add('hidden');
                regUserInput?.classList.remove('input-error');
                await loadUsers();
                selectActiveUser(data.user);
                el.authModal.classList.add('hidden');
                showToast(`Profile created successfully for ${data.user.display_name}!`);
            } else {
                const errMsg = data.detail || 'Failed to create user';
                if (regUserErr) {
                    regUserErr.textContent = `⚠ ${errMsg}`;
                    regUserErr.classList.remove('hidden');
                }
                regUserInput?.classList.add('input-error');
                showToast(`Registration Error: ${errMsg}`);
            }
        } catch (err) {
            showToast('Server communication error.');
        }
    });
}

// ============================================================================
// MongoDB Atlas Cloud Configuration & Live Sync
// ============================================================================
async function checkMongoStatus() {
    try {
        const res = await fetch('/api/config/mongodb');
        const data = await res.json();
        if (data.is_connected) {
            el.mongoDot.className = 'cloud-dot dot-green';
            el.mongoText.textContent = 'MongoDB Atlas (Connected)';
            el.mongoBadge.title = `Connected to ${data.database_name} cloud cluster`;
        } else {
            el.mongoDot.className = 'cloud-dot dot-yellow';
            el.mongoText.textContent = 'MongoDB Atlas (Connect URI)';
            el.mongoBadge.title = 'Click to connect your MongoDB Atlas cloud URI';
        }
    } catch (err) {
        console.warn('MongoDB status check offline:', err);
    }
}

function setupMongoModal() {
    if (!el.mongoBadge || !el.mongoModal) return;

    el.mongoBadge.addEventListener('click', () => {
        el.mongoModal.classList.remove('hidden');
    });

    el.btnCloseMongoModal.addEventListener('click', () => {
        el.mongoModal.classList.add('hidden');
    });

    el.mongoModal.addEventListener('click', (e) => {
        if (e.target === el.mongoModal) {
            el.mongoModal.classList.add('hidden');
        }
    });

    el.formMongoConfig.addEventListener('submit', async (e) => {
        e.preventDefault();
        const uri = el.mongoUriInput.value.trim();
        if (!uri) return;

        el.mongoResult.style.display = 'block';
        el.mongoResult.style.color = '#00f0ff';
        el.mongoResult.textContent = 'Connecting to MongoDB Atlas Cluster...';

        try {
            const res = await fetch('/api/config/mongodb', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ uri })
            });
            const data = await res.json();
            if (res.ok && data.status === 'success') {
                el.mongoResult.style.color = '#10b981';
                el.mongoResult.textContent = '✅ Connected successfully! Synced local data to MongoDB Atlas.';
                checkMongoStatus();
                await loadUsers();
                showToast('🍃 Connected to MongoDB Atlas Cloud Cluster!');
                setTimeout(() => el.mongoModal.classList.add('hidden'), 1500);
            } else {
                el.mongoResult.style.color = '#ef4444';
                el.mongoResult.textContent = `❌ ${data.detail || 'Connection failed'}`;
            }
        } catch (err) {
            el.mongoResult.style.color = '#ef4444';
            el.mongoResult.textContent = '❌ Server network error.';
        }
    });
}

