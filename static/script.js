const chatForm = document.getElementById('chatForm');
const userInput = document.getElementById('userInput');
const chatBox = document.getElementById('chatBox');
const realtimeToggle = document.getElementById('realtimeToggle');

let threadId = null;
let isRealtimeMode = false;
let ws = null;
let currentStreamingMessageDiv = null;
let currentStreamingContent = "";
let ttsBuffer = "";
let synthVoices = [];

// Load available voices
if (window.speechSynthesis) {
    synthVoices = window.speechSynthesis.getVoices();
    window.speechSynthesis.onvoiceschanged = () => {
        synthVoices = window.speechSynthesis.getVoices();
    };
}

if (realtimeToggle) {
    realtimeToggle.addEventListener('click', () => {
        isRealtimeMode = !isRealtimeMode;
        if (isRealtimeMode) {
            realtimeToggle.classList.add('active');
            connectWebSocket();
            startListening(); // Auto-start listening in realtime mode
        } else {
            realtimeToggle.classList.remove('active');
            stopListening();
            if (ws) {
                ws.close();
                ws = null;
            }
            if (window.speechSynthesis) window.speechSynthesis.cancel();
        }
    });
}

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${protocol}//${window.location.host}/ws/chat`);
    
    ws.onopen = () => {
        console.log("WebSocket connected");
        appendMessage('assistant', "🎙️ **Realtime Mode Enabled.** I'm listening via WebSocket. You can speak or type.");
    };
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.thread_id) {
            threadId = data.thread_id;
        }
        
        handleStreamingChunk(data.chunk, data.done);
    };
    
    ws.onclose = () => {
        console.log("WebSocket disconnected");
        if (isRealtimeMode) {
            setTimeout(connectWebSocket, 3000); // Auto-reconnect
        }
    };
}

function handleStreamingChunk(chunk, done) {
    if (!currentStreamingMessageDiv) {
        removeTyping();
        const msgDiv = document.createElement('div');
        msgDiv.className = `message assistant-message`;
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        
        msgDiv.appendChild(contentDiv);
        chatBox.appendChild(msgDiv);
        currentStreamingMessageDiv = contentDiv;
    }
    
    if (chunk) {
        currentStreamingContent += chunk;
        currentStreamingMessageDiv.innerHTML = marked.parse(currentStreamingContent);
        chatBox.scrollTop = chatBox.scrollHeight;

        if (isRealtimeMode) {
            ttsBuffer += chunk;
            // Check for sentence boundaries to speak naturally
            const match = ttsBuffer.match(/(.*?[.?!])\s+(.*)/s);
            if (match) {
                const sentenceToSpeak = match[1];
                ttsBuffer = match[2]; // Keep remainder
                speakText(sentenceToSpeak);
            }
        }
    }
    
    if (done) {
        if (isRealtimeMode && ttsBuffer.trim().length > 0) {
            speakText(ttsBuffer);
            ttsBuffer = "";
        }
        currentStreamingMessageDiv = null;
        currentStreamingContent = "";
        userInput.disabled = false;
        userInput.focus();
    }
}

function speakText(text) {
    if (!window.speechSynthesis) return;
    
    // Strip markdown characters before speaking
    const plainText = text.replace(/[*#_`]/g, '').trim();
    if (!plainText) return;
    
    const utterance = new SpeechSynthesisUtterance(plainText);
    utterance.lang = 'en-US';
    
    // Attempt to find a soft female voice
    if (synthVoices.length > 0) {
        // Priority: Google Female -> Windows Zira -> Any English Female
        let selectedVoice = synthVoices.find(v => v.name.includes('Google UK English Female') || v.name.includes('Google US English'));
        if (!selectedVoice) {
            selectedVoice = synthVoices.find(v => v.name.includes('Zira') || v.name.includes('Hazel')); // Windows native female voices
        }
        if (!selectedVoice) {
            selectedVoice = synthVoices.find(v => v.lang.startsWith('en') && v.name.toLowerCase().includes('female'));
        }
        
        if (selectedVoice) {
            utterance.voice = selectedVoice;
        }
    }

    // Soften the voice slightly
    utterance.pitch = 1.1; 
    utterance.rate = 0.95; 
    
    window.speechSynthesis.speak(utterance);
}

// Ensure markdown renders line breaks correctly
marked.setOptions({
    breaks: true,
    gfm: true
});

function appendMessage(role, text) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}-message`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    if (role === 'assistant') {
        contentDiv.innerHTML = marked.parse(text);
    } else {
        contentDiv.innerText = text; // Plain text for user input
    }
    
    msgDiv.appendChild(contentDiv);
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function showTyping() {
    const msgDiv = document.createElement('div');
    msgDiv.className = 'message assistant-message typing-container';
    msgDiv.id = 'typingIndicator';
    msgDiv.innerHTML = `
        <div class="typing-indicator">
            <div class="dot"></div>
            <div class="dot"></div>
            <div class="dot"></div>
        </div>
    `;
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function removeTyping() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.remove();
    }
}

chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const text = userInput.value.trim();
    if (!text) return;

    // Show user message
    appendMessage('user', text);
    userInput.value = '';
    
    // Show typing block
    showTyping();

    // Disable input while thinking
    userInput.disabled = true;

    if (isRealtimeMode && ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ message: text, thread_id: threadId }));
        return;
    }

    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text, thread_id: threadId })
        });
        
        const data = await response.json();
        
        // Update thread_id for continuity
        if (data.thread_id) {
            threadId = data.thread_id;
        }
        
        removeTyping();
        appendMessage('assistant', data.response);
        
    } catch (error) {
        removeTyping();
        appendMessage('assistant', "⚠️ **Error connecting to server.** Please make sure the backend is running and API keys are set.");
    } finally {
        userInput.disabled = false;
        userInput.focus();
    }
});

// --- Speech Recognition Logic ---
const micBtn = document.getElementById('micBtn');
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let isListening = false;

if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.lang = 'en-US';
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
        let interimTranscript = '';
        let finalTranscript = '';

        for (let i = event.resultIndex; i < event.results.length; ++i) {
            if (event.results[i].isFinal) {
                finalTranscript += event.results[i][0].transcript;
            } else {
                interimTranscript += event.results[i][0].transcript;
            }
        }
        
        const currentText = finalTranscript || interimTranscript;
        
        // Interrupt bot if user speaks (more than just a background noise blip)
        if (currentText.trim().length > 2 && window.speechSynthesis && window.speechSynthesis.speaking) {
            window.speechSynthesis.cancel();
            ttsBuffer = "";
        }

        userInput.value = currentText;

        // Auto-submit final results
        if (finalTranscript.trim() !== '') {
            setTimeout(() => {
                // If input hasn't been cleared, submit it
                if (userInput.value === currentText) {
                    chatForm.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
                }
            }, 800);
        }
    };

    recognition.onerror = (event) => {
        console.error("Speech recognition error", event.error);
        if (event.error !== 'no-speech' && event.error !== 'aborted') {
            stopListening();
        }
    };

    recognition.onend = () => {
        // Continuous listening logic for Realtime Mode
        if (isRealtimeMode && isListening) {
            try { recognition.start(); } catch(e) {}
        } else {
            stopListening();
        }
    };
} else {
    if(micBtn) micBtn.style.display = 'none'; // Hide if not supported
    console.warn("Speech Recognition API not supported in this browser.");
}

function startListening() {
    if (!recognition) return;
    try {
        isListening = true;
        recognition.start();
        micBtn.classList.add('listening');
        userInput.placeholder = "Listening...";
    } catch(e) {
        console.error(e);
    }
}

function stopListening() {
    isListening = false;
    if(recognition) recognition.stop();
    micBtn.classList.remove('listening');
    userInput.placeholder = "Ask about laptops, phones, or any product...";
}

if (micBtn) {
    micBtn.addEventListener('click', () => {
        if (isListening) {
            stopListening();
        } else {
            startListening();
        }
    });
}
