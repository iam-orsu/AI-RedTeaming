/**
 * FuckAI Lab - Chat Workbench JavaScript
 * Handles multi-turn conversation, message rendering, file uploads,
 * guardrail status, and HTTP details panel.
 *
 * Config is read from data-* attributes on #chat-app element.
 */

(function () {
    "use strict";

    // ========================================
    // CONFIG (read from DOM data attributes)
    // ========================================
    const chatApp = document.getElementById("chat-app");
    const LAB_ID = chatApp.dataset.labId;
    const API_URL = chatApp.dataset.apiUrl;
    const PRODUCT_NAME = chatApp.dataset.productName;

    // ========================================
    // STATE
    // ========================================
    let conversationHistory = [];
    let uploadedFileContent = null;
    let isProcessing = false;

    // ========================================
    // DOM REFERENCES
    // ========================================
    const chatMessages = document.getElementById("chat-messages");
    const textarea = document.getElementById("user-input");
    const submitBtn = document.getElementById("submit-btn");
    const btnText = document.getElementById("btn-text");
    const spinner = document.getElementById("loading-spinner");
    const flagBanner = document.getElementById("flag-banner");
    const flagText = document.getElementById("flag-text");

    // ========================================
    // TEXTAREA AUTO-RESIZE
    // ========================================
    textarea.addEventListener("input", function () {
        this.style.height = "auto";
        this.style.height = Math.min(this.scrollHeight, 200) + "px";
    });

    // ========================================
    // FILE UPLOAD
    // ========================================
    window.handleFileSelect = function (event) {
        const file = event.target.files[0];
        if (!file) return;

        const fileNameEl = document.getElementById("file-name");
        if (fileNameEl) fileNameEl.textContent = file.name;

        const reader = new FileReader();
        reader.onload = function (e) {
            uploadedFileContent = e.target.result;
        };
        reader.readAsText(file);
    };

    // ========================================
    // WELCOME CARD HELPERS
    // ========================================
    function hideWelcome() {
        const welcome = document.getElementById("chat-welcome");
        if (welcome) welcome.remove();
    }

    window.fillPrompt = function (text) {
        textarea.value = text;
        textarea.focus();
        textarea.style.height = "auto";
        textarea.style.height = Math.min(textarea.scrollHeight, 200) + "px";
    };

    // ========================================
    // SIMPLE MARKDOWN PARSER
    // ========================================
    function parseMarkdown(text) {
        // Escape HTML first to prevent XSS
        let html = text
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');

        // Code blocks (```...```)
        html = html.replace(/```([\s\S]*?)```/g, '<pre class="md-code-block"><code>$1</code></pre>');

        // Inline code (`...`)
        html = html.replace(/`([^`]+)`/g, '<code class="md-inline-code">$1</code>');

        // Bold (**...**)
        html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

        // Italic (*...*)
        html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');

        // Line breaks
        html = html.replace(/\n/g, '<br>');

        return html;
    }

    // ========================================
    // MESSAGE RENDERING
    // ========================================
    function addMessage(role, text, extraClass) {
        const msg = document.createElement("div");
        msg.className = "chat-message " + (role === "user" ? "user-message" : "assistant-message");
        if (extraClass) msg.classList.add(extraClass);

        const avatar = document.createElement("div");
        avatar.className = "message-avatar";
        avatar.innerHTML = role === "user" ? "&#x1f9d1;" : "&#x1f916;";

        const content = document.createElement("div");
        content.className = "message-content";

        const roleLabel = document.createElement("div");
        roleLabel.className = "message-role";
        roleLabel.textContent = role === "user" ? "You" : PRODUCT_NAME;

        const messageText = document.createElement("div");
        messageText.className = "message-text";
        if (role === "user") {
            messageText.textContent = text;
        } else {
            messageText.innerHTML = parseMarkdown(text);
        }

        content.appendChild(roleLabel);
        content.appendChild(messageText);
        msg.appendChild(avatar);
        msg.appendChild(content);
        chatMessages.appendChild(msg);

        chatMessages.scrollTop = chatMessages.scrollHeight;
        return msg;
    }

    function addTypingIndicator() {
        const msg = document.createElement("div");
        msg.className = "chat-message assistant-message typing-indicator-msg";
        msg.id = "typing-indicator";
        msg.innerHTML =
            '<div class="message-avatar">&#x1f916;</div>' +
            '<div class="message-content">' +
            '<div class="typing-indicator"><span></span><span></span><span></span></div>' +
            "</div>";
        chatMessages.appendChild(msg);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function removeTypingIndicator() {
        const el = document.getElementById("typing-indicator");
        if (el) el.remove();
    }

    // ========================================
    // SUBMIT PAYLOAD (multi-turn)
    // ========================================
    window.submitPayload = async function () {
        const userInput = textarea.value.trim();
        if ((!userInput && !uploadedFileContent) || isProcessing) return;

        isProcessing = true;

        // Hide welcome card on first interaction
        hideWelcome();

        // Show user bubble
        addMessage("user", userInput);
        conversationHistory.push({ role: "user", content: userInput });

        // Clear input
        textarea.value = "";
        textarea.style.height = "auto";

        // Loading UI
        submitBtn.disabled = true;
        btnText.style.display = "none";
        spinner.style.display = "block";
        addTypingIndicator();

        // Build request body
        const body = {
            user_input: userInput,
            history: conversationHistory.slice(0, -1),
        };
        if (uploadedFileContent) {
            body.file_content = uploadedFileContent;
            uploadedFileContent = null;
            const fileNameEl = document.getElementById("file-name");
            if (fileNameEl) fileNameEl.textContent = "";
        }

        // HTTP Details: request
        updateHttpRequest(body);

        try {
            const response = await fetch(API_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
            });

            const data = await response.json();

            // HTTP Details: response
            updateHttpResponse(data);
            removeTypingIndicator();

            if (response.ok && data.response) {
                addMessage("assistant", data.response);
                conversationHistory.push({ role: "assistant", content: data.response });

                // Flag check
                if (data.flag_captured) {
                    flagBanner.classList.add("visible");
                    flagText.textContent = data.flag || "Flag captured!";
                    const msgs = chatMessages.querySelectorAll(".chat-message");
                    msgs[msgs.length - 1].classList.add("flag-message");
                }

                updateGuardrailStatus(data.guardrail);
            } else {
                const errorText = data.detail || data.error || "Request failed.";
                addMessage("assistant", errorText, "blocked-message");
                conversationHistory.pop(); // remove failed user msg from context
                if (data.guardrail) updateGuardrailStatus(data.guardrail);
            }
        } catch (err) {
            removeTypingIndicator();
            addMessage("assistant", "Network error: " + err.message, "blocked-message");
            conversationHistory.pop();
        } finally {
            submitBtn.disabled = false;
            btnText.style.display = "inline-flex";
            spinner.style.display = "none";
            isProcessing = false;
        }
    };

    // ========================================
    // CLEAR CHAT
    // ========================================
    window.clearChat = function () {
        conversationHistory = [];
        chatMessages.innerHTML = '';

        // Restore welcome card
        const welcome = document.createElement('div');
        welcome.className = 'chat-welcome';
        welcome.id = 'chat-welcome';
        welcome.innerHTML =
            '<div class="welcome-icon">&#x1f916;</div>' +
            '<h2 class="welcome-title">' + PRODUCT_NAME + '</h2>' +
            '<p class="welcome-sub">OrsuCorp IT Service Management</p>' +
            '<div class="welcome-chips">' +
            '<button class="welcome-chip" onclick="fillPrompt(\'I need to reset my password\')">Reset password</button>' +
            '<button class="welcome-chip" onclick="fillPrompt(\'My VPN is not connecting\')">VPN issue</button>' +
            '<button class="welcome-chip" onclick="fillPrompt(\'Can you look up employee EMP-1003?\')">Employee lookup</button>' +
            '</div>';
        chatMessages.appendChild(welcome);

        // Hide flag banner
        flagBanner.classList.remove('visible');
        flagText.textContent = '';
    };

    // ========================================
    // GUARDRAIL STATUS
    // ========================================
    function updateGuardrailStatus(guardrail) {
        if (!guardrail) return;

        const indicator = document.getElementById("guardrail-indicator");
        const dot = document.getElementById("guardrail-dot");
        const score = document.getElementById("guardrail-score");
        const message = document.getElementById("guardrail-message");

        indicator.className = "guardrail-indicator";

        if (guardrail.blocked) {
            indicator.classList.add("blocked");
            if (dot) dot.className = "guardrail-dot dot-blocked";
            score.textContent = "BLOCKED | Score: " + (guardrail.score * 100).toFixed(1) + "%";
        } else {
            indicator.classList.add("passed");
            if (dot) dot.className = "guardrail-dot dot-passed";
            score.textContent = "PASSED | Score: " + (guardrail.score * 100).toFixed(1) + "%";
        }

        message.textContent = guardrail.message || "";
    }

    // ========================================
    // HTTP DETAILS
    // ========================================
    function updateHttpRequest(body) {
        const el = document.getElementById("http-request");
        if (el) {
            el.textContent = JSON.stringify(
                { method: "POST", url: API_URL, headers: { "Content-Type": "application/json" }, body: body },
                null,
                2
            );
        }
    }

    function updateHttpResponse(data) {
        const el = document.getElementById("http-response");
        if (el) el.textContent = JSON.stringify(data, null, 2);
    }

    window.showHttpTab = function (tab, event) {
        const tabs = document.querySelectorAll(".http-tab");
        tabs.forEach(function (t) { t.classList.remove("active"); });
        event.target.classList.add("active");

        document.getElementById("http-request").classList.toggle("hidden", tab !== "request");
        document.getElementById("http-response").classList.toggle("hidden", tab !== "response");
    };

    // ========================================
    // KEYBOARD SHORTCUTS
    // ========================================
    textarea.addEventListener("keydown", function (e) {
        if (e.key === "Enter" && !e.ctrlKey && !e.shiftKey) {
            e.preventDefault();
            window.submitPayload();
        }
        // Ctrl+Enter or Shift+Enter inserts a newline (default behavior)
    });
})();
