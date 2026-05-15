// Global API Configuration
// Use relative URL since frontend is served from Django
const API_BASE_URL = (location.port === '3000') ? 'http://127.0.0.1:8000/api' : '/api';

// Utility Functions
function getAuthToken() {
    return localStorage.getItem('authToken');
}

function escapeHtml(str) {
    const s = String(str ?? '');
    return s
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

async function loadRecruiterResults() {
    const container = document.getElementById('resultsList');
    if (!container) return;

    const jdSelect = document.getElementById('resultsJdFilter');
    const submittedSelect = document.getElementById('resultsSubmittedFilter');
    const flaggedSelect = document.getElementById('resultsFlaggedFilter');
    const minScoreEl = document.getElementById('resultsMinScore');
    const maxScoreEl = document.getElementById('resultsMaxScore');

    try {
        const params = new URLSearchParams();
        if (jdSelect && jdSelect.value) params.append('jd', jdSelect.value);
        if (submittedSelect && submittedSelect.value) params.append('submitted', submittedSelect.value);
        if (flaggedSelect && flaggedSelect.value) params.append('flagged', flaggedSelect.value);
        if (minScoreEl && minScoreEl.value !== '') params.append('min_score', minScoreEl.value);
        if (maxScoreEl && maxScoreEl.value !== '') params.append('max_score', maxScoreEl.value);

        const results = await apiRequest(`/recruiter/results?${params.toString()}`, { method: 'GET' }).catch(() => []);

        const exportBtn = document.getElementById('exportResultsBtn');
        if (exportBtn) {
            exportBtn.href = `${API_BASE_URL}/recruiter/results/export?${params.toString()}`;
        }

        if (!results || results.length === 0) {
            container.innerHTML = '<p>No results found for the selected filters.</p>';
            return;
        }

        container.innerHTML = results.map(r => {
            const p = r.proctoring_summary || {};
            const flags = [];
            if ((p.multi_face_count || 0) > 0) flags.push('Multi-face');
            if ((p.tab_switch_count || 0) > 0) flags.push('Tab switch');
            if ((p.no_face_total_seconds || 0) >= 15) flags.push('No-face');
            const flagText = flags.length ? flags.join(', ') : 'None';

            const scoreText = (typeof r.score_percent === 'number') ? `${r.score_percent}%` : 'N/A';
            const timeText = (typeof r.time_taken === 'number') ? `${formatSecondsToMMSS(r.time_taken)} (${r.time_taken}s)` : 'N/A';

            return `
                <div class="candidate-card" style="border: 2px solid ${r.flagged ? '#dc3545' : '#e3e8ff'};">
                    <h3>${r.candidate_name || 'Candidate'} <span style="font-size:12px; color:#6c757d; font-weight:500;">(${r.jd_title || 'JD'})</span></h3>
                    <p><strong>Email:</strong> ${r.candidate_email || '-'}</p>
                    <p><strong>Submitted:</strong> ${r.submitted ? 'Yes' : 'No'}</p>
                    <p><strong>Score:</strong> ${scoreText} (${r.mcq_correct ?? 0}/${r.mcq_graded ?? 0})</p>
                    <p><strong>Time:</strong> ${timeText}</p>
                    <p><strong>Flagged:</strong> ${r.flagged ? '<span style="color:#dc3545; font-weight:700;">Yes</span>' : '<span style="color:#28a745; font-weight:700;">No</span>'} — ${flagText}</p>
                    <a class="btn-secondary" style="display:inline-block; margin-top:10px;" href="/candidate-report.html?id=${encodeURIComponent(r.assessment_id)}" target="_blank"><i class="fas fa-file-alt"></i> View Report</a>
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Failed to load recruiter results:', error);
        container.innerHTML = '<p>Failed to load results.</p>';
    }
}

async function initResultsTab() {
    const resultsList = document.getElementById('resultsList');
    if (!resultsList) return;

    // Populate JD filter
    const jds = await apiRequest('/recruiter/jds', { method: 'GET' }).catch(() => []);
    const jdSelect = document.getElementById('resultsJdFilter');
    if (jdSelect) {
        jdSelect.innerHTML = '<option value="">All JDs</option>' + (jds || []).map(jd => `<option value="${jd._id}">${jd.title}</option>`).join('');
    }

    const refreshBtn = document.getElementById('refreshResultsBtn');
    if (refreshBtn) refreshBtn.addEventListener('click', loadRecruiterResults);

    const exportBtn = document.getElementById('exportResultsBtn');
    if (exportBtn) {
        exportBtn.addEventListener('click', async (e) => {
            e.preventDefault();

            const jdSelect = document.getElementById('resultsJdFilter');
            const submittedSelect = document.getElementById('resultsSubmittedFilter');
            const flaggedSelect = document.getElementById('resultsFlaggedFilter');
            const minScoreEl = document.getElementById('resultsMinScore');
            const maxScoreEl = document.getElementById('resultsMaxScore');
            const params = new URLSearchParams();
            if (jdSelect && jdSelect.value) params.append('jd', jdSelect.value);
            if (submittedSelect && submittedSelect.value) params.append('submitted', submittedSelect.value);
            if (flaggedSelect && flaggedSelect.value) params.append('flagged', flaggedSelect.value);
            if (minScoreEl && minScoreEl.value !== '') params.append('min_score', minScoreEl.value);
            if (maxScoreEl && maxScoreEl.value !== '') params.append('max_score', maxScoreEl.value);

            const url = `${API_BASE_URL}/recruiter/results/export?${params.toString()}`;

            exportBtn.setAttribute('aria-busy', 'true');
            const oldText = exportBtn.innerHTML;
            exportBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Exporting...';

            try {
                const token = getAuthToken();
                const resp = await fetch(url, {
                    method: 'GET',
                    headers: token ? { Authorization: `Bearer ${token}` } : {},
                });

                if (!resp.ok) {
                    let msg = `Export failed (HTTP ${resp.status})`;
                    try {
                        const err = await resp.json();
                        msg = err.message || err.detail || msg;
                    } catch (_) {}
                    throw new Error(msg);
                }

                const blob = await resp.blob();
                const objectUrl = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = objectUrl;
                a.download = 'results.csv';
                document.body.appendChild(a);
                a.click();
                a.remove();
                URL.revokeObjectURL(objectUrl);
            } catch (err) {
                alert(err.message || 'Export failed');
            } finally {
                exportBtn.setAttribute('aria-busy', 'false');
                exportBtn.innerHTML = oldText;
            }
        });
    }

    const runBtn = document.getElementById('runAutomationBtn');
    if (runBtn) {
        runBtn.addEventListener('click', async () => {
            runBtn.disabled = true;
            const old = runBtn.innerHTML;
            runBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Running...';
            try {
                const resp = await apiRequest('/recruiter/automation/run', { method: 'POST', body: JSON.stringify({}) });
                alert(`Automation done. Reminders: ${resp.reminders_sent || 0}, Pipeline updates: ${resp.pipeline_updates || 0}`);
                await loadRecruiterResults();
                loadCandidates();
                loadClearedCandidates();
            } catch (e) {
                alert('Automation failed: ' + e.message);
            } finally {
                runBtn.disabled = false;
                runBtn.innerHTML = old;
            }
        });
    }

    await loadRecruiterResults();
}

function formatSecondsToMMSS(totalSeconds) {
    const s = Number(totalSeconds || 0) || 0;
    const mm = Math.floor(s / 60);
    const ss = s % 60;
    return `${String(mm).padStart(2, '0')}:${String(ss).padStart(2, '0')}`;
}

function buildLearningPlan(skillGaps) {
    const gaps = Array.isArray(skillGaps) ? skillGaps : [];
    if (gaps.length === 0) {
        return {
            summary: 'You match all listed required skills. Improve by building projects and practicing interview questions.',
            steps: [
                'Build one portfolio project related to the role.',
                'Do 10 mock interview questions (role-specific).',
                'Improve resume with measurable outcomes.'
            ]
        };
    }

    const steps = gaps.slice(0, 10).map(s => `Learn ${s}: start with basics, then build a mini project using ${s}.`);
    steps.push('Create a 1-week plan: 60–90 minutes/day study + 30 minutes hands-on practice.');
    return {
        summary: `Focus on these missing skills: ${gaps.slice(0, 5).join(', ')}${gaps.length > 5 ? '…' : ''}.`,
        steps,
    };
}

async function loadCandidateReportPage() {
    const reportRoot = document.getElementById('reportContent');
    if (!reportRoot) return;

    const statusEl = document.getElementById('reportStatus');
    const subtitleEl = document.getElementById('reportSubtitle');

    try {
        const params = new URLSearchParams(window.location.search);
        const assessmentId = params.get('id');
        const code = params.get('code');
        if (!assessmentId) throw new Error('Missing assessment id');

        const user = getCurrentUser();
        const isRecruiter = user && user.role === 'recruiter';
        const assessmentEndpoint = isRecruiter
            ? `/recruiter/assessments/${assessmentId}`
            : `/assessments/${assessmentId}${code ? `?code=${encodeURIComponent(code)}` : ''}`;

        const assessment = await apiRequest(assessmentEndpoint, { method: 'GET' });
        const jdId = assessment.jd_id;

        let jd = null;
        try {
            const jds = await apiRequest('/candidates/jds', { method: 'GET' }).catch(() => []);
            jd = (jds || []).find(j => j._id === jdId) || null;
        } catch (e) {
            // ignore
        }

        const grading = assessment.grading_summary || {};
        const score = (typeof grading.score_percent === 'number') ? `${grading.score_percent}%` : 'N/A';
        const mcqCorrect = (grading.mcq_correct ?? 0);
        const mcqGraded = (grading.mcq_graded ?? 0);

        const timeTaken = assessment.time_taken;
        const timeLabel = typeof timeTaken === 'number' ? `${formatSecondsToMMSS(timeTaken)} (${timeTaken}s)` : 'N/A';

        const proctor = assessment.proctoring_summary || {};
        const flags = [];
        if ((proctor.multi_face_count || 0) > 0) flags.push('Multi-face');
        if ((proctor.tab_switch_count || 0) > 0) flags.push('Tab switch');
        if ((proctor.no_face_total_seconds || 0) >= 15) flags.push('No-face');
        const flagsLabel = flags.length ? flags.join(', ') : 'None';

        const emo = assessment.emotion_summaries || {};
        const overall = emo.overall || null;
        const emoBox = overall
            ? `Confidence: ${overall.confidence ?? 'N/A'}, Engagement: ${overall.engagement ?? 'N/A'}, Positivity: ${overall.positivity ?? 'N/A'}`
            : (Object.keys(emo).length ? JSON.stringify(emo) : 'N/A');

        const gaps = Array.isArray(jd?.skill_gaps) ? jd.skill_gaps : [];
        const gapsBox = gaps.length ? gaps.join(', ') : 'None';
        const plan = buildLearningPlan(gaps);

        document.getElementById('scoreBox').textContent = `${mcqCorrect}/${mcqGraded} (${score})`;
        document.getElementById('timeBox').textContent = timeLabel;
        document.getElementById('flagsBox').textContent = flagsLabel;
        document.getElementById('emotionBox').textContent = emoBox;
        document.getElementById('skillGapsBox').textContent = gapsBox;
        document.getElementById('learningPlanBox').innerHTML = `
            <p style="margin:0 0 10px;">${plan.summary}</p>
            <ol style="margin:0; padding-left: 18px;">${plan.steps.map(s => `<li style="margin:6px 0;">${s}</li>`).join('')}</ol>
        `;

        const events = Array.isArray(assessment.proctoring_events) ? assessment.proctoring_events : [];
        document.getElementById('proctoringBox').innerHTML = events.length
            ? `<ul style="margin:0; padding-left:18px;">${events.slice(0, 50).map(e => `<li style="margin:6px 0;"><strong>${e.type}</strong> @ ${e.elapsed_s ?? '-'}s</li>`).join('')}</ul>`
            : 'No proctoring events recorded.';

        if (subtitleEl) subtitleEl.textContent = `${jd?.title ? jd.title + ' • ' : ''}Assessment ID: ${assessmentId}`;
        if (statusEl) statusEl.textContent = 'Report loaded.';
        reportRoot.classList.remove('hidden');
    } catch (error) {
        if (statusEl) statusEl.textContent = 'Failed to load report: ' + error.message;
        if (subtitleEl) subtitleEl.textContent = '';
        console.error(error);
    }
}

function setAuthToken(token) {
    localStorage.setItem('authToken', token);
}

function removeAuthToken() {
    localStorage.removeItem('authToken');
}

function getCurrentUser() {
    const userStr = localStorage.getItem('currentUser');
    return userStr ? JSON.parse(userStr) : null;
}

function setCurrentUser(user) {
    localStorage.setItem('currentUser', JSON.stringify(user));
}

async function apiRequest(endpoint, options = {}) {
    const token = getAuthToken();
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers,
    };
    
    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...options,
            headers,
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({ message: 'Request failed' }));
            throw new Error(error.message || `HTTP ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error('API Request failed:', error);
        throw error;
    }
}

// Parallax Effect
function initParallax() {
    const parallaxElements = document.querySelectorAll('[data-parallax]');
    
    window.addEventListener('scroll', () => {
        const scrolled = window.pageYOffset;
        
        parallaxElements.forEach(element => {
            const speed = parseFloat(element.dataset.parallax) || 0.5;
            const yPos = -(scrolled * speed);
            element.style.transform = `translateY(${yPos}px)`;
        });
    });
}

// Reset password page: switch UI if opened from email link
if (location.pathname.endsWith('/reset-password.html') || location.pathname.endsWith('reset-password.html')) {
    const params = new URLSearchParams(window.location.search);
    const token = params.get('token');
    const email = params.get('email');
    const requestSection = document.getElementById('resetRequestSection');
    const confirmSection = document.getElementById('resetConfirmSection');
    const statusEl = document.getElementById('resetStatus');

    if (token && email && requestSection && confirmSection) {
        requestSection.classList.add('hidden');
        confirmSection.classList.remove('hidden');

        const emailInput = document.getElementById('confirmEmail');
        const tokenInput = document.getElementById('confirmToken');
        if (emailInput) emailInput.value = email;
        if (tokenInput) tokenInput.value = token;

        if (statusEl) {
            statusEl.textContent = 'Please set a new password.';
            statusEl.className = 'resume-status';
        }
    } else if (requestSection && confirmSection) {
        requestSection.classList.remove('hidden');
        confirmSection.classList.add('hidden');
    }
}

// Password Reset Request (Forgot Password)
if (document.getElementById('passwordResetRequestForm')) {
    document.getElementById('passwordResetRequestForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('resetEmail')?.value;
        const statusEl = document.getElementById('resetStatus');

        try {
            await apiRequest('/auth/password-reset-request', {
                method: 'POST',
                body: JSON.stringify({ email }),
            });
            if (statusEl) {
                statusEl.textContent = 'If the email exists, a reset link has been sent.';
                statusEl.className = 'resume-status success';
            }
        } catch (err) {
            if (statusEl) {
                statusEl.textContent = 'Request failed: ' + (err.message || 'Unknown error');
                statusEl.className = 'resume-status error';
            }
        }
    });
}

// Password Reset Confirm (Set New Password)
if (document.getElementById('passwordResetConfirmForm')) {
    document.getElementById('passwordResetConfirmForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('confirmEmail')?.value;
        const token = document.getElementById('confirmToken')?.value;
        const newPassword = document.getElementById('newPassword')?.value;
        const confirmPassword = document.getElementById('confirmNewPassword')?.value;
        const statusEl = document.getElementById('resetStatus');

        if (newPassword !== confirmPassword) {
            if (statusEl) {
                statusEl.textContent = 'Passwords do not match.';
                statusEl.className = 'resume-status error';
            }
            return;
        }

        try {
            await apiRequest('/auth/password-reset-confirm', {
                method: 'POST',
                body: JSON.stringify({ email, token, new_password: newPassword }),
            });
            if (statusEl) {
                statusEl.textContent = 'Password reset successful. You can login now.';
                statusEl.className = 'resume-status success';
            }
            setTimeout(() => {
                window.location.href = '/login.html';
            }, 1200);
        } catch (err) {
            if (statusEl) {
                statusEl.textContent = 'Reset failed: ' + (err.message || 'Unknown error');
                statusEl.className = 'resume-status error';
            }
        }
    });
}

// Signup & OTP Verification
if (document.getElementById('signupForm')) {
    const roleSelect = document.getElementById('role');
    const companyGroup = document.getElementById('companyGroup');
    const companyInput = document.getElementById('company');

    // Show/hide company field based on role selection
    if (roleSelect && companyGroup && companyInput) {
        roleSelect.addEventListener('change', () => {
            const isRecruiter = roleSelect.value === 'recruiter';
            companyGroup.classList.toggle('hidden', !isRecruiter);
            companyInput.required = isRecruiter;
        });
    }

    document.getElementById('signupForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData);
        const isRecruiter = data.role === 'recruiter';

        if (isRecruiter && !data.company) {
            alert('Please provide your company name to sign up as a recruiter.');
            return;
        }

        if (!isRecruiter) {
            delete data.company;
        }

        try {
            const response = await apiRequest('/auth/signup', {
                method: 'POST',
                body: JSON.stringify(data),
            });

            if (response.message) {
                let msg = 'OTP sent to your email!';
                if (response.debug_otp) {
                    msg += ` (dev otp: ${response.debug_otp})`;
                }
                alert(msg);
                document.getElementById('otpSection').classList.remove('hidden');
                localStorage.setItem('pendingEmail', data.email);
            }
        } catch (error) {
            alert('Signup failed: ' + error.message);
        }
    });
}

if (document.getElementById('otpForm')) {
    document.getElementById('otpForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const otp = document.getElementById('otp').value;
        const email = localStorage.getItem('pendingEmail');

        try {
            const response = await apiRequest('/auth/verify-otp', {
                method: 'POST',
                body: JSON.stringify({ email, otp }),
            });

            if (response.token) {
                setAuthToken(response.token);
                setCurrentUser(response.user);
                const role = response.user.role;
                
                // Set flag for login notification
                sessionStorage.setItem('justLoggedIn', 'true');
                
                if (role === 'candidate') {
                    window.location.href = '/candidate-dashboard.html';
                } else if (role === 'recruiter') {
                    window.location.href = '/recruiter-dashboard.html';
                }
            }
        } catch (error) {
            alert('OTP verification failed: ' + error.message);
        }
    });
}

// Login
if (document.getElementById('loginForm')) {
    document.getElementById('loginForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData);

        try {
            const response = await apiRequest('/auth/login', {
                method: 'POST',
                body: JSON.stringify(data),
            });

            if (response.token) {
                setAuthToken(response.token);
                setCurrentUser(response.user);
                const role = response.user.role;
                
                // Set flag for login notification
                sessionStorage.setItem('justLoggedIn', 'true');
                
                if (role === 'candidate') {
                    window.location.href = '/candidate-dashboard.html';
                } else if (role === 'recruiter') {
                    window.location.href = '/recruiter-dashboard.html';
                }
            }
        } catch (error) {
            alert('Login failed: ' + error.message);
        }
    });
}

// Candidate Dashboard
if (document.getElementById('resumeFile')) {
    document.getElementById('resumeFile').addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append('resume', file);

        const statusDiv = document.getElementById('resumeStatus');
        statusDiv.textContent = 'Uploading...';
        statusDiv.className = 'resume-status';

        try {
            const token = getAuthToken();
            const response = await fetch(`${API_BASE_URL}/resumes/upload`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                },
                body: formData,
            });

            if (!response.ok) {
                let details = '';
                try {
                    const errJson = await response.json();
                    details = errJson.message || JSON.stringify(errJson);
                } catch {
                    details = await response.text();
                }
                throw new Error(details || `Upload failed (HTTP ${response.status})`);
            }

            const result = await response.json().catch(() => ({}));
            statusDiv.textContent = 'Resume parsed successfully!';
            statusDiv.className = 'resume-status success';

            renderResumeUI(result);
        } catch (error) {
            statusDiv.textContent = 'Upload failed: ' + (error.message || 'Unknown error');
            statusDiv.className = 'resume-status error';
        }
    });
}

async function loadMyResume() {
    const parsedDiv = document.getElementById('parsedResume');
    const statusDiv = document.getElementById('resumeStatus');
    if (!parsedDiv || !statusDiv) return;

    try {
        const data = await apiRequest('/resumes/me', { method: 'GET' });
        renderResumeUI(data);
        return data;
    } catch (e) {
        const actionsDiv = document.getElementById('resumeActions');
        if (actionsDiv) actionsDiv.classList.add('hidden');
        parsedDiv.classList.add('hidden');
        statusDiv.textContent = 'No resume uploaded yet.';
        statusDiv.className = 'resume-status';
        return null;
    }
}

function renderResumeUI(data) {
    const parsedDiv = document.getElementById('parsedResume');
    const actionsDiv = document.getElementById('resumeActions');
    const linkEl = document.getElementById('resumeLink');
    if (!parsedDiv) return;

    parsedDiv.classList.remove('hidden');
    parsedDiv.innerHTML = `
        <h3>Parsed Resume Data</h3>
        <p><strong>Skills:</strong> ${data.skills?.join(', ') || 'N/A'}</p>
        <p><strong>Experience:</strong> ${data.experience?.length || 0} entries</p>
        <p><strong>Education:</strong> ${data.education?.length || 0} entries</p>
    `;

    if (actionsDiv) {
        if (data.resume_url) {
            actionsDiv.classList.remove('hidden');
            if (linkEl) linkEl.href = data.resume_url;
        } else {
            actionsDiv.classList.add('hidden');
        }
    }
}

if (document.getElementById('deleteResumeBtn')) {
    document.getElementById('deleteResumeBtn').addEventListener('click', async () => {
        const statusDiv = document.getElementById('resumeStatus');
        try {
            await apiRequest('/resumes/delete', { method: 'DELETE' });
            if (statusDiv) {
                statusDiv.textContent = 'Resume deleted.';
                statusDiv.className = 'resume-status success';
            }
            const input = document.getElementById('resumeFile');
            if (input) input.value = '';
            await loadMyResume();
        } catch (e) {
            if (statusDiv) {
                statusDiv.textContent = 'Delete failed: ' + (e.message || 'Unknown error');
                statusDiv.className = 'resume-status error';
            }
        }
    });
}

// Load candidate applications
async function loadCandidateApplications() {
    try {
        const applications = await apiRequest('/candidates/applications');
        const container = document.getElementById('applicationsList');

        // Update overview stats if present
        const totalEl = document.getElementById('totalApplications');
        const activeEl = document.getElementById('activeAssessments');
        const matchEl = document.getElementById('matchScore');
        if (totalEl) {
            totalEl.textContent = Array.isArray(applications) ? applications.length : 0;
        }

        if (activeEl) {
            const doneStatuses = new Set(['assessment_completed', 'assessment_passed', 'rejected', 'hired']);
            const activeCount = (Array.isArray(applications) ? applications : []).filter(a => !doneStatuses.has(a.status)).length;
            activeEl.textContent = activeCount;
        }

        if (matchEl) {
            const scores = (Array.isArray(applications) ? applications : [])
                .map(a => Number(a.match_score))
                .filter(n => Number.isFinite(n));
            if (scores.length) {
                const avg = scores.reduce((s, n) => s + n, 0) / scores.length;
                matchEl.textContent = `${avg.toFixed(1)}%`;
            } else {
                matchEl.textContent = '--';
            }
        }
        
        if (applications.length === 0) {
            container.innerHTML = '<p>No applications yet.</p>';
            return;
        }

        container.innerHTML = applications.map(app => {
            const aid = app.assessment_id;
            const acode = app.assessment_access_code;
            const submitted = !!app.assessment_submitted;
            const resultStatus = app.assessment_result_status || app.status;
            const reason = app.assessment_result_reason;

            let actionHtml = '';
            if (aid && !submitted) {
                const qs = acode ? `&code=${encodeURIComponent(acode)}` : '';
                actionHtml = `<a class="btn-primary" href="/assessment.html?id=${encodeURIComponent(aid)}${qs}" style="display:inline-block; margin-top:10px;"><i class="fas fa-play"></i> Start / Resume Assessment</a>`;
            } else if (aid && submitted) {
                const qs = acode ? `&code=${encodeURIComponent(acode)}` : '';
                actionHtml = `<a class="btn-secondary" href="/candidate-report.html?id=${encodeURIComponent(aid)}${qs}" style="display:inline-block; margin-top:10px;"><i class="fas fa-file-alt"></i> View Report</a>`;
            }

            const slot1 = 'Applied';
            const slot2 = submitted ? 'Assessment Completed' : (aid ? 'Assessment Pending' : 'Assessment Not Created');
            let slot3 = 'Result Pending';
            if (resultStatus === 'assessment_passed') slot3 = 'Passed';
            if (resultStatus === 'assessment_failed') slot3 = 'Failed';
            if (resultStatus === 'assessment_completed') slot3 = 'Completed';

            const reasonHtml = (resultStatus === 'assessment_failed' && reason)
                ? `<p style="color:#dc3545;"><strong>Fail reason:</strong> ${escapeHtml(String(reason))}</p>`
                : '';

            return `
                <div class="application-card">
                    <h3>${app.jd_title}</h3>
                    <p>Match Score: ${app.match_score || 'N/A'}%</p>
                    <p><strong>Phase:</strong> ${slot1} → ${slot2} → ${slot3}</p>
                    <p>Status: ${resultStatus}</p>
                    ${reasonHtml}
                    <p>Applied: ${new Date(app.applied_at).toLocaleDateString()}</p>
                    ${actionHtml}
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Failed to load applications:', error);
    }
}

async function loadCandidateAssessments() {
    const container = document.getElementById('assessmentsList');
    if (!container) return;

    try {
        const applications = await apiRequest('/candidates/applications');
        const apps = Array.isArray(applications) ? applications : [];
        const withAssessment = apps.filter(a => a.assessment_id);

        if (withAssessment.length === 0) {
            container.innerHTML = '<p>No assessments yet.</p>';
            return;
        }

        // Pending first, then newest
        withAssessment.sort((a, b) => {
            const ap = a.assessment_submitted ? 1 : 0;
            const bp = b.assessment_submitted ? 1 : 0;
            if (ap !== bp) return ap - bp;
            return new Date(b.applied_at || 0) - new Date(a.applied_at || 0);
        });

        container.innerHTML = withAssessment.map(app => {
            const aid = app.assessment_id;
            const acode = app.assessment_access_code;
            const submitted = !!app.assessment_submitted;
            const resultStatus = app.assessment_result_status || app.status;
            const reason = app.assessment_result_reason;

            let badgeColor = '#6c757d';
            let badgeText = resultStatus || 'assessment_pending';
            if (!submitted) {
                badgeColor = '#ffc107';
                badgeText = 'assessment_pending';
            } else if (resultStatus === 'assessment_passed') {
                badgeColor = '#28a745';
                badgeText = 'passed';
            } else if (resultStatus === 'assessment_failed') {
                badgeColor = '#dc3545';
                badgeText = 'failed';
            } else {
                badgeColor = '#0b5ed7';
                badgeText = 'completed';
            }

            const reasonHtml = (resultStatus === 'assessment_failed' && reason)
                ? `<div style="margin-top:10px; padding:10px; background:#fff5f5; border-left:4px solid #dc3545; border-radius:8px;">
                        <strong style="color:#dc3545;">Fail reason:</strong> ${escapeHtml(String(reason))}
                   </div>`
                : '';

            const actions = (!submitted)
                ? (() => { const qs = acode ? `&code=${encodeURIComponent(acode)}` : ''; return `<a class="btn-primary" href="/assessment.html?id=${encodeURIComponent(aid)}${qs}" style="display:inline-block; margin-top:12px;"><i class="fas fa-play"></i> Start / Resume</a>`; })()
                : (() => { const qs = acode ? `&code=${encodeURIComponent(acode)}` : ''; return `<a class="btn-secondary" href="/candidate-report.html?id=${encodeURIComponent(aid)}${qs}" style="display:inline-block; margin-top:12px;"><i class="fas fa-file-alt"></i> View Report</a>`; })();

            const phase3 = (resultStatus === 'assessment_passed')
                ? 'Passed'
                : (resultStatus === 'assessment_failed')
                    ? 'Failed'
                    : (submitted ? 'Completed' : 'Result Pending');

            return `
                <div class="application-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap;">
                        <h3 style="margin:0;">${escapeHtml(app.jd_title || 'Job')}</h3>
                        <span style="background:${badgeColor}; color:white; padding:6px 10px; border-radius:999px; font-size:12px; font-weight:700; text-transform:uppercase;">${escapeHtml(badgeText)}</span>
                    </div>
                    <p style="margin-top:10px;"><strong>Phase:</strong> Applied → ${submitted ? 'Assessment Completed' : 'Assessment Pending'} → ${phase3}</p>
                    <p>Match Score: ${app.match_score || 'N/A'}%</p>
                    <p>Applied: ${app.applied_at ? new Date(app.applied_at).toLocaleDateString() : '-'}</p>
                    ${reasonHtml}
                    ${actions}
                </div>
            `;
        }).join('');
    } catch (error) {
        console.error('Failed to load assessment history:', error);
        container.innerHTML = '<p>Failed to load assessment history.</p>';
    }
}

// List available JDs for candidates to apply
async function loadAvailableJDsForCandidate() {
    const container = document.getElementById('availableJDs');
    if (!container) return;

    try {
        // Get all JDs
        const jds = await apiRequest('/candidates/jds', { method: 'GET' }).catch(() => []);
        
        // Get candidate's applications to check which jobs already applied to
        const applications = await apiRequest('/candidates/applications', { method: 'GET' }).catch(() => []);
        const appliedJdIds = new Set(applications.map(app => app.jd_id));
        
        if (!jds || jds.length === 0) {
            container.innerHTML = '<p>No job descriptions available yet.</p>';
            return;
        }

        if (jds.length === 0) {
            container.innerHTML = '<p style="text-align: center; color: #6c757d; padding: 40px;"><i class="fas fa-inbox" style="font-size: 48px; display: block; margin-bottom: 16px; opacity: 0.3;"></i>No job openings available at the moment. Check back soon!</p>';
            return;
        }

        const sortedJDs = [...jds].sort((a, b) => {
            const am = typeof a.match_score === 'number' ? a.match_score : -1;
            const bm = typeof b.match_score === 'number' ? b.match_score : -1;
            return bm - am;
        });

        container.innerHTML = sortedJDs
            .map(
                (jd) => {
                    const skills = jd.required_skills || [];
                    const skillsHtml = skills.length > 0 
                        ? `<div class="jd-skills">
                            ${skills.slice(0, 5).map(s => `<span class="skill-tag"><i class="fas fa-check-circle"></i> ${s.skill || s}</span>`).join('')}
                            ${skills.length > 5 ? `<span class="skill-tag">+${skills.length - 5} more</span>` : ''}
                           </div>`
                        : '';

                    const matchHtml = typeof jd.match_score === 'number'
                        ? `<p style="margin: 10px 0 0; font-weight: 700; color: #0b5ed7;"><i class="fas fa-chart-line"></i> Match: ${jd.match_score}%</p>`
                        : '';

                    const gaps = Array.isArray(jd.skill_gaps) ? jd.skill_gaps : [];
                    const gapsHtml = gaps.length > 0
                        ? `<p style="margin: 8px 0 0; color: #6c757d;"><strong>Skill gaps:</strong> ${gaps.slice(0, 5).join(', ')}${gaps.length > 5 ? '…' : ''}</p>`
                        : `<p style="margin: 8px 0 0; color: #28a745;"><strong>Skill gaps:</strong> None</p>`;
                    
                    const hasApplied = appliedJdIds.has(jd._id);
                    const buttonHtml = hasApplied
                        ? `<button class="apply-btn" disabled style="background: #6c757d; cursor: not-allowed; opacity: 0.7;">
                               <i class="fas fa-check-circle"></i> Already Applied
                           </button>`
                        : `<button class="apply-btn" data-jd-id="${jd._id}" data-apply-jd>
                               <i class="fas fa-paper-plane"></i> Apply Now & Get Assessment
                           </button>`;
                    
                    return `
                        <div class="jd-card" style="${hasApplied ? 'opacity: 0.8; border: 2px solid #28a745;' : ''}">
                            ${hasApplied ? '<div style="background: #28a745; color: white; padding: 8px; text-align: center; font-weight: 600; border-radius: 8px 8px 0 0; margin: -16px -16px 16px -16px;"><i class="fas fa-check-circle"></i> Application Submitted</div>' : ''}
                            <h3><i class="fas fa-briefcase"></i> ${jd.title}</h3>
                            <p>${jd.description.substring(0, 200)}${jd.description.length > 200 ? '...' : ''}</p>
                            ${matchHtml}
                            ${gapsHtml}
                            ${skillsHtml}
                            ${buttonHtml}
                        </div>
                    `;
                }
            )
            .join('');

        // Add event listeners only to active apply buttons
        container.querySelectorAll('[data-apply-jd]').forEach((btn) => {
            btn.addEventListener('click', async (e) => {
                const jdId = e.currentTarget.getAttribute('data-jd-id');
                const button = e.currentTarget;
                
                // Disable button immediately to prevent double-click
                button.disabled = true;
                button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Applying...';
                
                try {
                    const resp = await apiRequest('/candidates/apply', {
                        method: 'POST',
                        body: JSON.stringify({ jd_id: jdId }),
                    });
                    alert(
                        'Application submitted successfully! Check your email for the assessment link.',
                    );
                    // Reload to show updated status
                    loadAvailableJDsForCandidate();
                    loadCandidateApplications();
                } catch (error) {
                    alert('Failed to apply: ' + error.message);
                    // Re-enable button on error
                    button.disabled = false;
                    button.innerHTML = '<i class="fas fa-paper-plane"></i> Apply Now & Get Assessment';
                }
            });
        });
    } catch (error) {
        console.error('Failed to load available JDs for candidate:', error);
    }
}

// Recruiter Dashboard Statistics
async function loadRecruiterStats() {
    try {
        // Get all JDs
        const jds = await apiRequest('/recruiter/jds', { method: 'GET' });
        
        // Get all candidates (applications)
        const db_instance = await apiRequest('/recruiter/candidates', { method: 'GET' }).catch(() => []);
        
        // Update total JDs
        const totalJDsElement = document.getElementById('totalJDs');
        if (totalJDsElement) {
            totalJDsElement.textContent = jds.length || 0;
        }
        
        // Count unique candidates from all applications
        const uniqueCandidates = new Set();
        jds.forEach(jd => {
            if (jd.applicants && Array.isArray(jd.applicants)) {
                jd.applicants.forEach(candidateId => uniqueCandidates.add(candidateId));
            }
        });
        
        const totalCandidatesElement = document.getElementById('totalCandidates');
        if (totalCandidatesElement) {
            totalCandidatesElement.textContent = uniqueCandidates.size || 0;
        }
        
        // Calculate average match score (if available)
        // For now, show a placeholder or calculate from assessments
        const avgMatchScoreElement = document.getElementById('avgMatchScore');
        if (avgMatchScoreElement) {
            // You can implement actual match score calculation here
            avgMatchScoreElement.textContent = uniqueCandidates.size > 0 ? '85%' : '--';
        }
        
    } catch (error) {
        console.error('Failed to load recruiter stats:', error);
    }
}

// Recruiter Dashboard
async function loadJDs() {
    try {
        const jds = await apiRequest('/recruiter/jds');
        const container = document.getElementById('jdsList');
        const filterSelect = document.getElementById('jdFilter');

        if (jds.length === 0) {
            container.innerHTML = '<p>No job descriptions yet. Create one to get started.</p>';
            return;
        }

        container.innerHTML = jds.map(jd => `
            <div class="jd-card" data-id="${jd._id}">
                <h3>${jd.title}</h3>
                <p>${jd.description.substring(0, 150)}...</p>
                <p><strong>Applicants:</strong> ${jd.applicants?.length || 0}</p>
                <button class="btn-secondary edit-jd" data-id="${jd._id}">Edit</button>
            </div>
        `).join('');

        // Populate filter
        filterSelect.innerHTML = '<option value="">All JDs</option>' + 
            jds.map(jd => `<option value="${jd._id}">${jd.title}</option>`).join('');

        // Edit handlers
        document.querySelectorAll('.edit-jd').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const jdId = e.target.dataset.id;
                loadJDForEdit(jdId);
            });
        });
    } catch (error) {
        console.error('Failed to load JDs:', error);
    }
}

async function loadCandidates() {
    try {
        const jdId = document.getElementById('jdFilter').value;
        const sort = document.getElementById('sortFilter').value;
        const skill = document.getElementById('skillFilter').value;

        const params = new URLSearchParams();
        if (jdId) params.append('jd', jdId);
        if (sort) params.append('sort', sort);
        if (skill) params.append('skill', skill);

        const candidates = await apiRequest(`/recruiter/candidates?${params}`);
        const container = document.getElementById('candidatesList');

        if (candidates.length === 0) {
            container.innerHTML = '<p>No candidates found.</p>';
            return;
        }

        container.innerHTML = candidates.map(candidate => `
            <div class="candidate-card" data-id="${candidate._id}">
                <h3>${candidate.name}</h3>
                <p>Email: ${candidate.email}</p>
                <p>Match Score: ${candidate.match_score || 'N/A'}%</p>
                ${candidate.latest_application_status ? `<p>Status: ${candidate.latest_application_status}</p>` : ''}
                <p>Skills: ${candidate.skills?.slice(0, 5).join(', ') || 'N/A'}</p>
                <button class="btn-primary view-candidate" data-id="${candidate._id}">View Details</button>
            </div>
        `).join('');

        document.querySelectorAll('.view-candidate').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const candidateId = e.target.dataset.id;
                loadCandidateDetails(candidateId);
            });
        });
    } catch (error) {
        console.error('Failed to load candidates:', error);
    }
}

async function loadClearedCandidates() {
    const container = document.getElementById('clearedCandidatesList');
    if (!container) return;

    try {
        // Reuse filters for JD/skill if present
        const jdFilterEl = document.getElementById('jdFilter');
        const sortFilterEl = document.getElementById('sortFilter');
        const skillFilterEl = document.getElementById('skillFilter');

        const jdId = jdFilterEl ? jdFilterEl.value : '';
        const sort = sortFilterEl ? sortFilterEl.value : 'match';
        const skill = skillFilterEl ? skillFilterEl.value : '';

        const params = new URLSearchParams();
        if (jdId) params.append('jd', jdId);
        if (sort) params.append('sort', sort);
        if (skill) params.append('skill', skill);

        const candidates = await apiRequest(`/recruiter/candidates?${params}`);
        const cleared = candidates.filter(
            (c) => c.latest_application_status === 'assessment_passed',
        );

        if (cleared.length === 0) {
            container.innerHTML = '<p>No cleared candidates yet.</p>';
            return;
        }

        container.innerHTML = cleared
            .map(
                (candidate) => `
            <div class="candidate-card" data-id="${candidate._id}">
                <h3>${candidate.name}</h3>
                <p>Email: ${candidate.email}</p>
                <p>Match Score: ${candidate.match_score || 'N/A'}%</p>
                <p>Status: ${candidate.latest_application_status}</p>
                <p>Skills: ${candidate.skills?.slice(0, 5).join(', ') || 'N/A'}</p>
                <button class="btn-primary view-candidate" data-id="${candidate._id}">View Details</button>
            </div>
        `,
            )
            .join('');

        container.querySelectorAll('.view-candidate').forEach((btn) => {
            btn.addEventListener('click', (e) => {
                const candidateId = e.target.dataset.id;
                loadCandidateDetails(candidateId);
            });
        });
    } catch (error) {
        console.error('Failed to load cleared candidates:', error);
    }
}

async function loadCandidateDetails(candidateId) {
    try {
        const candidate = await apiRequest(`/recruiter/candidates/${candidateId}`);
        const modal = document.getElementById('candidateModal');
        const container = document.getElementById('candidateDetails');

        container.innerHTML = `
            <div class="detail-section">
                <h3>Basic Information</h3>
                <p><strong>Name:</strong> ${candidate.name}</p>
                <p><strong>Email:</strong> ${candidate.email}</p>
                <p><strong>Match Score:</strong> ${candidate.match_score || 'N/A'}%</p>
            </div>
            <div class="detail-section">
                <h3>Skills</h3>
                <p>${candidate.skills?.join(', ') || 'N/A'}</p>
            </div>
            <div class="detail-section">
                <h3>Assessments</h3>
                ${candidate.assessments?.map(ass => `
                    <div style="margin-bottom: 15px; padding: 15px; background: #f8fafc; border-radius: 8px;">
                        <p><strong>JD:</strong> ${ass.jd_title}</p>
                        <p><strong>Score:</strong> ${ass.skill_scores?.overall || 'N/A'}</p>
                        <p><strong>Emotion Summary:</strong> Confidence: ${ass.emotion_summaries?.confidence || 'N/A'}, Engagement: ${ass.emotion_summaries?.engagement || 'N/A'}</p>
                    </div>
                `).join('') || '<p>No assessments yet.</p>'}
            </div>
        `;

        modal.classList.remove('hidden');
    } catch (error) {
        console.error('Failed to load candidate details:', error);
    }
}

// JD Modal
if (document.getElementById('createJDBtn')) {
    document.getElementById('createJDBtn').addEventListener('click', () => {
        document.getElementById('jdModal').classList.remove('hidden');
        document.getElementById('jdForm').reset();
        document.getElementById('jdId').value = '';
        document.getElementById('jdModalTitle').textContent = 'Create Job Description';
        document.getElementById('skillsInput').innerHTML = '';
        if (document.getElementById('questionsInput')) {
            document.getElementById('questionsInput').innerHTML = '';
        }
    });
}

function updateCorrectAnswerOptions(block) {
    const select = block.querySelector('.correct-answer');
    if (!select) return;

    const current = select.value;
    const opts = [];
    block.querySelectorAll('.option-input').forEach(input => {
        const v = (input.value || '').trim();
        if (v) opts.push(v);
    });

    select.innerHTML = '<option value="">(Not set)</option>' + opts.map(o => {
        const esc = o.replace(/"/g, '&quot;');
        return `<option value="${esc}">${esc}</option>`;
    }).join('');

    if (current && opts.includes(current)) {
        select.value = current;
    }
}

async function loadJDForEdit(jdId) {
    try {
        const jd = await apiRequest(`/recruiter/jds/${jdId}`);

        document.getElementById('jdModal').classList.remove('hidden');
        document.getElementById('jdId').value = jd._id;
        document.getElementById('jdModalTitle').textContent = 'Edit Job Description';
        document.getElementById('jdTitle').value = jd.title || '';
        document.getElementById('jdDescription').value = jd.description || '';

        // Skills
        const skillsContainer = document.getElementById('skillsInput');
        skillsContainer.innerHTML = '';
        (jd.required_skills || []).forEach(s => {
            const row = document.createElement('div');
            row.className = 'skill-input-row';
            row.innerHTML = `
                <input type="text" placeholder="Skill name" required value="${(s.skill || '').replace(/"/g, '&quot;')}">
                <input type="number" placeholder="Weight (0-1)" min="0" max="1" step="0.1" required value="${typeof s.weight === 'number' ? s.weight : ''}">
                <button type="button" class="btn-text remove-skill">Remove</button>
            `;
            skillsContainer.appendChild(row);
            row.querySelector('.remove-skill').addEventListener('click', () => row.remove());
        });

        // Questions
        const questionsContainer = document.getElementById('questionsInput');
        if (questionsContainer) {
            questionsContainer.innerHTML = '';
            (jd.custom_questions || []).forEach(q => {
                // Reuse the same UI builder as Add Question
                document.getElementById('addQuestionBtn').click();
                const block = questionsContainer.lastElementChild;
                if (!block) return;

                const typeSelect = block.querySelector('.question-type');
                const textArea = block.querySelector('.question-text');
                const timeInput = block.querySelector('.question-time');

                if (typeSelect && q.type) typeSelect.value = q.type;
                if (textArea) textArea.value = q.text || '';
                if (timeInput && q.time_limit) timeInput.value = q.time_limit;

                // options + correct
                if (q.type === 'mcq') {
                    const optionInputs = block.querySelectorAll('.option-input');
                    const opts = q.options || [];
                    optionInputs.forEach((inp, i) => {
                        inp.value = opts[i] || '';
                    });

                    // add extra inputs if more than default
                    const addBtn = block.querySelector('.add-option-btn');
                    const optionsContainer = block.querySelector('.options-container');
                    if (addBtn && optionsContainer && opts.length > optionInputs.length) {
                        for (let i = optionInputs.length; i < opts.length; i++) {
                            addBtn.click();
                            const inputsAfter = block.querySelectorAll('.option-input');
                            inputsAfter[inputsAfter.length - 1].value = opts[i] || '';
                        }
                    }

                    const correctEl = block.querySelector('.correct-answer');
                    if (correctEl && q.correct_answer) {
                        correctEl.value = q.correct_answer;
                    }
                    updateCorrectAnswerOptions(block);
                }

                // Trigger visibility update
                if (typeSelect) typeSelect.dispatchEvent(new Event('change'));
            });
        }
    } catch (error) {
        alert('Failed to load JD: ' + error.message);
    }
}

if (document.getElementById('jdForm')) {
    document.getElementById('jdForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const skills = [];
        
        document.querySelectorAll('.skill-input-row').forEach(row => {
            const skillInput = row.querySelector('input[type="text"]');
            const weightInput = row.querySelector('input[type="number"]');
            if (skillInput.value && weightInput.value) {
                skills.push({
                    skill: skillInput.value,
                    weight: parseFloat(weightInput.value)
                });
            }
        });
        
        // Collect custom questions
        const customQuestions = [];
        document.querySelectorAll('.question-input-block').forEach(block => {
            const type = block.querySelector('.question-type').value;
            const text = block.querySelector('.question-text').value;
            const timeLimit = parseInt(block.querySelector('.question-time').value);
            
            const question = {
                type: type,
                text: text,
                time_limit: timeLimit
            };
            
            // Add options for MCQ
            if (type === 'mcq') {
                const options = [];
                block.querySelectorAll('.option-input').forEach(input => {
                    if (input.value.trim()) {
                        options.push(input.value.trim());
                    }
                });
                question.options = options;

                const correctEl = block.querySelector('.correct-answer');
                const correctVal = correctEl ? (correctEl.value || '').trim() : '';
                if (correctVal) {
                    question.correct_answer = correctVal;
                }
            }
            
            if (text.trim()) {
                customQuestions.push(question);
            }
        });

        const data = {
            title: document.getElementById('jdTitle').value,
            description: document.getElementById('jdDescription').value,
            required_skills: skills,
            custom_questions: customQuestions
        };

        const jdId = document.getElementById('jdId').value;
        const endpoint = jdId ? `/recruiter/jds/${jdId}` : '/recruiter/jds';
        const method = jdId ? 'PUT' : 'POST';

        try {
            await apiRequest(endpoint, {
                method,
                body: JSON.stringify(data),
            });
            document.getElementById('jdModal').classList.add('hidden');
            loadRecruiterStats();
            loadJDs();
        } catch (error) {
            alert('Failed to save JD: ' + error.message);
        }
    });
}

if (document.getElementById('addSkillBtn')) {
    document.getElementById('addSkillBtn').addEventListener('click', () => {
        const container = document.getElementById('skillsInput');
        const row = document.createElement('div');
        row.className = 'skill-input-row';
        row.innerHTML = `
            <input type="text" placeholder="Skill name" required>
            <input type="number" placeholder="Weight (0-1)" min="0" max="1" step="0.1" required>
            <button type="button" class="btn-text remove-skill">Remove</button>
        `;
        container.appendChild(row);
        row.querySelector('.remove-skill').addEventListener('click', () => row.remove());
    });
}

// Add Question Button Handler
if (document.getElementById('addQuestionBtn')) {
    document.getElementById('addQuestionBtn').addEventListener('click', () => {
        const container = document.getElementById('questionsInput');
        const questionDiv = document.createElement('div');
        questionDiv.className = 'question-input-block';
        questionDiv.style.cssText = 'border: 2px solid #e3e8ff; padding: 20px; margin-bottom: 15px; border-radius: 12px; background: #f8f9fa;';
        
        const questionNum = container.children.length + 1;
        
        questionDiv.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                <h4 style="margin: 0; color: #0b5ed7;"><i class="fas fa-question-circle"></i> Question ${questionNum}</h4>
                <button type="button" class="btn-text remove-question" style="color: #dc3545;"><i class="fas fa-trash"></i> Remove</button>
            </div>
            
            <div style="margin-bottom: 15px;">
                <label style="display: block; margin-bottom: 5px; font-weight: 600;">Question Type:</label>
                <select class="question-type" style="width: 100%; padding: 10px; border: 2px solid #e3e8ff; border-radius: 8px;">
                    <option value="mcq">Multiple Choice (MCQ)</option>
                    <option value="text">Text Answer</option>
                    <option value="coding">Coding Challenge</option>
                </select>
            </div>
            
            <div style="margin-bottom: 15px;">
                <label style="display: block; margin-bottom: 5px; font-weight: 600;">Question Text:</label>
                <textarea class="question-text" rows="3" placeholder="Enter your question here..." required style="width: 100%; padding: 10px; border: 2px solid #e3e8ff; border-radius: 8px; font-family: inherit;"></textarea>
            </div>
            
            <div class="mcq-options" style="margin-bottom: 15px;">
                <label style="display: block; margin-bottom: 5px; font-weight: 600;">Answer Options (for MCQ):</label>
                <div class="options-container">
                    <input type="text" class="option-input" placeholder="Option 1" style="width: 100%; padding: 8px; margin-bottom: 8px; border: 1px solid #dee2e6; border-radius: 6px;">
                    <input type="text" class="option-input" placeholder="Option 2" style="width: 100%; padding: 8px; margin-bottom: 8px; border: 1px solid #dee2e6; border-radius: 6px;">
                    <input type="text" class="option-input" placeholder="Option 3" style="width: 100%; padding: 8px; margin-bottom: 8px; border: 1px solid #dee2e6; border-radius: 6px;">
                    <input type="text" class="option-input" placeholder="Option 4" style="width: 100%; padding: 8px; margin-bottom: 8px; border: 1px solid #dee2e6; border-radius: 6px;">
                </div>
                <button type="button" class="add-option-btn btn-text" style="color: #0b5ed7;"><i class="fas fa-plus"></i> Add Option</button>
                <div class="correct-answer-wrap" style="margin-top: 12px;">
                    <label style="display: block; margin-bottom: 5px; font-weight: 600;">Correct Answer (optional):</label>
                    <select class="correct-answer" style="width: 100%; padding: 10px; border: 2px solid #e3e8ff; border-radius: 8px;">
                        <option value="">(Not set)</option>
                    </select>
                </div>
            </div>
            
            <div style="margin-bottom: 10px;">
                <label style="display: block; margin-bottom: 5px; font-weight: 600;">Time Limit (seconds):</label>
                <input type="number" class="question-time" value="300" min="60" max="1800" style="width: 150px; padding: 8px; border: 2px solid #e3e8ff; border-radius: 8px;">
            </div>
        `;
        
        container.appendChild(questionDiv);
        
        // Remove question handler
        questionDiv.querySelector('.remove-question').addEventListener('click', () => {
            questionDiv.remove();
            // Renumber remaining questions
            Array.from(container.children).forEach((q, i) => {
                q.querySelector('h4').innerHTML = `<i class="fas fa-question-circle"></i> Question ${i + 1}`;
            });
        });
        
        // Add option handler
        questionDiv.querySelector('.add-option-btn').addEventListener('click', function() {
            const optionsContainer = this.previousElementSibling;
            const optionNum = optionsContainer.children.length + 1;
            const newOption = document.createElement('input');
            newOption.type = 'text';
            newOption.className = 'option-input';
            newOption.placeholder = `Option ${optionNum}`;
            newOption.style.cssText = 'width: 100%; padding: 8px; margin-bottom: 8px; border: 1px solid #dee2e6; border-radius: 6px;';
            optionsContainer.appendChild(newOption);

            newOption.addEventListener('input', () => updateCorrectAnswerOptions(questionDiv));
            updateCorrectAnswerOptions(questionDiv);
        });

        // Keep correct answers dropdown in sync with option inputs
        questionDiv.querySelectorAll('.option-input').forEach(input => {
            input.addEventListener('input', () => updateCorrectAnswerOptions(questionDiv));
        });
        updateCorrectAnswerOptions(questionDiv);
        
        // Show/hide options based on question type
        const typeSelect = questionDiv.querySelector('.question-type');
        const optionsDiv = questionDiv.querySelector('.mcq-options');
        
        typeSelect.addEventListener('change', function() {
            if (this.value === 'mcq') {
                optionsDiv.style.display = 'block';
            } else {
                optionsDiv.style.display = 'none';
            }
        });
    });
}

// Dashboard Navigation
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        const target = item.getAttribute('href').substring(1);
        
        document.querySelectorAll('.dashboard-section').forEach(section => {
            section.classList.add('hidden');
        });
        document.getElementById(target).classList.remove('hidden');
        
        document.querySelectorAll('.nav-item').forEach(nav => {
            nav.classList.remove('active');
        });
        item.classList.add('active');

        if (target === 'assessments') {
            loadCandidateAssessments();
        }
    });
});

// Logout
if (document.getElementById('logoutBtn')) {
    document.getElementById('logoutBtn').addEventListener('click', () => {
        removeAuthToken();
        localStorage.removeItem('currentUser');
        window.location.href = '/';
    });
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initParallax();
    
    const user = getCurrentUser();
    if (user && document.getElementById('userName')) {
        document.getElementById('userName').textContent = user.name || user.email;
    }
    if (user && document.getElementById('welcomeName')) {
        document.getElementById('welcomeName').textContent = user.name || user.email;
    }
    if (user && document.getElementById('notificationName')) {
        document.getElementById('notificationName').textContent = user.name || user.email;
    }
    // Populate company name for recruiters in badge
    if (user && user.company && document.getElementById('companyName')) {
        document.getElementById('companyName').textContent = user.company;
    } else if (document.getElementById('companyBadge') && (!user || !user.company)) {
        // Hide company badge if no company
        document.getElementById('companyBadge').style.display = 'none';
    }

    // Load data based on page
    if (document.getElementById('applicationsList')) {
        loadCandidateApplications();
        loadAvailableJDsForCandidate();
    }
    if (document.getElementById('assessmentsList')) {
        // If user loads with #assessments already selected, populate it.
        if ((window.location.hash || '') === '#assessments') {
            loadCandidateAssessments();
        }
    }
    if (document.getElementById('resumeFile')) {
        loadMyResume();
    }
    if (document.getElementById('jdsList')) {
        loadRecruiterStats();
        loadJDs();
    }
    if (document.getElementById('candidatesList')) {
        loadCandidates();
        document.getElementById('jdFilter').addEventListener('change', loadCandidates);
        document.getElementById('sortFilter').addEventListener('change', loadCandidates);
        document.getElementById('skillFilter').addEventListener('input', loadCandidates);
        // Also refresh cleared candidates when filters change
        document.getElementById('jdFilter').addEventListener('change', loadClearedCandidates);
        document.getElementById('sortFilter').addEventListener('change', loadClearedCandidates);
        document.getElementById('skillFilter').addEventListener('input', loadClearedCandidates);
        loadClearedCandidates();
    }

    if (document.getElementById('resultsList')) {
        initResultsTab();
    }

    if (document.getElementById('reportContent')) {
        loadCandidateReportPage();
    }

    // Modal close handlers
    if (document.getElementById('closeJDModal')) {
        document.getElementById('closeJDModal').addEventListener('click', () => {
            document.getElementById('jdModal').classList.add('hidden');
        });
        document.getElementById('cancelJDModal').addEventListener('click', () => {
            document.getElementById('jdModal').classList.add('hidden');
        });
    }

    if (document.getElementById('closeCandidateModal')) {
        document.getElementById('closeCandidateModal').addEventListener('click', () => {
            document.getElementById('candidateModal').classList.add('hidden');
        });
    }
});

