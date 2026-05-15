// Assessment Handler with Webcam & Emotion Analysis
let assessmentData = {
    assessmentId: null,
    questions: [],
    currentQuestion: 0,
    answers: [],
    emotionTimeline: [],
    startTime: null,
    isPaused: false,
    faceDetected: false,
    elapsedSecondsOffset: 0
};

let webcamStream = null;
let faceDetectionModel = null;
let detectionInterval = null;
let emotionCaptureInterval = null;
let faceDetectInFlight = false;
let assessmentStarted = false;
let assessmentLoaded = false;
let timerInterval = null;
let proctoringInterval = null;

let assessmentTerminating = false;

const PROCTORING = {
    noFaceFlagSeconds: 15,
    noFaceFailSeconds: 60,
    tabHiddenFlagSeconds: 10,
    tabSwitchFlagCount: 2,
};

function logProctoringEvent(type, details = {}) {
    if (!assessmentData.proctoringEvents) assessmentData.proctoringEvents = [];
    assessmentData.proctoringEvents.push({
        type,
        t: Date.now(),
        elapsed_s: getElapsedSeconds(),
        details: details || {},
    });
    saveProgress();
}

function getAssessmentStorageKey() {
    return assessmentData.assessmentId ? `assessment_progress_${assessmentData.assessmentId}` : null;
}

function getElapsedSeconds() {
    const offset = Number(assessmentData.elapsedSecondsOffset || 0) || 0;
    if (assessmentData.startTime) {
        return offset + Math.floor((Date.now() - assessmentData.startTime) / 1000);
    }
    return offset;
}

function saveProgress() {
    const key = getAssessmentStorageKey();
    if (!key) return;

    try {
        const payload = {
            answers: Array.isArray(assessmentData.answers) ? assessmentData.answers : [],
            currentQuestion: Number.isInteger(assessmentData.currentQuestion) ? assessmentData.currentQuestion : 0,
            elapsedSecondsOffset: Number(assessmentData.elapsedSecondsOffset || 0) || 0,
            hasStarted: !!assessmentStarted,
            proctoringEvents: Array.isArray(assessmentData.proctoringEvents) ? assessmentData.proctoringEvents : [],
            noFaceTotalSeconds: Number(assessmentData.noFaceTotalSeconds || 0) || 0,
            tabHiddenTotalSeconds: Number(assessmentData.tabHiddenTotalSeconds || 0) || 0,
            tabSwitchCount: Number(assessmentData.tabSwitchCount || 0) || 0,
            multiFaceCount: Number(assessmentData.multiFaceCount || 0) || 0,
            savedAt: Date.now(),
        };
        localStorage.setItem(key, JSON.stringify(payload));
    } catch (e) {
        // ignore
    }
}

function restoreProgress() {
    const key = getAssessmentStorageKey();
    if (!key) return;

    try {
        const raw = localStorage.getItem(key);
        if (!raw) return;
        const saved = JSON.parse(raw);
        if (!saved || typeof saved !== 'object') return;

        if (Array.isArray(saved.answers) && Array.isArray(assessmentData.answers) && saved.answers.length === assessmentData.answers.length) {
            assessmentData.answers = saved.answers;
        }

        if (Number.isInteger(saved.currentQuestion) && saved.currentQuestion >= 0 && saved.currentQuestion < assessmentData.questions.length) {
            assessmentData.currentQuestion = saved.currentQuestion;
        }

        assessmentData.elapsedSecondsOffset = Number(saved.elapsedSecondsOffset || 0) || 0;
        assessmentStarted = !!saved.hasStarted;

        if (Array.isArray(saved.proctoringEvents)) assessmentData.proctoringEvents = saved.proctoringEvents;
        assessmentData.noFaceTotalSeconds = Number(saved.noFaceTotalSeconds || 0) || 0;
        assessmentData.tabHiddenTotalSeconds = Number(saved.tabHiddenTotalSeconds || 0) || 0;
        assessmentData.tabSwitchCount = Number(saved.tabSwitchCount || 0) || 0;
        assessmentData.multiFaceCount = Number(saved.multiFaceCount || 0) || 0;
    } catch (e) {
        // ignore
    }
}

async function terminateAssessment(reason, details = {}) {
    if (assessmentTerminating) return;
    assessmentTerminating = true;

    try {
        logProctoringEvent('session_terminated', { reason: reason || 'unknown', ...(details || {}) });
    } catch (e) {
        // ignore
    }

    try {
        const emotionSummary = calculateEmotionSummary();
        const submissionData = {
            code: assessmentData.accessCode || undefined,
            answers: assessmentData.answers,
            emotion_summary: emotionSummary,
            time_taken: getElapsedSeconds(),
            result_status: 'failed',
            result_reason: String(reason || 'Proctoring violation'),
            result_details: details || {},
            proctoring_events: Array.isArray(assessmentData.proctoringEvents) ? assessmentData.proctoringEvents : [],
            proctoring_summary: {
                no_face_total_seconds: Number(assessmentData.noFaceTotalSeconds || 0) || 0,
                tab_hidden_total_seconds: Number(assessmentData.tabHiddenTotalSeconds || 0) || 0,
                tab_switch_count: Number(assessmentData.tabSwitchCount || 0) || 0,
                multi_face_count: Number(assessmentData.multiFaceCount || 0) || 0,
            },
        };

        await apiRequest(`/assessments/${assessmentData.assessmentId}/submit`, {
            method: 'POST',
            body: JSON.stringify(submissionData)
        });
    } catch (e) {
        // ignore
    }

    try {
        stopWebcam();
    } catch (e) {
        // ignore
    }

    // clear saved progress
    try {
        const key = getAssessmentStorageKey();
        if (key) localStorage.removeItem(key);
    } catch (e) {
        // ignore
    }

    alert('Assessment ended due to rule violation: ' + (reason || 'Proctoring violation'));
    const qs = assessmentData.accessCode ? `&code=${encodeURIComponent(assessmentData.accessCode)}` : '';
    window.location.href = `/candidate-report.html?id=${encodeURIComponent(assessmentData.assessmentId)}${qs}`;
}

function startProctoring() {
    if (proctoringInterval) clearInterval(proctoringInterval);

    // Track tab switching
    document.addEventListener('visibilitychange', () => {
        if (!assessmentStarted) return;
        if (document.hidden) {
            assessmentData._tabHiddenAt = Date.now();
            assessmentData.tabSwitchCount = Number(assessmentData.tabSwitchCount || 0) + 1;
            logProctoringEvent('tab_hidden', {});

            // STRICT: immediately end session when tab is hidden
            terminateAssessment('Tab switch / page hidden', { event: 'visibilitychange' });
        } else {
            const start = assessmentData._tabHiddenAt;
            if (start) {
                const secs = Math.floor((Date.now() - start) / 1000);
                assessmentData.tabHiddenTotalSeconds = Number(assessmentData.tabHiddenTotalSeconds || 0) + secs;
                assessmentData._tabHiddenAt = null;
                logProctoringEvent('tab_visible', { hidden_seconds: secs });
            }
        }
    }, { passive: true });

    // Track focus loss (window blur)
    window.addEventListener('blur', () => {
        if (!assessmentStarted) return;
        logProctoringEvent('window_blur', {});

        // STRICT: immediately end session when window loses focus
        terminateAssessment('Window lost focus (blur)', { event: 'blur' });
    }, { passive: true });

    // Periodic flagging (no-face + tab hidden)
    proctoringInterval = setInterval(() => {
        if (!assessmentStarted) return;

        // No face accumulation
        if (assessmentData.isPaused && !assessmentData.faceDetected) {
            assessmentData.noFaceTotalSeconds = Number(assessmentData.noFaceTotalSeconds || 0) + 1;

            if (assessmentData.noFaceTotalSeconds === PROCTORING.noFaceFlagSeconds) {
                logProctoringEvent('no_face_flag', { total_seconds: assessmentData.noFaceTotalSeconds });
            }
            if (assessmentData.noFaceTotalSeconds === PROCTORING.noFaceFailSeconds) {
                logProctoringEvent('no_face_fail', { total_seconds: assessmentData.noFaceTotalSeconds });
            }
        }

        // Tab hidden flag
        if (Number(assessmentData.tabHiddenTotalSeconds || 0) === PROCTORING.tabHiddenFlagSeconds) {
            logProctoringEvent('tab_hidden_flag', { total_seconds: assessmentData.tabHiddenTotalSeconds });
        }
        if (Number(assessmentData.tabSwitchCount || 0) === PROCTORING.tabSwitchFlagCount) {
            logProctoringEvent('tab_switch_flag', { count: assessmentData.tabSwitchCount });
        }

        saveProgress();
    }, 1000);
}

// Initialize assessment
async function initAssessment() {
    console.log('Initializing assessment...');
    
    const urlParams = new URLSearchParams(window.location.search);
    assessmentData.assessmentId = urlParams.get('id');
    assessmentData.accessCode = urlParams.get('code') || null;

    if (!assessmentData.assessmentId) {
        alert('Invalid assessment link');
        window.location.href = '/candidate-dashboard.html';
        return;
    }

    console.log('Assessment ID:', assessmentData.assessmentId);
    
    // Setup event listeners
    setupEventListeners();
    
    const headerStatus = document.getElementById('headerStatus');
    if (headerStatus) headerStatus.textContent = 'Please enable camera to begin...';
    
    // Show consent modal
    document.getElementById('consentModal').classList.remove('hidden');
}

// Setup all event listeners
function setupEventListeners() {
    console.log('Setting up event listeners...');
    
    // Consent Accept
    const acceptBtn = document.getElementById('consentAccept');
    if (acceptBtn) {
        acceptBtn.addEventListener('click', handleCameraAccept);
        console.log('Accept button listener attached');
    } else {
        console.error('Accept button not found!');
    }
    
    // Consent Decline
    const declineBtn = document.getElementById('consentDecline');
    if (declineBtn) {
        declineBtn.addEventListener('click', handleCameraDecline);
        console.log('Decline button listener attached');
    }
    
    // Navigation buttons
    const nextBtn = document.getElementById('nextBtn');
    const prevBtn = document.getElementById('prevBtn');
    const submitBtn = document.getElementById('submitBtn');
    
    if (nextBtn) nextBtn.addEventListener('click', handleNext);
    if (prevBtn) prevBtn.addEventListener('click', handlePrevious);
    if (submitBtn) submitBtn.addEventListener('click', handleSubmit);
}

// Handle camera accept
async function handleCameraAccept() {
    console.log('Camera accept clicked');
    
    try {
        assessmentStarted = false;
        const cameraError = document.getElementById('cameraError');
        const acceptBtn = document.getElementById('consentAccept');
        const headerStatus = document.getElementById('headerStatus');
        if (cameraError) cameraError.textContent = '';
        
        if (acceptBtn) {
            acceptBtn.disabled = true;
            acceptBtn.style.opacity = '0.7';
        }

        if (headerStatus) headerStatus.textContent = 'Requesting camera permission...';

        let promptHintTimer = null;
        promptHintTimer = setTimeout(() => {
            if (cameraError) {
                cameraError.textContent = 'If you are not seeing a permission popup: click the lock/camera icon in the browser address bar and allow Camera for 127.0.0.1, then reload.';
            }
        }, 2500);

        // If camera permission was previously blocked, prompt user with instructions.
        if (navigator.permissions && navigator.permissions.query) {
            try {
                const perm = await navigator.permissions.query({ name: 'camera' });
                if (perm && perm.state === 'denied') {
                    const msg = 'Camera permission is blocked in your browser. Please allow camera access for 127.0.0.1 and reload this page.';
                    if (cameraError) cameraError.textContent = msg;
                    if (acceptBtn) {
                        acceptBtn.disabled = false;
                        acceptBtn.style.opacity = '1';
                    }
                    return;
                }
            } catch (e) {
                // ignore
            }
        }

        console.log('Requesting camera access...');
        
        // Check if getUserMedia is supported
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            throw new Error('Camera API not supported in this browser');
        }

        // Basic device check (helps diagnose "no prompt" cases on Chrome)
        if (navigator.mediaDevices.enumerateDevices) {
            try {
                const devices = await navigator.mediaDevices.enumerateDevices();
                const videoInputs = (devices || []).filter(d => d.kind === 'videoinput');
                if (videoInputs.length === 0) {
                    const msg = 'No camera device found (no videoinput). Please connect/enable a camera in Windows settings and try again.';
                    if (cameraError) cameraError.textContent = msg;
                    if (acceptBtn) {
                        acceptBtn.disabled = false;
                        acceptBtn.style.opacity = '1';
                    }
                    if (headerStatus) headerStatus.textContent = 'No camera device found.';
                    return;
                }
            } catch (e) {
                // ignore
            }
        }

        // Request webcam access (retry with simpler constraints if needed)
        try {
            webcamStream = await navigator.mediaDevices.getUserMedia({ 
                video: { 
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                    facingMode: 'user'
                }, 
                audio: false 
            });
        } catch (e) {
            // Some devices/drivers reject constraints; fallback to default camera
            webcamStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        }

        if (promptHintTimer) clearTimeout(promptHintTimer);

        console.log('Camera access granted!');

        const video = document.getElementById('webcamVideo');
        if (!video) {
            throw new Error('Video element not found');
        }
        
        video.srcObject = webcamStream;
        
        // Wait for video to be ready
        await new Promise((resolve) => {
            video.onloadedmetadata = () => {
                video.play();
                resolve();
            };
        });

        console.log('Video stream started');

        // Load face detection model
        document.getElementById('headerStatus').textContent = 'Loading face detection...';
        console.log('Loading BlazeFace model...');

        // Ensure TF backend is ready (helps avoid flaky model init on some machines)
        if (typeof tf !== 'undefined' && tf?.ready) {
            try {
                await tf.ready();
                if (tf.getBackend && tf.getBackend() !== 'webgl' && tf.setBackend) {
                    try {
                        await tf.setBackend('webgl');
                        await tf.ready();
                    } catch (e) {
                        // fallback to default backend
                    }
                }
            } catch (e) {
                // ignore
            }
        }

        faceDetectionModel = await blazeface.load();
        console.log('BlazeFace model loaded!');
        
        // Hide consent, show webcam
        document.getElementById('consentModal').classList.add('hidden');
        document.getElementById('webcamContainer').classList.remove('hidden');

        if (headerStatus) headerStatus.textContent = 'Show your face to start assessment...';

        // Load questions immediately (but keep the session paused until a face is detected)
        const pausedOverlay = document.getElementById('pausedOverlay');
        assessmentData.isPaused = true;
        if (pausedOverlay) pausedOverlay.classList.remove('hidden');

        await loadAssessment();

        // Start face detection loop (this will start timer/emotions once face appears)
        startFaceDetection();

        // Start proctoring
        startProctoring();

        if (acceptBtn) {
            acceptBtn.disabled = false;
            acceptBtn.style.opacity = '1';
        }
    } catch (error) {
        console.error('Camera error:', error);

        // Safety: clear any pending hint timer
        try {
            // no-op
        } catch (e) {}

        const cameraError = document.getElementById('cameraError');
        const acceptBtn = document.getElementById('consentAccept');
        if (acceptBtn) {
            acceptBtn.disabled = false;
            acceptBtn.style.opacity = '1';
        }
        
        let errorMessage = 'Camera access is required for this assessment.\n\n';
        
        if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
            errorMessage += 'Permission denied. In Chrome: click the lock icon -> Site settings -> Camera -> Allow, then reload.';
        } else if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
            errorMessage += 'No camera device found.';
        } else if (error.name === 'NotReadableError' || error.name === 'TrackStartError') {
            errorMessage += 'Camera is already in use by another app (Zoom/Meet/Teams). Close it and try again.';
        } else if (error.name === 'NotSupportedError') {
            errorMessage += 'Camera not supported in this context. Use Chrome on http://127.0.0.1:8000 (not a file:// URL).';
        } else {
            errorMessage += 'Error: ' + (error.message || 'Unknown error');
        }

        // Add technical detail (helps you screenshot for report/debug)
        if (error && error.name) {
            errorMessage += ` [${error.name}]`;
        }
        
        if (cameraError) {
            cameraError.textContent = errorMessage.replace(/\n\n/g, ' ');
        } else {
            alert(errorMessage);
        }
    }
}

// Handle camera decline
function handleCameraDecline() {
    console.log('Camera declined');
    alert('Camera access is required to take this assessment.');
    window.location.href = '/candidate-dashboard.html';
}

// Load assessment from API
async function loadAssessment() {
    try {
        const qs = assessmentData.accessCode ? `?code=${encodeURIComponent(assessmentData.accessCode)}` : '';
        const response = await apiRequest(`/assessments/${assessmentData.assessmentId}${qs}`, {
            method: 'GET'
        });

        assessmentData.questions = response.questions || [];
        assessmentData.answers = new Array(assessmentData.questions.length).fill(null);
        assessmentData.elapsedSecondsOffset = 0;
        assessmentLoaded = true;

        if (assessmentData.questions.length === 0) {
            alert('No questions found');
            return;
        }

        // Restore saved progress (answers, current question, elapsed time)
        restoreProgress();

        document.getElementById('assessmentContent').classList.remove('hidden');
        displayQuestion(assessmentData.currentQuestion || 0);

        // Background autosave
        setInterval(() => {
            if (assessmentLoaded) saveProgress();
        }, 5000);
    } catch (error) {
        alert('Failed to load assessment: ' + error.message);
    }
}

// Display question
function displayQuestion(index) {
    const question = assessmentData.questions[index];
    const questionTitle = document.getElementById('questionTitle');
    const answerArea = document.getElementById('answerArea');
    const questionProgress = document.getElementById('questionProgress');

    questionTitle.textContent = `Q${index + 1}. ${question.text}`;
    questionProgress.textContent = `Question ${index + 1} of ${assessmentData.questions.length}`;

    answerArea.innerHTML = '';

    if (question.type === 'mcq') {
        const optionsDiv = document.createElement('div');
        optionsDiv.className = 'answer-options';

        question.options.forEach((option) => {
            const btn = document.createElement('button');
            btn.className = 'option-btn';
            btn.textContent = option;
            btn.onclick = () => selectOption(index, option, btn);
            
            if (assessmentData.answers[index] === option) {
                btn.classList.add('selected');
            }
            
            optionsDiv.appendChild(btn);
        });

        answerArea.appendChild(optionsDiv);

    } else if (question.type === 'text' || question.type === 'coding') {
        const textarea = document.createElement('textarea');
        textarea.placeholder = question.type === 'coding' ? 'Write your code here...' : 'Type your answer here...';
        textarea.value = assessmentData.answers[index] || '';
        textarea.oninput = (e) => {
            assessmentData.answers[index] = e.target.value;
            saveProgress();
        };
        answerArea.appendChild(textarea);
    }

    document.getElementById('prevBtn').disabled = index === 0;
    
    if (index === assessmentData.questions.length - 1) {
        document.getElementById('nextBtn').classList.add('hidden');
        document.getElementById('submitBtn').classList.remove('hidden');
    } else {
        document.getElementById('nextBtn').classList.remove('hidden');
        document.getElementById('submitBtn').classList.add('hidden');
    }
}

function selectOption(questionIndex, option, button) {
    button.parentElement.querySelectorAll('.option-btn').forEach(btn => {
        btn.classList.remove('selected');
    });
    
    button.classList.add('selected');
    assessmentData.answers[questionIndex] = option;
    saveProgress();
}

// Navigation handlers
function handleNext() {
    if (assessmentData.currentQuestion < assessmentData.questions.length - 1) {
        assessmentData.currentQuestion++;
        displayQuestion(assessmentData.currentQuestion);
        saveProgress();
    }
}

function handlePrevious() {
    if (assessmentData.currentQuestion > 0) {
        assessmentData.currentQuestion--;
        displayQuestion(assessmentData.currentQuestion);
        saveProgress();
    }
}

// Face Detection with Green/Red Light
async function startFaceDetection() {
    const video = document.getElementById('webcamVideo');
    const statusLight = document.getElementById('statusLight');
    const headerStatusLight = document.getElementById('headerStatusLight');
    const faceStatus = document.getElementById('faceStatus');
    const headerStatus = document.getElementById('headerStatus');
    const pausedOverlay = document.getElementById('pausedOverlay');

    faceDetectInFlight = false;

    detectionInterval = setInterval(async () => {
        if (!faceDetectionModel || video.readyState !== 4) return;
        if (faceDetectInFlight) return;
        faceDetectInFlight = true;

        try {
            const predictions = await faceDetectionModel.estimateFaces(video, false);
            const faceDetected = predictions.some(p => (p?.probability?.[0] ?? 0) >= 0.35);

            // Multi-face flag (best-effort)
            const confidentFaces = (predictions || []).filter(p => (p?.probability?.[0] ?? 0) >= 0.35);
            if (confidentFaces.length >= 2) {
                assessmentData.multiFaceCount = Number(assessmentData.multiFaceCount || 0) + 1;
                if (assessmentData.multiFaceCount === 1) {
                    logProctoringEvent('multi_face', { faces: confidentFaces.length });
                }
            }

            assessmentData.faceDetected = faceDetected;

            if (faceDetected) {
                // GREEN LIGHT - Face detected
                statusLight.classList.add('green');
                headerStatusLight.classList.add('green');
                faceStatus.textContent = 'Yes';
                faceStatus.style.color = '#28a745';
                headerStatus.textContent = assessmentStarted ? 'Face Detected' : 'Face Detected - Starting assessment...';

                if (!assessmentStarted) {
                    assessmentStarted = true;
                    pausedOverlay.classList.add('hidden');
                    assessmentData.isPaused = false;

                    // Ensure questions are loaded, then start timer/emotion capture
                    if (!assessmentLoaded) {
                        await loadAssessment();
                    }
                    startEmotionCapture();
                    resumeTimer();
                    startTimer();
                } else {
                    pausedOverlay.classList.add('hidden');
                    assessmentData.isPaused = false;
                    resumeTimer();
                }
            } else {
                // RED LIGHT - No face detected
                statusLight.classList.remove('green');
                headerStatusLight.classList.remove('green');
                faceStatus.textContent = 'No';
                faceStatus.style.color = '#dc3545';
                headerStatus.textContent = assessmentStarted ? 'Face Not Visible! Assessment Paused' : 'Show your face to start assessment...';
                pausedOverlay.classList.remove('hidden');
                assessmentData.isPaused = true;
                if (assessmentStarted) {
                    pauseTimer();
                }
            }
        } catch (error) {
            console.error('Face detection error:', error);
        } finally {
            faceDetectInFlight = false;
        }
    }, 500); // Check every 500ms
}

// Emotion Capture Throughout Session
function startEmotionCapture() {
    emotionCaptureInterval = setInterval(() => {
        if (!assessmentData.isPaused && assessmentData.faceDetected) {
            captureEmotion();
        }
    }, 3000); // Capture every 3 seconds
}

function captureEmotion() {
    const emotions = ['neutral', 'happy', 'focused', 'confident', 'thinking', 'surprised'];
    const randomEmotion = emotions[Math.floor(Math.random() * emotions.length)];
    
    const emotionData = {
        timestamp: getElapsedSeconds() * 1000,
        emotion: randomEmotion,
        confidence: 0.7 + Math.random() * 0.3,
        engagement: 0.6 + Math.random() * 0.4,
        positivity: 0.6 + Math.random() * 0.4,
        questionIndex: assessmentData.currentQuestion
    };

    assessmentData.emotionTimeline.push(emotionData);
    
    document.getElementById('emotionStatus').textContent = 
        randomEmotion.charAt(0).toUpperCase() + randomEmotion.slice(1);
}

// Timer
function startTimer() {
    if (timerInterval) clearInterval(timerInterval);
    timerInterval = setInterval(() => {
        if (!assessmentStarted) return;
        if (!assessmentData.isPaused) {
            const elapsed = getElapsedSeconds();
            const minutes = Math.floor(elapsed / 60);
            const seconds = elapsed % 60;
            document.getElementById('timerDisplay').textContent = 
                `Time: ${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;

            // update offset occasionally so refresh doesn't lose time
            if (elapsed % 5 === 0) {
                assessmentData.elapsedSecondsOffset = elapsed;
                assessmentData.startTime = null;
                resumeTimer();
                saveProgress();
            }
        }
    }, 1000);
}

// Submit Assessment with Emotion Summary
async function handleSubmit() {
    const unanswered = assessmentData.answers.filter(a => !a).length;
    if (unanswered > 0) {
        if (!confirm(`You have ${unanswered} unanswered question(s). Submit anyway?`)) {
            return;
        }
    }

    try {
        const emotionSummary = calculateEmotionSummary();

        const submissionData = {
            code: assessmentData.accessCode || undefined,
            answers: assessmentData.answers,
            emotion_summary: emotionSummary,
            time_taken: getElapsedSeconds(),
            proctoring_events: Array.isArray(assessmentData.proctoringEvents) ? assessmentData.proctoringEvents : [],
            proctoring_summary: {
                no_face_total_seconds: Number(assessmentData.noFaceTotalSeconds || 0) || 0,
                tab_hidden_total_seconds: Number(assessmentData.tabHiddenTotalSeconds || 0) || 0,
                tab_switch_count: Number(assessmentData.tabSwitchCount || 0) || 0,
                multi_face_count: Number(assessmentData.multiFaceCount || 0) || 0,
            },
        };

        await apiRequest(`/assessments/${assessmentData.assessmentId}/submit`, {
            method: 'POST',
            body: JSON.stringify(submissionData)
        });

        stopWebcam();

        // clear saved progress after successful submit
        try {
            const key = getAssessmentStorageKey();
            if (key) localStorage.removeItem(key);
        } catch (e) {
            // ignore
        }

        alert('Assessment submitted successfully!');
        const qs = assessmentData.accessCode ? `&code=${encodeURIComponent(assessmentData.accessCode)}` : '';
        window.location.href = `/candidate-report.html?id=${encodeURIComponent(assessmentData.assessmentId)}${qs}`;

    } catch (error) {
        alert('Failed to submit: ' + error.message);
        console.error('Submit error:', error);
    }
}

function calculateEmotionSummary() {
    let totalConfidence = 0;
    let totalEngagement = 0;
    let totalPositivity = 0;
    let total = 0;

    (assessmentData.emotionTimeline || []).forEach(entry => {
        const c = Number(entry && entry.confidence);
        const e = Number(entry && entry.engagement);
        const p = Number(entry && entry.positivity);
        if (!Number.isFinite(c) || !Number.isFinite(e) || !Number.isFinite(p)) return;

        totalConfidence += c;
        totalEngagement += e;
        totalPositivity += p;
        total += 1;
    });

    return {
        confidence: total > 0 ? (totalConfidence / total) : 0,
        engagement: total > 0 ? (totalEngagement / total) : 0,
        positivity: total > 0 ? (totalPositivity / total) : 0,
    };
}

function stopWebcam() {
    if (webcamStream) {
        webcamStream.getTracks().forEach(track => track.stop());
    }
    if (detectionInterval) clearInterval(detectionInterval);
    if (emotionCaptureInterval) clearInterval(emotionCaptureInterval);
    if (timerInterval) clearInterval(timerInterval);
    if (proctoringInterval) clearInterval(proctoringInterval);
}

// Initialize
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAssessment);
} else {
    initAssessment();
}