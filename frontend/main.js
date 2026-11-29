/**
 * Shared client-side state & FastAPI API helpers for Codazc Platform.
 * Stores user session, persistent chat session_id, enrollments, RSVPs, and offline fallbacks.
 */
window.CodazcState = (() => {
    const API_BASE = 'http://127.0.0.1:8000';
    const KEYS = {
        USER: 'codazc_user',
        SESSION_ID: 'codazc_session_id',
        ENROLLED: 'codazc_enrolled_courses',
        EVENTS: 'codazc_events_rsvp',
        FEDE_HISTORY: 'codazc_fede_history',
        ACTIVITIES: 'codazc_activities'
    };

    function safeParse(key, fallback) {
        try {
            const raw = localStorage.getItem(key);
            return raw ? JSON.parse(raw) : fallback;
        } catch {
            return fallback;
        }
    }

    function safeSave(key, value) {
        try {
            localStorage.setItem(key, JSON.stringify(value));
        } catch {
            // Ignore storage quota errors
        }
    }

    function getUser() {
        return safeParse(KEYS.USER, null);
    }

    function getUserEmail() {
        const user = getUser();
        return (user && user.email) ? user.email : 'learner@codazc.dev';
    }

    function setUser(userObj) {
        safeSave(KEYS.USER, {
            id: userObj.id || null,
            name: userObj.name || 'Codazc Learner',
            email: userObj.email || 'learner@codazc.dev',
            plan: userObj.plan || 'free',
            college: userObj.college || '',
            loggedInAt: new Date().toISOString()
        });
    }

    function clearUser() {
        try {
            localStorage.removeItem(KEYS.USER);
        } catch {
            // Ignore
        }
    }

    function getSessionId() {
        try {
            let sid = localStorage.getItem(KEYS.SESSION_ID);
            if (!sid) {
                sid = (typeof crypto !== 'undefined' && crypto.randomUUID)
                    ? `sess-${crypto.randomUUID()}`
                    : `sess-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
                localStorage.setItem(KEYS.SESSION_ID, sid);
            }
            return sid;
        } catch {
            return 'default';
        }
    }

    function getEnrolledCourses() {
        return safeParse(KEYS.ENROLLED, []);
    }

    function enrollCourse(course) {
        const list = getEnrolledCourses();
        const exists = list.some(c => c.title.toLowerCase() === course.title.toLowerCase());
        if (!exists) {
            list.unshift({
                title: course.title,
                tier: course.tier || 'Free',
                price: course.price || 'Free',
                progress: course.progress || 10,
                enrolledAt: new Date().toISOString()
            });
            safeSave(KEYS.ENROLLED, list);
        }
        addActivity({
            title: `Enrolled: ${course.title}`,
            category: course.tier === 'Premium' ? 'Premium Track' : 'Free Track',
            status: 'Active',
            detail: course.price || 'Free'
        });
        return list;
    }

    function getEventRsvps() {
        return safeParse(KEYS.EVENTS, []);
    }

    function setEventRsvps(eventIds) {
        safeSave(KEYS.EVENTS, Array.isArray(eventIds) ? eventIds : []);
    }

    function toggleEventRsvp(eventId, eventTitle) {
        const list = getEventRsvps();
        const idx = list.indexOf(eventId);
        let registered = false;
        if (idx === -1) {
            list.push(eventId);
            registered = true;
            if (eventTitle) {
                addActivity({
                    title: `RSVP: ${eventTitle}`,
                    category: 'Event',
                    status: 'Registered',
                    detail: 'Upcoming'
                });
            }
        } else {
            list.splice(idx, 1);
            registered = false;
        }
        safeSave(KEYS.EVENTS, list);
        return registered;
    }

    function getFedeHistory() {
        return safeParse(KEYS.FEDE_HISTORY, []);
    }

    function addFedeHistory(question, replyPreview) {
        const history = getFedeHistory();
        history.unshift({
            question: question.slice(0, 120),
            preview: (replyPreview || '').replace(/\*\*/g, '').slice(0, 140),
            timestamp: new Date().toISOString()
        });
        safeSave(KEYS.FEDE_HISTORY, history.slice(0, 15));
        addActivity({
            title: `Fede AI: ${question.slice(0, 38)}${question.length > 38 ? '...' : ''}`,
            category: 'AI Mentor',
            status: 'Completed',
            detail: '1 prompt'
        });
    }

    function getActivities() {
        return safeParse(KEYS.ACTIVITIES, [
            { id: 'act-1', title: 'Recursion & Call Stack', category: 'Logic Track', status: 'Completed', detail: '140 lines', done: true },
            { id: 'act-2', title: 'Async/Await Event Loop', category: 'JavaScript', status: 'Completed', detail: '210 lines', done: true },
            { id: 'act-3', title: 'REST API FastAPI Lab', category: 'Backend', status: 'In Progress', detail: '185 lines', done: false },
            { id: 'act-4', title: 'Responsive Grid System', category: 'UI / CSS', status: 'Completed', detail: '95 lines', done: true }
        ]);
    }

    function addActivity(item) {
        const list = getActivities();
        list.unshift({
            id: `act-${Date.now()}`,
            title: item.title,
            category: item.category || 'Workspace',
            status: item.status || 'Completed',
            detail: item.detail || 'Just now',
            done: item.done !== undefined ? item.done : true
        });
        safeSave(KEYS.ACTIVITIES, list.slice(0, 25));
    }

    function toggleActivityDone(id) {
        const list = getActivities();
        const item = list.find(a => a.id === id);
        if (item) {
            item.done = !item.done;
            item.status = item.done ? 'Completed' : 'In Progress';
            safeSave(KEYS.ACTIVITIES, list);
        }
        return list;
    }

    async function apiFetch(path, options = {}, timeoutMs = 15000) {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), timeoutMs);
        try {
            const res = await fetch(`${API_BASE}${path}`, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...(options.headers || {})
                },
                signal: controller.signal
            });
            let data = null;
            try {
                data = await res.json();
            } catch {
                data = null;
            }
            if (!res.ok) {
                const msg = (data && data.detail) ? data.detail : `Request failed (${res.status})`;
                const err = new Error(msg);
                err.status = res.status;
                err.isHttp = true;
                throw err;
            }
            return data;
        } finally {
            clearTimeout(timer);
        }
    }

    return {
        API_BASE,
        getUser,
        getUserEmail,
        setUser,
        clearUser,
        getSessionId,
        getEnrolledCourses,
        enrollCourse,
        getEventRsvps,
        setEventRsvps,
        toggleEventRsvp,
        getFedeHistory,
        addFedeHistory,
        getActivities,
        addActivity,
        toggleActivityDone,
        apiFetch
    };
})();
