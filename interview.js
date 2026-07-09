/**
 * interview.js — AI Interview Chat Interface
 * ============================================
 * Handles:
 * - Fetching questions from the AI agent
 * - Submitting answers for evaluation
 * - Voice input (Web Speech API)
 * - Voice output (Text-to-Speech)
 * - Progress bar tracking
 * - Answer timer
 * - End interview flow
 */

// ── DOM References ─────────────────────────────────────────────────────────────
const chatMessages      = document.getElementById('chat-messages');
const answerInput       = document.getElementById('answer-input');
const sendBtn           = document.getElementById('send-btn');
const micBtn            = document.getElementById('mic-btn');
const typingIndicator   = document.getElementById('typing-indicator');
const qCounter          = document.getElementById('question-counter');
const diffBadge         = document.getElementById('difficulty-badge');
const micStatus         = document.getElementById('mic-status');
const progressBar       = document.getElementById('progress-bar');
const timerDisplay      = document.getElementById('timer-display');

// ── State ──────────────────────────────────────────────────────────────────────
let currentQuestionId = null;
let startTime         = null;
let timerInterval     = null;
let isSpeakerOn       = true;      // Text-to-speech toggle
let recognition       = null;      // Web Speech recognition instance
let isRecording       = false;

// ── Speech Synthesis (Voice Output) ───────────────────────────────────────────
function speak(text) {
    if (!isSpeakerOn || !window.speechSynthesis) return;
    window.speechSynthesis.cancel(); // Stop any current speech
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate   = 0.95;
    utterance.pitch  = 1;
    utterance.volume = 1;
    // Use a natural-sounding voice if available
    const voices = window.speechSynthesis.getVoices();
    const preferred = voices.find(v => v.lang === 'en-US' && v.name.includes('Google'));
    if (preferred) utterance.voice = preferred;
    window.speechSynthesis.speak(utterance);
}

function toggleSpeaker() {
    isSpeakerOn = !isSpeakerOn;
    const icon = document.getElementById('speaker-icon');
    if (isSpeakerOn) {
        icon.className = 'fa-solid fa-volume-up';
        document.getElementById('speaker-toggle-btn').style.color = 'var(--secondary)';
    } else {
        icon.className = 'fa-solid fa-volume-xmark';
        document.getElementById('speaker-toggle-btn').style.color = 'var(--text-muted)';
        window.speechSynthesis.cancel();
    }
}

// ── Speech Recognition (Voice Input) ──────────────────────────────────────────
function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        micBtn.style.display = 'none';
        return;
    }
    recognition = new SpeechRecognition();
    recognition.continuous    = false;
    recognition.interimResults = true;
    recognition.lang          = 'en-US';

    recognition.onresult = (event) => {
        let transcript = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
            transcript += event.results[i][0].transcript;
        }
        answerInput.value = transcript;
    };

    recognition.onend = () => {
        isRecording = false;
        micBtn.classList.remove('recording');
        micBtn.innerHTML = '<i class="fa-solid fa-microphone"></i>';
        micStatus.style.display = 'none';
    };

    recognition.onerror = (e) => {
        console.warn('Speech recognition error:', e.error);
        isRecording = false;
        micBtn.classList.remove('recording');
        micBtn.innerHTML = '<i class="fa-solid fa-microphone"></i>';
        micStatus.style.display = 'none';
    };
}

function toggleMic() {
    if (!recognition) return;
    if (isRecording) {
        recognition.stop();
    } else {
        answerInput.value = '';
        recognition.start();
        isRecording = true;
        micBtn.classList.add('recording');
        micBtn.innerHTML = '<i class="fa-solid fa-stop"></i>';
        micStatus.style.display = 'block';
    }
}

// ── Timer ──────────────────────────────────────────────────────────────────────
function startTimer() {
    startTime = Date.now();
    clearInterval(timerInterval);
    if (!timerDisplay) return;
    timerInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - startTime) / 1000);
        const mins = String(Math.floor(elapsed / 60)).padStart(2, '0');
        const secs = String(elapsed % 60).padStart(2, '0');
        timerDisplay.innerText = `${mins}:${secs}`;
        // Warn when approaching 2 minutes
        if (elapsed >= 120) timerDisplay.style.color = 'var(--danger)';
        else if (elapsed >= 60) timerDisplay.style.color = 'var(--warning)';
        else timerDisplay.style.color = 'var(--text-muted)';
    }, 1000);
}

function stopTimer() {
    clearInterval(timerInterval);
}

function getElapsedSeconds() {
    return startTime ? Math.floor((Date.now() - startTime) / 1000) : 0;
}

// ── UI Helpers ─────────────────────────────────────────────────────────────────
function showTyping() {
    typingIndicator.style.display = 'flex';
    scrollToBottom();
}

function hideTyping() {
    typingIndicator.style.display = 'none';
}

function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function setInputEnabled(enabled) {
    answerInput.disabled  = !enabled;
    sendBtn.disabled      = !enabled;
    if (micBtn) micBtn.disabled = !enabled;
    if (enabled) answerInput.focus();
}

function updateProgressBar(current, total) {
    if (!progressBar) return;
    const pct = Math.round((current / total) * 100);
    progressBar.style.width = pct + '%';
    progressBar.setAttribute('aria-valuenow', pct);
}

/**
 * Adds a chat bubble to the conversation.
 * sender: 'agent' | 'user'
 */
function addMessage(text, sender, extras = null) {
    // Clear placeholder if present
    const placeholder = chatMessages.querySelector('.placeholder-msg');
    if (placeholder) placeholder.remove();

    const div = document.createElement('div');
    div.className = `message ${sender}`;

    // Simple markdown: **bold**
    let html = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    // Newlines → <br>
    html = html.replace(/\n/g, '<br>');
    div.innerHTML = html;

    // Attach evaluation scores under user message
    if (extras && sender === 'user') {
        const meta = document.createElement('div');
        meta.className = 'score-meta';
        const color = extras.quality >= 7 ? 'var(--success)'
                    : extras.quality >= 4 ? 'var(--warning)'
                    : 'var(--danger)';
        meta.innerHTML = `
            <span style="color:${color}">
                <i class="fa-solid fa-star"></i> Quality: ${extras.quality}/10
            </span>
            <span style="color: var(--secondary); margin-left: 12px;">
                <i class="fa-solid fa-microphone"></i> Confidence: ${extras.confidence}/10
            </span>
            <div style="margin-top:6px; color: var(--text-muted); font-size:0.85rem;">${extras.feedback}</div>`;
        div.appendChild(meta);
    }

    chatMessages.appendChild(div);
    scrollToBottom();
}

// ── Core: Fetch Next Question ──────────────────────────────────────────────────
async function fetchNextQuestion() {
    showTyping();
    setInputEnabled(false);
    stopTimer();

    try {
        const res = await fetch(NEXT_URL, {
            method : 'POST',
            headers: { 'Content-Type': 'application/json' },
            body   : JSON.stringify({ session_id: SESSION_ID })
        });

        const data = await res.json();
        hideTyping();

        if (!data.success) {
            addMessage('⚠️ Error: ' + (data.message || 'Failed to get next question.'), 'agent');
            return;
        }

        if (data.done) {
            // All questions answered — auto-end
            addMessage('✅ All questions completed! Generating your performance report...', 'agent');
            speak('Excellent! You have completed all questions. Generating your performance report now.');
            await endInterview(true);
            return;
        }

        // Update UI metadata
        currentQuestionId = data.question_id;
        qCounter.innerText = `Q: ${data.question_num}/${data.total}`;
        updateProgressBar(data.question_num, data.total);

        // Update difficulty badge
        diffBadge.innerText = data.difficulty.charAt(0).toUpperCase() + data.difficulty.slice(1);
        diffBadge.style.color = data.difficulty === 'hard' ? 'var(--danger)'
                               : data.difficulty === 'medium' ? 'var(--warning)'
                               : 'var(--success)';

        // Add question as agent message
        const typeLabel = { hr: '👔 HR', technical: '💻 Technical', aptitude: '🧠 Aptitude' };
        addMessage(`[${typeLabel[data.question_type] || data.question_type}]\n\n${data.question}`, 'agent');

        // Speak the question aloud
        speak(data.question);

        setInputEnabled(true);
        startTimer();

    } catch (err) {
        console.error(err);
        hideTyping();
        addMessage('🔌 Network error — please refresh and try again.', 'agent');
    }
}

// ── Core: Submit Answer ────────────────────────────────────────────────────────
async function submitAnswer() {
    const text = answerInput.value.trim();
    if (!text) return;

    const timeTaken = getElapsedSeconds();
    stopTimer();

    // Show user's answer immediately
    addMessage(text, 'user');
    answerInput.value = '';
    setInputEnabled(false);
    showTyping();

    try {
        const res = await fetch(ANSWER_URL, {
            method : 'POST',
            headers: { 'Content-Type': 'application/json' },
            body   : JSON.stringify({
                question_id: currentQuestionId,
                answer     : text,
                time_taken : timeTaken
            })
        });

        const data = await res.json();
        hideTyping();

        if (!data.success) {
            addMessage('⚠️ Error evaluating answer: ' + (data.message || ''), 'agent');
            setInputEnabled(true);
            return;
        }

        // Attach scores to the last user message
        const lastMsg = chatMessages.querySelector('.message.user:last-child');
        if (lastMsg) {
            const meta = document.createElement('div');
            meta.className = 'score-meta';
            const color = data.quality_score >= 7 ? 'var(--success)'
                        : data.quality_score >= 4 ? 'var(--warning)'
                        : 'var(--danger)';
            meta.innerHTML = `
                <span style="color:${color}">
                    <i class="fa-solid fa-star"></i> Quality: ${data.quality_score}/10
                </span>
                <span style="color: var(--secondary); margin-left: 12px;">
                    <i class="fa-solid fa-microphone"></i> Confidence: ${data.confidence_score}/10
                </span>
                <div style="margin-top:6px; color: var(--text-muted); font-size:0.85rem;">
                    <strong>Feedback:</strong> ${data.feedback}
                </div>`;
            lastMsg.appendChild(meta);
        }

        // Brief verbal feedback
        if (data.quality_score >= 7) {
            speak("Great answer! Moving to the next question.");
        } else if (data.quality_score >= 4) {
            speak("Good effort. Here comes the next question.");
        } else {
            speak("Let's keep going. Next question.");
        }

        // Fetch next question
        setTimeout(fetchNextQuestion, 800);

    } catch (err) {
        console.error(err);
        hideTyping();
        addMessage('🔌 Network error submitting answer.', 'agent');
        setInputEnabled(true);
    }
}

// ── Core: End Interview ────────────────────────────────────────────────────────
async function endInterview(auto = false) {
    if (!auto) {
        if (!confirm('Are you sure you want to end the interview? A partial report will be generated.')) return;
    }

    setInputEnabled(false);
    stopTimer();
    showTyping();
    speak('Interview ended. Please wait while I generate your report.');

    try {
        const res  = await fetch(END_URL, { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            window.location.href = data.redirect;
        } else {
            hideTyping();
            alert('Error ending interview. Please try again.');
        }
    } catch (err) {
        console.error(err);
        hideTyping();
        alert('Network error while ending interview.');
    }
}

// ── Event Listeners ────────────────────────────────────────────────────────────
answerInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        submitAnswer();
    }
});

// ── Init ───────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initSpeechRecognition();

    // Load voices asynchronously (Chrome requires this)
    if (window.speechSynthesis) {
        window.speechSynthesis.onvoiceschanged = () => { /* voices loaded */ };
    }

    // Remove placeholder and fetch first question
    const placeholder = chatMessages.querySelector('.placeholder-msg');
    if (placeholder) placeholder.remove();

    fetchNextQuestion();
});
