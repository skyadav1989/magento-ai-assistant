const chatForm = document.getElementById('chatForm');
const userInput = document.getElementById('userInput');
const chatBox = document.getElementById('chatBox');

let threadId = null;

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
