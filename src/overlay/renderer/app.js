// Executive AI Assistant Overlay - Renderer Process

let apiUrl = 'http://localhost:5000';
let refreshInterval = null;

// ============================================================================
// Initialize
// ============================================================================

document.addEventListener('DOMContentLoaded', async () => {
    await loadSettings();
    setupEventListeners();
    startAutoRefresh();
    loadInitialData();
});

// ============================================================================
// Settings
// ============================================================================

async function loadSettings() {
    try {
        const settings = await window.electronAPI.getSettings();
        apiUrl = settings.apiUrl || 'http://localhost:5000';

        // Update UI
        if (document.getElementById('positionSelect')) {
            document.getElementById('positionSelect').value = settings.position || 'top-right';
        }
        if (document.getElementById('autoStartCheck')) {
            document.getElementById('autoStartCheck').checked = settings.autoStart || false;
        }
        if (document.getElementById('notificationsCheck')) {
            document.getElementById('notificationsCheck').checked = settings.showNotifications !== false;
        }
        if (document.getElementById('minimizeToTrayCheck')) {
            document.getElementById('minimizeToTrayCheck').checked = settings.minimizeToTray !== false;
        }
        if (document.getElementById('apiUrlInput')) {
            document.getElementById('apiUrlInput').value = apiUrl;
        }
    } catch (error) {
        console.error('Failed to load settings:', error);
    }
}

async function saveSettings() {
    try {
        const settings = {
            position: document.getElementById('positionSelect').value,
            autoStart: document.getElementById('autoStartCheck').checked,
            showNotifications: document.getElementById('notificationsCheck').checked,
            minimizeToTray: document.getElementById('minimizeToTrayCheck').checked,
            apiUrl: document.getElementById('apiUrlInput').value
        };

        await window.electronAPI.updateSettings(settings);
        apiUrl = settings.apiUrl;

        showNotification('Settings saved successfully');
        closeSettingsModal();
    } catch (error) {
        console.error('Failed to save settings:', error);
        showNotification('Failed to save settings');
    }
}

// ============================================================================
// Event Listeners
// ============================================================================

function setupEventListeners() {
    // Title bar controls
    document.getElementById('minimizeBtn').addEventListener('click', () => {
        window.electronAPI.minimizeWindow();
    });

    document.getElementById('closeBtn').addEventListener('click', () => {
        window.electronAPI.closeWindow();
    });

    document.getElementById('settingsBtn').addEventListener('click', openSettingsModal);
    document.getElementById('refreshBtn').addEventListener('click', refreshData);

    // Settings modal
    const closeModalBtn = document.querySelector('.close-modal');
    if (closeModalBtn) {
        closeModalBtn.addEventListener('click', closeSettingsModal);
    }

    const saveSettingsBtn = document.getElementById('saveSettingsBtn');
    if (saveSettingsBtn) {
        saveSettingsBtn.addEventListener('click', saveSettings);
    }

    // Open dashboard button
    document.getElementById('openDashboardBtn').addEventListener('click', () => {
        // Open default browser to dashboard
        const url = apiUrl;
        if (window.electronAPI.platform === 'darwin') {
            require('child_process').exec(`open ${url}`);
        } else if (window.electronAPI.platform === 'win32') {
            require('child_process').exec(`start ${url}`);
        } else {
            require('child_process').exec(`xdg-open ${url}`);
        }
    });

    // Close modal on outside click
    window.addEventListener('click', (e) => {
        const modal = document.getElementById('settingsModal');
        if (e.target === modal) {
            closeSettingsModal();
        }
    });
}

// ============================================================================
// Data Loading
// ============================================================================

async function loadInitialData() {
    await Promise.all([
        loadEmails(),
        loadCalendarEvents(),
        checkHealth()
    ]);
}

async function refreshData() {
    const btn = document.getElementById('refreshBtn');
    btn.disabled = true;
    await loadInitialData();
    setTimeout(() => {
        btn.disabled = false;
    }, 1000);
}

function startAutoRefresh() {
    // Refresh every 2 minutes
    refreshInterval = setInterval(loadInitialData, 120000);
}

async function checkHealth() {
    try {
        const response = await fetch(`${apiUrl}/api/health`);
        const data = await response.json();
        updateStatus(data.status === 'ok');
    } catch (error) {
        console.error('Health check failed:', error);
        updateStatus(false);
    }
}

async function loadEmails() {
    try {
        const response = await fetch(`${apiUrl}/api/emails`);
        const data = await response.json();

        if (data.error) {
            console.error('Email error:', data.error);
            return;
        }

        // Update counts
        updateEmailCounts(data.emails);

        // Display recent urgent/time-sensitive emails
        displayRecentEmails(data.emails);

    } catch (error) {
        console.error('Failed to load emails:', error);
        updateStatus(false);
    }
}

async function loadCalendarEvents() {
    try {
        const response = await fetch(`${apiUrl}/api/calendar/events?days=1`);
        const data = await response.json();

        if (data.error) {
            console.error('Calendar error:', data.error);
            return;
        }

        displayEvents(data.events);

    } catch (error) {
        console.error('Failed to load calendar:', error);
    }
}

// ============================================================================
// Display Functions
// ============================================================================

function updateStatus(connected) {
    const indicator = document.getElementById('statusIndicator');
    const dot = indicator.querySelector('.status-dot');
    const text = indicator.querySelector('.status-text');

    if (connected) {
        dot.classList.add('connected');
        text.textContent = 'Connected';
    } else {
        dot.classList.remove('connected');
        text.textContent = 'Disconnected';
    }
}

function updateEmailCounts(emails) {
    const counts = {
        urgent: 0,
        time_sensitive: 0,
        approval: 0
    };

    for (const category in emails) {
        if (counts.hasOwnProperty(category)) {
            counts[category] = emails[category].length;
        }
    }

    document.getElementById('urgentCount').textContent = counts.urgent;
    document.getElementById('timeSensitiveCount').textContent = counts.time_sensitive;
    document.getElementById('approvalCount').textContent = counts.approval;

    // Show notification for urgent emails
    if (counts.urgent > 0) {
        window.electronAPI.showNotification(
            'Urgent Emails',
            `You have ${counts.urgent} urgent email${counts.urgent > 1 ? 's' : ''}`
        );
    }
}

function displayRecentEmails(emails) {
    const container = document.getElementById('emailList');
    container.innerHTML = '';

    // Combine urgent and time-sensitive
    const importantEmails = [
        ...(emails.urgent || []),
        ...(emails.time_sensitive || [])
    ].slice(0, 5); // Show max 5

    if (importantEmails.length === 0) {
        container.innerHTML = '<div class="loading">No urgent emails</div>';
        return;
    }

    importantEmails.forEach(email => {
        const emailEl = document.createElement('div');
        emailEl.className = 'email-item';
        emailEl.innerHTML = `
            <div class="email-sender">${escapeHtml(email.from)}</div>
            <div class="email-subject">${escapeHtml(email.subject)}</div>
            <div class="email-snippet">${escapeHtml(email.snippet || '')}</div>
        `;
        emailEl.addEventListener('click', () => openEmailInDashboard(email.id));
        container.appendChild(emailEl);
    });
}

function displayEvents(events) {
    const container = document.getElementById('eventList');
    container.innerHTML = '';

    if (events.length === 0) {
        container.innerHTML = '<div class="loading">No upcoming events</div>';
        return;
    }

    // Show next 3 events
    events.slice(0, 3).forEach(event => {
        const eventEl = document.createElement('div');
        eventEl.className = 'event-item';

        const startDate = new Date(event.start);
        const timeStr = startDate.toLocaleTimeString('en-US', {
            hour: 'numeric',
            minute: '2-digit'
        });

        eventEl.innerHTML = `
            <div class="event-time">${timeStr}</div>
            <div class="event-title">${escapeHtml(event.title)}</div>
        `;
        container.appendChild(eventEl);
    });
}

// ============================================================================
// Modal Functions
// ============================================================================

function openSettingsModal() {
    document.getElementById('settingsModal').style.display = 'block';
}

function closeSettingsModal() {
    document.getElementById('settingsModal').style.display = 'none';
}

// ============================================================================
// Actions
// ============================================================================

function openEmailInDashboard(emailId) {
    // Open dashboard with specific email
    const url = `${apiUrl}#email-${emailId}`;
    require('child_process').exec(
        window.electronAPI.platform === 'darwin' ? `open "${url}"` :
        window.electronAPI.platform === 'win32' ? `start "${url}"` :
        `xdg-open "${url}"`
    );
}

// ============================================================================
// Utilities
// ============================================================================

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showNotification(message) {
    // Simple in-app notification
    const notification = document.createElement('div');
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        bottom: 20px;
        left: 50%;
        transform: translateX(-50%);
        padding: 8px 16px;
        background: var(--primary);
        color: white;
        border-radius: 4px;
        font-size: 11px;
        z-index: 10000;
        animation: slideUp 0.3s;
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'fadeOut 0.3s';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 2000);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideUp {
        from {
            transform: translateX(-50%) translateY(20px);
            opacity: 0;
        }
        to {
            transform: translateX(-50%) translateY(0);
            opacity: 1;
        }
    }
    @keyframes fadeOut {
        from { opacity: 1; }
        to { opacity: 0; }
    }
`;
document.head.appendChild(style);
