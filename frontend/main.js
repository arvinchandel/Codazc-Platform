/**
 * Shared client-side state & navigation helpers for Codazc Platform.
 * Stores user session, course enrollments, event RSVPs, and Fede activity in localStorage.
 */
window.CodazcState = (() => {
    const KEYS = {
        USER: 'codazc_user',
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

    function setUser(userObj) {
        safeSave(KEYS.USER, {
            name: userObj.name || 'Codazc Learner',
            email: userObj.email || 'learner@codazc.dev',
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

    return {
        getUser,
        setUser,
        clearUser,
        getEnrolledCourses,
        enrollCourse,
        getEventRsvps,
        toggleEventRsvp,
        getFedeHistory,
        addFedeHistory,
        getActivities,
        addActivity,
        toggleActivityDone
    };
})();
