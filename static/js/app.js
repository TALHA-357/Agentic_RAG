// static/js/app.js
// Modern, clean frontend logic for the RAG SaaS chat interface

document.addEventListener('DOMContentLoaded', () => {
    // ────────────────────────────────────────────────
    // DOM Elements
    // ────────────────────────────────────────────────
    const chatForm       = document.getElementById('chatForm');
    const questionInput  = document.getElementById('questionInput');
    const chatMessages   = document.getElementById('chatMessages');
    const fileInput      = document.getElementById('fileInput');
    const filesList      = document.getElementById('filesList');

    // ────────────────────────────────────────────────
    // Helpers
    // ────────────────────────────────────────────────
    function scrollToBottom(smooth = true) {
        chatMessages.scrollTo({
            top: chatMessages.scrollHeight,
            behavior: smooth ? 'smooth' : 'auto'
        });
    }

    function appendMessage(role, content, source = null) {
        const isUser = role === 'user';
        const bubbleClass = isUser 
            ? 'bg-blue-600 text-white' 
            : 'bg-zinc-800 text-zinc-100';

        const div = document.createElement('div');
        div.className = `flex ${isUser ? 'justify-end' : 'justify-start'} group animate-fade-in`;

        let html = `
            <div class="${bubbleClass} max-w-[78%] rounded-3xl px-6 py-4 shadow-sm">
                <div class="prose prose-invert prose-zinc text-[15.2px] leading-relaxed break-words">
                    ${content.replace(/\n/g, '<br>')}
                </div>
        `;

        if (!isUser && source && source !== 'No relevant sources found') {
            html += `
                <div class="mt-4 pt-3 border-t border-zinc-700/70 text-xs text-zinc-400 flex items-center gap-2">
                    <span class="font-medium">📚 Source:</span>
                    <span class="truncate">${source}</span>
                </div>
            `;
        }

        html += '</div>';
        div.innerHTML = html;
        chatMessages.appendChild(div);

        scrollToBottom();
    }

    // ────────────────────────────────────────────────
    // Load previous chat history
    // ────────────────────────────────────────────────
    async function loadHistory() {
        try {
            const res = await fetch('/history');
            if (!res.ok) throw new Error('Failed to load history');
            const messages = await res.json();

            chatMessages.innerHTML = '';
            messages.forEach(msg => {
                appendMessage(msg.role, msg.content);
            });
            scrollToBottom(false); // instant scroll on page load
        } catch (err) {
            console.error('History load error:', err);
        }
    }

    // ────────────────────────────────────────────────
    // Load user's uploaded documents in sidebar
    // ────────────────────────────────────────────────
    async function loadFiles() {
        try {
            const res = await fetch('/files');
            if (!res.ok) throw new Error();
            const files = await res.json();

            let html = `
                <div class="text-xs uppercase tracking-widest text-zinc-500 mb-4 px-2">
                    YOUR DOCUMENTS (${files.length})
                </div>
            `;

            if (files.length === 0) {
                html += `
                    <div class="text-center py-10 text-zinc-500 opacity-80">
                        <div class="text-5xl mb-3 opacity-50">📁</div>
                        <p class="text-sm">No documents uploaded yet</p>
                        <p class="text-xs mt-1">Drag & drop or click above to begin</p>
                    </div>
                `;
            } else {
                html += '<div class="space-y-1.5">';
                files.forEach(file => {
                    html += `
                        <div class="group flex items-center justify-between bg-zinc-800/60 hover:bg-zinc-700 transition rounded-2xl px-4 py-3 text-sm">
                            <span class="truncate flex-1 pr-3">${file}</span>
                            <button onclick="deleteFile('${file.replace(/'/g, "\\'")}')"
                                    class="text-red-400 hover:text-red-300 text-xl font-bold opacity-0 group-hover:opacity-100 transition px-2">
                                ×
                            </button>
                        </div>
                    `;
                });
                html += '</div>';
            }

            filesList.innerHTML = html;
        } catch (err) {
            filesList.innerHTML = '<div class="text-red-400 text-center py-6">Error loading files</div>';
        }
    }

    // ────────────────────────────────────────────────
    // Delete file
    // ────────────────────────────────────────────────
    window.deleteFile = async function(filename) {
        if (!confirm(`Delete "${filename}"?`)) return;

        try {
            const res = await fetch(`/delete/${encodeURIComponent(filename)}`, {
                method: 'DELETE'
            });
            const data = await res.json();
            if (data.success) {
                loadFiles();
            } else {
                alert(data.error || 'Could not delete file');
            }
        } catch (err) {
            alert('Network error while deleting');
        }
    };

    // ────────────────────────────────────────────────
    // Send question to backend
    // ────────────────────────────────────────────────
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const question = questionInput.value.trim();
        if (!question) return;

        appendMessage('user', question);
        questionInput.value = '';
        questionInput.focus();

        // Show loading bubble
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'flex justify-start';
        loadingDiv.innerHTML = `
            <div class="bg-zinc-800 text-zinc-400 max-w-[78%] rounded-3xl px-6 py-4 flex items-center gap-3">
                <div class="w-2 h-2 bg-blue-500 rounded-full animate-ping"></div>
                Thinking...
            </div>
        `;
        chatMessages.appendChild(loadingDiv);
        scrollToBottom();

        try {
            const res = await fetch('/ask', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ question })
            });

            const data = await res.json();
            loadingDiv.remove();

            if (data.error) {
                appendMessage('assistant', `⚠️ ${data.error}`);
            } else {
                appendMessage('assistant', data.answer, data.source);
            }
        } catch (err) {
            loadingDiv.remove();
            appendMessage('assistant', '❌ Connection error. Please try again.');
        }
    });

    // ────────────────────────────────────────────────
    // File upload handler
    // ────────────────────────────────────────────────
    fileInput.addEventListener('change', async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append('file', file);

        const status = document.createElement('div');
        status.className = 'text-blue-400 text-xs px-4 py-2 bg-zinc-800 rounded-2xl my-2 mx-2';
        status.textContent = `Uploading ${file.name}...`;
        filesList.prepend(status);

        try {
            const res = await fetch('/upload', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();

            status.remove();

            if (data.success) {
                alert(data.message || 'File uploaded and index updated!');
                loadFiles();
            } else {
                alert(data.error || 'Upload failed');
            }
        } catch (err) {
            status.remove();
            alert('Upload error – check your connection');
        }

        fileInput.value = ''; // reset input
    });

    // ────────────────────────────────────────────────
    // Focus input on "/" key (like many modern apps)
    // ────────────────────────────────────────────────
    document.addEventListener('keydown', (e) => {
        if (e.key === '/' && 
            document.activeElement.tagName !== 'INPUT' && 
            document.activeElement.tagName !== 'TEXTAREA') {
            e.preventDefault();
            questionInput.focus();
        }
    });

    // ────────────────────────────────────────────────
    // Initialize (only runs on chat page)
    // ────────────────────────────────────────────────
    if (window.location.pathname.includes('/chat')) {
        loadHistory();
        loadFiles();
        questionInput.focus();
        scrollToBottom(false);
    }
});