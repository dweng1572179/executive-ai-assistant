// Executive AI Assistant Dashboard - JavaScript

const API_BASE = window.location.origin;
let socket;
let currentEmail = null;
let currentDraft = null;

// Frontend cache for instant updates (zero API calls on interaction)
let emailsCache = {
    all: [],
    categorized: {},
    lastUpdate: 0
};

let calendarCache = {
    events: [],
    lastUpdate: 0
};

// ============================================================================
// Initialize
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    initializeWebSocket();
    setupEventListeners();
    loadInitialData();

    // Smart auto-refresh intervals
    // Emails: every 10s (they change frequently)
    setInterval(() => {
        loadEmails();
    }, 10000);

    // Calendar: every 60s (they don't change as often, reduces API load)
    setInterval(() => {
        loadCalendarEvents();
    }, 60000);
});

// ============================================================================
// WebSocket
// ============================================================================

function initializeWebSocket() {
    socket = io(API_BASE);

    socket.on('connect', () => {
        console.log('WebSocket connected');
        updateStatus(true);
    });

    socket.on('disconnect', () => {
        console.log('WebSocket disconnected');
        updateStatus(false);
    });

    socket.on('emails_refreshed', (data) => {
        console.log('Emails refreshed via WebSocket', data);
        displayEmails(data.categories, Object.keys(data.categories)[0]);
        updateCategoryCounts(data.categories);
    });

    socket.on('email_sent', (data) => {
        console.log('Email sent:', data);
        showNotification(`Email sent to ${data.to}`, 'success');
        closeDraftModal();
        refreshEmails();
    });

    socket.on('email_labeled', (data) => {
        console.log('Email labeled:', data);
        showNotification(`Email labeled: ${data.label}`, 'success');
        refreshEmails();  // Auto-reload to show updated state
    });

    socket.on('email_archived', (data) => {
        console.log('Email archived:', data);
        loadEmails();  // Immediate refresh
    });

    socket.on('email_deleted', (data) => {
        console.log('Email deleted:', data);
        loadEmails();  // Immediate refresh
    });

    socket.on('email_read', (data) => {
        console.log('Email marked as read:', data);
        loadEmails();  // Immediate refresh
    });
}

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

// ============================================================================
// Event Listeners
// ============================================================================

function setupEventListeners() {
    // Refresh button
    document.getElementById('refreshBtn').addEventListener('click', refreshEmails);

    // Category selection
    document.querySelectorAll('.category-item').forEach(item => {
        item.addEventListener('click', () => {
            const category = item.dataset.category;
            selectCategory(category);
        });
    });

    // Modal close buttons
    document.querySelectorAll('.close').forEach(btn => {
        btn.addEventListener('click', () => {
            closeEmailModal();
            closeDraftModal();
        });
    });

    // Email actions
    document.getElementById('draftReplyBtn').addEventListener('click', () => {
        if (currentEmail) {
            generateDraft(currentEmail);
        }
    });

    document.getElementById('archiveBtn').addEventListener('click', () => {
        if (currentEmail) {
            archiveEmail(currentEmail.id);
        }
    });

    document.getElementById('deleteBtn').addEventListener('click', () => {
        if (currentEmail && confirm('Delete this email permanently?')) {
            deleteEmail(currentEmail.id);
        }
    });

    document.getElementById('markReadBtn').addEventListener('click', () => {
        if (currentEmail) {
            markAsRead(currentEmail.id);
        }
    });

    // Draft actions
    document.getElementById('sendDraftBtn').addEventListener('click', sendDraft);
    document.getElementById('saveDraftBtn').addEventListener('click', saveDraft);
    document.getElementById('regenerateBtn').addEventListener('click', () => {
        if (currentEmail) {
            generateDraft(currentEmail);
        }
    });

    // Close modals on outside click
    window.addEventListener('click', (e) => {
        if (e.target.classList.contains('modal')) {
            closeEmailModal();
            closeDraftModal();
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

async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/api/health`);
        const data = await response.json();
        console.log('Health check:', data);
        updateStatus(data.status === 'ok');
    } catch (error) {
        console.error('Health check failed:', error);
        updateStatus(false);
    }
}

async function loadEmails() {
    try {
        // Fetch ALL unread emails at once (limit=100)
        const response = await fetch(`${API_BASE}/api/emails?limit=100`);
        const data = await response.json();

        if (data.error) {
            showNotification(data.error, 'error');
            return;
        }

        // Cache emails in frontend for INSTANT category switching (zero API calls)
        emailsCache.categorized = data.emails;
        emailsCache.lastUpdate = Date.now();

        // Update counts and total
        updateCategoryCounts(data.emails);
        document.getElementById('totalUnread').textContent = data.total;

        // Display current category instantly from cache
        const currentCategory = document.querySelector('.category-item.active')?.dataset.category || 'all';
        displayCategoryEmails(currentCategory);

    } catch (error) {
        console.error('Failed to load emails:', error);
        showNotification('Failed to load emails', 'error');
    }
}

async function loadCalendarEvents() {
    try {
        const response = await fetch(`${API_BASE}/api/calendar/events?days=7`);
        const data = await response.json();

        if (data.error) {
            console.error('Calendar error:', data.error);
            return;
        }

        // Cache calendar events
        calendarCache.events = data.events;
        calendarCache.lastUpdate = Date.now();

        displayCalendarEvents(data.events);

        // Count today's events
        const today = new Date().toDateString();
        const todayCount = data.events.filter(e => {
            const eventDate = new Date(e.start).toDateString();
            return eventDate === today;
        }).length;

        document.getElementById('todayEvents').textContent = todayCount;

    } catch (error) {
        console.error('Failed to load calendar:', error);
    }
}

async function refreshEmails() {
    document.getElementById('refreshBtn').disabled = true;
    await loadEmails();
    socket.emit('refresh_emails');
    setTimeout(() => {
        document.getElementById('refreshBtn').disabled = false;
    }, 1000);
}

// ============================================================================
// Display Functions
// ============================================================================

/**
 * Display emails for a category - INSTANT, reads from cache only (zero API calls)
 */
function displayCategoryEmails(category) {
    // Add smooth fade transition
    const container = document.getElementById('emailContainer');
    container.style.opacity = '0.5';

    // Read from frontend cache - NO API CALL (instant!)
    setTimeout(() => {
        displayEmails(emailsCache.categorized, category);
        container.style.opacity = '1';
    }, 50); // Tiny delay for smooth visual transition

    // Update active category UI
    document.querySelectorAll('.category-item').forEach(item => {
        item.classList.toggle('active', item.dataset.category === category);
    });
}

function displayEmails(emails, category) {
    const container = document.getElementById('emailContainer');
    container.innerHTML = '';

    let emailsToShow = [];

    if (category === 'all') {
        // Flatten all categories
        for (const cat in emails) {
            emailsToShow = emailsToShow.concat(emails[cat]);
        }
    } else {
        emailsToShow = emails[category] || [];
    }

    if (emailsToShow.length === 0) {
        container.innerHTML = '<div class="loading">No emails in this category</div>';
        document.getElementById('emailCount').textContent = '0';
        return;
    }

    document.getElementById('emailCount').textContent = emailsToShow.length;

    emailsToShow.forEach(email => {
        const emailEl = document.createElement('div');
        emailEl.className = 'email-item';
        emailEl.innerHTML = `
            <div class="email-sender">${escapeHtml(email.from)}</div>
            <div class="email-subject">${escapeHtml(email.subject)}</div>
            <div class="email-snippet">${escapeHtml(email.snippet || '')}</div>
        `;
        emailEl.addEventListener('click', () => showEmailDetail(email));
        container.appendChild(emailEl);
    });
}

function displayCalendarEvents(events) {
    const container = document.getElementById('calendarEvents');
    container.innerHTML = '';

    if (events.length === 0) {
        container.innerHTML = '<div class="loading-small">No upcoming events</div>';
        return;
    }

    // Show only next 5 events
    events.slice(0, 5).forEach(event => {
        const eventEl = document.createElement('div');
        eventEl.className = 'event-item';

        const startDate = new Date(event.start);
        const timeStr = startDate.toLocaleString('en-US', {
            weekday: 'short',
            month: 'short',
            day: 'numeric',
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

function updateCategoryCounts(emails) {
    const counts = {
        urgent: 0,
        time_sensitive: 0,
        approval: 0,
        fyi: 0,
        later: 0,
        spam: 0
    };

    if (Array.isArray(emails)) {
        // emails is array - shouldn't happen but handle it
        return;
    }

    // emails is object with categories
    for (const category in emails) {
        if (counts.hasOwnProperty(category)) {
            counts[category] = emails[category].length;
        }
    }

    for (const category in counts) {
        const countEl = document.getElementById(`count-${category}`);
        if (countEl) {
            countEl.textContent = counts[category];
        }
    }
}

// ============================================================================
// Email Actions
// ============================================================================

function selectCategory(category) {
    // Update UI
    document.querySelectorAll('.category-item').forEach(item => {
        item.classList.remove('active');
    });

    const selectedItem = document.querySelector(`[data-category="${category}"]`);
    if (selectedItem) {
        selectedItem.classList.add('active');
    }

    // Update header
    const categoryNames = {
        urgent: 'Urgent',
        time_sensitive: 'Time-Sensitive',
        approval: 'Approval Needed',
        fyi: 'FYI',
        later: 'Later',
        spam: 'Spam'
    };

    document.getElementById('currentCategory').textContent = categoryNames[category];

    // Display emails instantly from cache (NO API CALL!)
    displayCategoryEmails(category);
}

// OLD SLOW VERSION - kept for reference but not used
async function loadEmailsByCategory_DEPRECATED(category) {
    try {
        const response = await fetch(`${API_BASE}/api/emails?category=${category}`);
        const data = await response.json();

        if (data.error) {
            showNotification(data.error, 'error');
            return;
        }

        const emails = {};
        emails[category] = data.emails;
        displayEmails(emails, category);

    } catch (error) {
        console.error('Failed to load category emails:', error);
        showNotification('Failed to load emails', 'error');
    }
}

function showEmailDetail(email) {
    currentEmail = email;

    document.getElementById('modalSubject').textContent = email.subject;
    document.getElementById('modalFrom').textContent = `From: ${email.from}`;
    document.getElementById('modalDate').textContent = email.date || '';
    document.getElementById('modalBody').textContent = email.body || email.snippet || '';

    document.getElementById('emailModal').style.display = 'block';
}

function closeEmailModal() {
    document.getElementById('emailModal').style.display = 'none';
    currentEmail = null;
}

async function archiveEmail(emailId) {
    try {
        // Optimistic update: close modal immediately for snappy UX
        closeEmailModal();
        showNotification('Archiving and marking as read...', 'info');

        const response = await fetch(`${API_BASE}/api/email/${emailId}/archive`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mark_read: true })
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Email archived', 'success');
            // Immediate refresh to show updated counts and remove from view
            await loadEmails();
        } else {
            showNotification(data.error || 'Failed to archive', 'error');
            await loadEmails();
        }

    } catch (error) {
        console.error('Failed to archive email:', error);
        showNotification('Failed to archive email', 'error');
        await loadEmails();
    }
}

async function deleteEmail(emailId) {
    try {
        closeEmailModal();
        showNotification('Deleting...', 'info');

        const response = await fetch(`${API_BASE}/api/email/${emailId}/delete`, {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Email deleted', 'success');
            // Immediate refresh
            await loadEmails();
        } else {
            showNotification(data.error || 'Failed to delete', 'error');
            await loadEmails();
        }

    } catch (error) {
        console.error('Failed to delete email:', error);
        showNotification('Failed to delete email', 'error');
        await loadEmails();
    }
}

async function markAsRead(emailId) {
    try {
        showNotification('Marking as read...', 'info');

        const response = await fetch(`${API_BASE}/api/email/${emailId}/read`, {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Marked as read', 'success');
            closeEmailModal();
            // Immediate refresh to update counts
            await loadEmails();
        } else {
            showNotification(data.error || 'Failed to mark as read', 'error');
        }

    } catch (error) {
        console.error('Failed to mark as read:', error);
        showNotification('Failed to mark as read', 'error');
    }
}

// ============================================================================
// AI Draft Functions
// ============================================================================

async function generateDraft(email) {
    showNotification('Generating AI draft...', 'info');

    try {
        // Get knob values from UI (if they exist)
        const knobs = {};
        const formalityEl = document.getElementById('knobFormality');
        const directnessEl = document.getElementById('knobDirectness');
        const lengthEl = document.getElementById('knobLength');

        if (formalityEl) knobs.formality = formalityEl.value;
        if (directnessEl) knobs.directness = directnessEl.value;
        if (lengthEl) knobs.length = lengthEl.value;

        const response = await fetch(`${API_BASE}/api/draft`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                email: email,
                include_calendar: true,
                knobs: knobs
            })
        });

        const draft = await response.json();

        if (draft.error) {
            showNotification(draft.error, 'error');
            return;
        }

        currentDraft = draft;
        showDraftModal(draft);

    } catch (error) {
        console.error('Failed to generate draft:', error);
        showNotification('Failed to generate draft', 'error');
    }
}

function showDraftModal(draft) {
    document.getElementById('draftIntent').textContent = draft.intent || 'Unknown';
    document.getElementById('draftConfidence').textContent = `${Math.round((draft.confidence || 0) * 100)}% Confidence`;
    document.getElementById('draftSubject').value = draft.subject || '';
    document.getElementById('draftBody').value = draft.body || '';

    // Show/hide Gmail link button
    const gmailBtn = document.getElementById('viewInGmailBtn');
    if (draft.gmail_link) {
        gmailBtn.href = draft.gmail_link;
        gmailBtn.style.display = 'inline-block';
    } else {
        gmailBtn.style.display = 'none';
    }

    document.getElementById('draftModal').style.display = 'block';
}

function closeDraftModal() {
    document.getElementById('draftModal').style.display = 'none';
    currentDraft = null;
}

async function sendDraft() {
    if (!currentEmail || !currentDraft) {
        return;
    }

    const subject = document.getElementById('draftSubject').value;
    const body = document.getElementById('draftBody').value;

    if (!subject || !body) {
        showNotification('Subject and body are required', 'error');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/email/send`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                to: currentEmail.from,
                subject: subject,
                body: body,
                thread_id: currentEmail.thread_id
            })
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Email sent!', 'success');
            closeDraftModal();
            closeEmailModal();
            refreshEmails();
        } else {
            showNotification(data.error || 'Failed to send', 'error');
        }

    } catch (error) {
        console.error('Failed to send email:', error);
        showNotification('Failed to send email', 'error');
    }
}

async function saveDraft() {
    showNotification('Draft saved (mock)', 'success');
    // In production, would call Gmail save draft API
    closeDraftModal();
}

// ============================================================================
// Utilities
// ============================================================================

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showNotification(message, type = 'info') {
    // Simple notification - could be enhanced with a toast library
    console.log(`[${type.toUpperCase()}] ${message}`);

    // Create notification element
    const notification = document.createElement('div');
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 1rem 1.5rem;
        background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#2563eb'};
        color: white;
        border-radius: 0.375rem;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        z-index: 10000;
        animation: slideIn 0.3s;
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'fadeOut 0.3s';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 3000);
}
