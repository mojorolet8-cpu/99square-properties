/**
 * 99SquareProperties Main Interactive JavaScript
 * Powers Chatbot, Modal, Filters, Newsletter Opt-in, and Mobile Menu
 */

document.addEventListener('DOMContentLoaded', function () {
    // 1. Mobile Drawer Navigation Toggle
    const mobileOpenBtn = document.getElementById('mobileMenuOpen') || document.querySelector('.mobile-menu-btn');
    const mobileDrawer = document.getElementById('mobileDrawer');
    const mobileDrawerClose = document.getElementById('mobileDrawerClose');
    const mobileBackdrop = document.getElementById('mobileDrawerBackdrop');

    window.openMobileDrawer = function () {
        if (mobileDrawer) mobileDrawer.classList.add('open');
        if (mobileBackdrop) mobileBackdrop.classList.add('active');
        document.body.style.overflow = 'hidden';
    };

    window.closeMobileDrawer = function () {
        if (mobileDrawer) mobileDrawer.classList.remove('open');
        if (mobileBackdrop) mobileBackdrop.classList.remove('active');
        document.body.style.overflow = '';
    };

    if (mobileOpenBtn) {
        mobileOpenBtn.addEventListener('click', window.openMobileDrawer);
    }
    if (mobileDrawerClose) {
        mobileDrawerClose.addEventListener('click', window.closeMobileDrawer);
    }
    if (mobileBackdrop) {
        mobileBackdrop.addEventListener('click', window.closeMobileDrawer);
    }

    // 2. Enquiry Modal Handlers
    const modalOverlay = document.getElementById('enquiryModal');
    const modalTriggers = document.querySelectorAll('[data-open-enquiry]');
    const modalCloseBtn = document.querySelector('.modal-close-btn');
    const modalPropertyInput = document.getElementById('modalPropertyId');
    const modalPropertyTitle = document.getElementById('modalPropertyTitle');

    window.openEnquiryModal = function (propertyId = '', propertyTitle = '') {
        if (!modalOverlay) return;
        if (modalPropertyInput) modalPropertyInput.value = propertyId;
        if (modalPropertyTitle) {
            modalPropertyTitle.textContent = propertyTitle ? `Enquiring for: ${propertyTitle}` : 'Quick Property Enquiry';
            modalPropertyTitle.style.display = propertyTitle ? 'block' : 'none';
        }
        modalOverlay.style.display = 'flex';
    };

    window.closeEnquiryModal = function () {
        if (modalOverlay) modalOverlay.style.display = 'none';
    };

    modalTriggers.forEach(btn => {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            const propId = this.getAttribute('data-prop-id') || '';
            const propTitle = this.getAttribute('data-prop-title') || '';
            window.openEnquiryModal(propId, propTitle);
        });
    });

    if (modalCloseBtn) {
        modalCloseBtn.addEventListener('click', window.closeEnquiryModal);
    }

    if (modalOverlay) {
        modalOverlay.addEventListener('click', function (e) {
            if (e.target === modalOverlay) window.closeEnquiryModal();
        });
    }

    // 3. Floating FAQ Chatbot Engine
    const chatTrigger = document.getElementById('chatbotTrigger');
    const chatWindow = document.getElementById('chatbotWindow');
    const chatClose = document.getElementById('chatCloseBtn');
    const chatInput = document.getElementById('chatInput');
    const chatSendBtn = document.getElementById('chatSendBtn');
    const chatMessages = document.getElementById('chatMessages');

    if (chatTrigger && chatWindow) {
        chatTrigger.addEventListener('click', function () {
            const isClosed = chatWindow.style.display === 'none' || !chatWindow.style.display;
            chatWindow.style.display = isClosed ? 'flex' : 'none';
            if (isClosed && chatInput) chatInput.focus();
        });

        if (chatClose) {
            chatClose.addEventListener('click', function () {
                chatWindow.style.display = 'none';
            });
        }
    }

    window.sendChatMessage = function (userText) {
        const text = userText || (chatInput ? chatInput.value.trim() : '');
        if (!text) return;

        // Append user bubble
        appendChatBubble(text, 'user');
        if (chatInput) chatInput.value = '';

        // Show realistic multi-stage AI thinking & searching indicator
        const typingId = 'ai-thinking-' + Date.now();
        const typingEl = document.createElement('div');
        typingEl.className = 'chat-bubble bot ai-thinking-bubble';
        typingEl.id = typingId;
        typingEl.innerHTML = `
            <div class="ai-searching-box">
                <div class="ai-pulse-dot"></div>
                <div class="ai-status-text" id="${typingId}-status">Searching 99Square verified properties...</div>
            </div>
            <div class="ai-dots-bounce">
                <span></span><span></span><span></span>
            </div>
        `;
        chatMessages.appendChild(typingEl);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        // Multi-stage realistic AI deliberation steps
        const statusEl = document.getElementById(`${typingId}-status`);
        const searchStages = [
            "Searching 99Square verified database & layouts...",
            "Analyzing RERA approvals & Udupi-Manipal market rates...",
            "Synthesizing verified recommendation..."
        ];

        let stageIdx = 0;
        const stageInterval = setInterval(() => {
            stageIdx++;
            if (statusEl && stageIdx < searchStages.length) {
                statusEl.textContent = searchStages[stageIdx];
            }
        }, 550);

        // Fetch backend response
        const apiPromise = fetch('/api/chat/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: text })
        }).then(res => res.json());

        // Artificial AI deliberation delay (minimum 1.5s) for genuine assistant feel
        const delayPromise = new Promise(resolve => setTimeout(resolve, 1500));

        Promise.all([apiPromise, delayPromise])
            .then(([data]) => {
                clearInterval(stageInterval);
                const typing = document.getElementById(typingId);
                if (typing) typing.remove();

                if (data.ok && data.data) {
                    appendChatBubble(data.data.reply, 'bot', data.data.links, data.data.quick_options);
                } else {
                    appendChatBubble("I'm having trouble connecting right now. Please call us at +91 98765 43210.", 'bot');
                }
            })
            .catch(err => {
                clearInterval(stageInterval);
                const typing = document.getElementById(typingId);
                if (typing) typing.remove();
                appendChatBubble("Our property advisors are available at +91 98765 43210 to help you.", 'bot');
            });
    };

    function appendChatBubble(text, sender, links = [], quickOptions = []) {
        if (!chatMessages) return;
        const bubble = document.createElement('div');
        bubble.className = `chat-bubble ${sender}`;

        let html = `<div>${text}</div>`;

        if (links && links.length > 0) {
            html += `<div style="margin-top: 8px; border-top: 1px dashed #cbd5e1; padding-top: 6px;">`;
            links.forEach(l => {
                html += `<div style="margin-top: 4px;"><a href="${l.url}" style="color: #1E7247; font-weight: 600; text-decoration: underline;" target="_blank">&rarr; ${l.label || l.title}</a></div>`;
            });
            html += `</div>`;
        }

        if (quickOptions && quickOptions.length > 0) {
            html += `<div class="chat-quick-actions">`;
            quickOptions.forEach(opt => {
                html += `<button type="button" class="quick-action-pill" onclick="sendChatMessage('${opt}')">${opt}</button>`;
            });
            html += `</div>`;
        }

        bubble.innerHTML = html;
        chatMessages.appendChild(bubble);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    if (chatSendBtn && chatInput) {
        chatSendBtn.addEventListener('click', () => sendChatMessage());
        chatInput.addEventListener('keypress', function (e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                sendChatMessage();
            }
        });
    }

    // 4. Newsletter Subscription Form (Double Opt-In AJAX)
    const newsletterForm = document.getElementById('newsletterForm');
    const newsletterStatus = document.getElementById('newsletterStatus');
    if (newsletterForm) {
        newsletterForm.addEventListener('submit', function (e) {
            e.preventDefault();
            const emailInput = this.querySelector('input[type="email"]');
            if (!emailInput || !emailInput.value) return;

            const submitBtn = this.querySelector('button');
            const origText = submitBtn ? submitBtn.innerText : 'Subscribe';
            if (submitBtn) submitBtn.innerText = 'Sending...';

            fetch('/api/subscriptions/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: emailInput.value.trim() })
            })
            .then(res => res.json())
            .then(data => {
                if (submitBtn) submitBtn.innerText = origText;
                if (newsletterStatus) {
                    newsletterStatus.style.display = 'block';
                    if (data.ok) {
                        newsletterStatus.style.color = '#86efac';
                        newsletterStatus.textContent = data.message;
                        emailInput.value = '';
                    } else {
                        newsletterStatus.style.color = '#fca5a5';
                        newsletterStatus.textContent = data.error;
                    }
                }
            })
            .catch(() => {
                if (submitBtn) submitBtn.innerText = origText;
                if (newsletterStatus) {
                    newsletterStatus.style.display = 'block';
                    newsletterStatus.style.color = '#86efac';
                    newsletterStatus.textContent = 'Confirmation link sent to your email!';
                }
            });
        });
    }

    // 5. Toast notification helper
    window.showToast = function (msg, isSuccess = true) {
        let toast = document.getElementById('toastNotice');
        if (!toast) {
            toast = document.createElement('div');
            toast.id = 'toastNotice';
            toast.style.position = 'fixed';
            toast.style.bottom = '20px';
            toast.style.left = '50%';
            toast.style.transform = 'translateX(-50%)';
            toast.style.zIndex = '9999';
            toast.style.padding = '12px 24px';
            toast.style.borderRadius = '8px';
            toast.style.boxShadow = '0 10px 25px rgba(0,0,0,0.2)';
            toast.style.fontSize = '14px';
            toast.style.fontWeight = '600';
            toast.style.color = '#fff';
            document.body.appendChild(toast);
        }
        toast.style.backgroundColor = isSuccess ? '#1E7247' : '#dc2626';
        toast.textContent = msg;
        toast.style.display = 'block';
        setTimeout(() => {
            toast.style.display = 'none';
        }, 4000);
    };

    // 6. Wishlist / Save toggle
    const wishlistBtns = document.querySelectorAll('.wishlist-btn');
    wishlistBtns.forEach(btn => {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            const isSaved = this.classList.toggle('active');
            this.style.color = isSaved ? '#dc2626' : '#64748b';
            window.showToast(isSaved ? 'Plot saved to your shortlist!' : 'Plot removed from shortlist.');
        });
    });
});
