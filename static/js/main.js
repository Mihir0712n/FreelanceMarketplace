// ==========================================================
// ApexLancer AI - Interactive Functions & Sandbox Controller
// ==========================================================

document.addEventListener("DOMContentLoaded", () => {
    // 1. Theme Toggle Functionality
    const themeToggleBtn = document.getElementById("theme-toggle");
    const currentTheme = localStorage.getItem("theme") || "dark";
    
    // Set initial theme
    document.documentElement.setAttribute("data-theme", currentTheme);
    updateThemeIcon(currentTheme);

    themeToggleBtn.addEventListener("click", () => {
        const theme = document.documentElement.getAttribute("data-theme");
        const newTheme = theme === "light" ? "dark" : "light";
        
        document.documentElement.setAttribute("data-theme", newTheme);
        localStorage.setItem("theme", newTheme);
        updateThemeIcon(newTheme);
    });

    function updateThemeIcon(theme) {
        if (theme === "light") {
            themeToggleBtn.innerHTML = '<i class="bi bi-moon-stars-fill"></i>';
        } else {
            themeToggleBtn.innerHTML = '<i class="bi bi-sun-fill"></i>';
        }
    }

    // 2. Header Scroll Effect
    const header = document.querySelector(".header");
    window.addEventListener("scroll", () => {
        if (window.scrollY > 50) {
            header.style.boxShadow = "var(--shadow-md)";
            header.style.backgroundColor = "var(--glass-bg)";
            header.style.borderBottom = "1px solid var(--border-color)";
        } else {
            header.style.boxShadow = "none";
            header.style.backgroundColor = "var(--glass-bg)";
            header.style.borderBottom = "1px solid var(--glass-border)";
        }
    });

    // ==========================================================
    // Universal Custom Select & Dropdown Engine (Theme Emerald UI)
    // ==========================================================
    function escapeHtml(text) {
        if (!text) return '';
        return String(text)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    function getIconForOption(text, value, customIcon) {
        if (customIcon) return customIcon;
        const lower = (String(text || '') + ' ' + String(value || '')).toLowerCase();

        // 1. Categories & Specialties
        if (lower.includes('all field') || lower.includes('all level') || lower.includes('all cat') || lower.includes('all role') || lower === 'all') {
            return 'bi-grid-fill';
        }
        if (lower.includes('blockchain') || lower.includes('smart contract') || lower.includes('solidity') || lower.includes('web3') || lower.includes('crypto')) {
            return 'bi-shield-lock';
        }
        if (lower.includes('ai &') || lower.includes('machine learning') || lower.includes('artificial') || lower.includes('deep learning') || lower.includes('neural') || lower.includes('nlp')) {
            return 'bi-cpu';
        }
        if (lower.includes('full-stack') || lower.includes('architect') || lower.includes('mern') || lower.includes('stack')) {
            return 'bi-layers';
        }
        if (lower.includes('frontend') || lower.includes('front-end') || lower.includes('react') || lower.includes('next.js') || lower.includes('vue') || lower.includes('web development') || lower.includes('web developer') || lower === 'web') {
            return 'bi-code-slash';
        }
        if (lower.includes('backend') || lower.includes('back-end') || lower.includes('microservice') || lower.includes('python') || lower.includes('django') || lower.includes('node') || lower.includes('api')) {
            return 'bi-hdd-network';
        }
        if (lower.includes('mobile') || lower.includes('ios') || lower.includes('android') || lower.includes('flutter') || lower.includes('react native') || lower.includes('app')) {
            return 'bi-phone';
        }
        if (lower.includes('design') || lower.includes('ui/ux') || lower.includes('figma') || lower.includes('graphic') || lower.includes('creative') || lower.includes('wireframe')) {
            return 'bi-palette';
        }

        // 2. Business & Onboarding
        if (lower.includes('startup')) return 'bi-rocket-takeoff';
        if (lower.includes('small business') || lower.includes('shop')) return 'bi-shop';
        if (lower.includes('enterprise') || lower.includes('corporation')) return 'bi-building';
        if (lower.includes('agency')) return 'bi-briefcase';
        if (lower.includes('individual') || lower.includes('just me') || lower.includes('first time')) return 'bi-person';
        if (lower.includes('technology') || lower.includes('software') || lower.includes('it')) return 'bi-laptop';
        if (lower.includes('finance') || lower.includes('banking')) return 'bi-cash-coin';
        if (lower.includes('healthcare') || lower.includes('medical')) return 'bi-heart-pulse';
        if (lower.includes('education') || lower.includes('learning')) return 'bi-mortarboard';
        if (lower.includes('e-commerce') || lower.includes('store')) return 'bi-cart-check';
        if (lower.includes('marketing') || lower.includes('advertising')) return 'bi-megaphone';
        if (lower.includes('real estate')) return 'bi-buildings';
        if (lower.includes('travel') || lower.includes('hospitality')) return 'bi-airplane';
        if (lower.includes('consulting')) return 'bi-chat-dots';
        if (lower.includes('media')) return 'bi-play-circle';

        // 3. Experience & Skills
        if (lower.includes('entry') || lower.includes('junior') || lower.includes('less than 1')) return 'bi-reception-1';
        if (lower.includes('intermediate') || lower.includes('1-2') || lower.includes('2-5')) return 'bi-reception-3';
        if (lower.includes('expert') || lower.includes('senior') || lower.includes('5-10') || lower.includes('10+')) return 'bi-stars';
        if (lower.includes('fluent') || lower.includes('native') || lower.includes('conversational') || lower.includes('basic') || lower.includes('language')) return 'bi-translate';

        // 4. Time & Duration
        if (lower.includes('less than 1 week') || lower.includes('less than 1 month')) return 'bi-lightning-charge';
        if (lower.includes('week') || lower.includes('month') || lower.includes('year') || lower.includes('timeline') || lower.includes('calendar')) return 'bi-calendar-event';
        if (lower.includes('minute') || lower.includes('hour') || lower.includes('time') || lower.includes('duration') || lower.includes('frequency') || lower.includes('monthly')) return 'bi-clock-history';

        // 5. Payment, Currency & Escrow
        if (lower.includes('inr') || lower.includes('₹') || lower.includes('rupee')) return 'bi-currency-rupee';
        if (lower.includes('usd') || lower.includes('$') || lower.includes('dollar')) return 'bi-currency-dollar';
        if (lower.includes('gbp') || lower.includes('£') || lower.includes('pound')) return 'bi-currency-pound';
        if (lower.includes('eur') || lower.includes('€') || lower.includes('euro')) return 'bi-currency-euro';
        if (lower.includes('wallet') || lower.includes('deposit') || lower.includes('balance')) return 'bi-wallet2';
        if (lower.includes('escrow') || lower.includes('milestone') || lower.includes('contract')) return 'bi-shield-check';
        if (lower.includes('fixed') || lower.includes('budget') || lower.includes('rate') || lower.includes('cost')) return 'bi-cash';

        // 6. Geography
        if (lower.includes('india') || lower === 'in') return 'bi-geo-alt-fill';
        if (lower.includes('united states') || lower === 'us' || lower.includes('united kingdom') || lower === 'gb' || lower.includes('europe') || lower === 'eu' || lower.includes('country')) return 'bi-geo-alt';

        return 'bi-check2-circle';
    }

    function initManualCustomDropdown(dropdown) {
        if (!dropdown || dropdown.dataset.initialized === 'true') return;
        dropdown.dataset.initialized = 'true';

        const trigger = dropdown.querySelector('.dropdown-trigger');
        const selectedText = dropdown.querySelector('.selected-option');
        const options = dropdown.querySelectorAll('.dropdown-option');
        const parent = dropdown.closest('.form-group') || dropdown.parentElement;
        const hiddenSelect = parent ? parent.querySelector('select') : null;

        if (trigger) {
            trigger.addEventListener('click', (e) => {
                e.stopPropagation();
                const wasOpen = dropdown.classList.contains('open');
                document.querySelectorAll('.custom-dropdown.open').forEach(d => {
                    if (d !== dropdown) d.classList.remove('open');
                });
                dropdown.classList.toggle('open', !wasOpen);
            });
        }

        options.forEach(opt => {
            opt.addEventListener('click', (e) => {
                e.stopPropagation();
                const val = opt.dataset.value;

                if (selectedText) {
                    selectedText.innerHTML = opt.innerHTML;
                    selectedText.dataset.value = val;
                }

                options.forEach(o => o.classList.remove('active'));
                opt.classList.add('active');
                dropdown.classList.remove('open');

                if (hiddenSelect) {
                    hiddenSelect.value = val;
                    hiddenSelect.dispatchEvent(new Event('change', { bubbles: true }));
                    hiddenSelect.dispatchEvent(new Event('input', { bubbles: true }));
                    if (typeof hiddenSelect.onchange === 'function') {
                        hiddenSelect.onchange();
                    }
                }
            });
        });
    }

    function enhanceNativeSelect(selectEl) {
        if (!selectEl || selectEl.dataset.customEnhanced === 'true') return;
        if (selectEl.dataset.noCustom === 'true') return;

        // Skip if already hidden and preceded by a custom-dropdown
        const prev = selectEl.previousElementSibling;
        if (prev && prev.classList.contains('custom-dropdown')) {
            initManualCustomDropdown(prev);
            return;
        }

        const parent = selectEl.closest('.form-group') || selectEl.parentElement;
        if (parent) {
            const siblingDropdown = parent.querySelector('.custom-dropdown');
            if (siblingDropdown && siblingDropdown !== selectEl) {
                initManualCustomDropdown(siblingDropdown);
                return;
            }
        }

        selectEl.dataset.customEnhanced = 'true';

        const customDropdown = document.createElement('div');
        customDropdown.className = 'custom-dropdown apex-enhanced-select';
        if (selectEl.id) {
            customDropdown.id = selectEl.id + '-custom-dropdown';
        }

        function renderOptions() {
            const selectedOpt = selectEl.options[selectEl.selectedIndex] || selectEl.options[0];
            const selVal = selectedOpt ? selectedOpt.value : '';
            const selText = selectedOpt ? selectedOpt.text : 'Select...';
            const selCustomIcon = selectedOpt ? selectedOpt.dataset.icon : null;
            const selIcon = getIconForOption(selText, selVal, selCustomIcon);

            let optionsMarkup = '';
            Array.from(selectEl.options).forEach((opt, idx) => {
                const val = opt.value;
                const txt = opt.text;
                const icon = getIconForOption(txt, val, opt.dataset.icon);
                const isActive = (val === selVal) || (idx === selectEl.selectedIndex);

                optionsMarkup += `
                    <div class="dropdown-option ${isActive ? 'active' : ''}" data-value="${escapeHtml(val)}">
                        <i class="bi ${icon}" style="margin-right: 10px; color: var(--primary);"></i>
                        <span>${escapeHtml(txt)}</span>
                    </div>
                `;
            });

            customDropdown.innerHTML = `
                <div class="dropdown-trigger">
                    <span class="selected-option" data-value="${escapeHtml(selVal)}">
                        <i class="bi ${selIcon}" style="margin-right: 8px; color: var(--primary);"></i>
                        <span>${escapeHtml(selText)}</span>
                    </span>
                    <i class="bi bi-chevron-down dropdown-arrow"></i>
                </div>
                <div class="dropdown-options">
                    ${optionsMarkup}
                </div>
            `;

            initManualCustomDropdown(customDropdown);
        }

        // Hide native select cleanly
        selectEl.style.display = 'none';
        selectEl.parentNode.insertBefore(customDropdown, selectEl.nextSibling);

        renderOptions();

        // Listen for programmatically dispatched change events on the select
        selectEl.addEventListener('change', () => {
            const curVal = selectEl.value;
            const triggerSel = customDropdown.querySelector('.selected-option');
            const opts = customDropdown.querySelectorAll('.dropdown-option');
            let matched = false;

            opts.forEach(opt => {
                if (opt.dataset.value === curVal) {
                    opt.classList.add('active');
                    if (triggerSel) {
                        triggerSel.innerHTML = opt.innerHTML;
                        triggerSel.dataset.value = curVal;
                    }
                    matched = true;
                } else {
                    opt.classList.remove('active');
                }
            });

            if (!matched && selectEl.options[selectEl.selectedIndex]) {
                const opt = selectEl.options[selectEl.selectedIndex];
                const icon = getIconForOption(opt.text, opt.value, opt.dataset.icon);
                if (triggerSel) {
                    triggerSel.innerHTML = `<i class="bi ${icon}" style="margin-right: 8px; color: var(--primary);"></i> <span>${escapeHtml(opt.text)}</span>`;
                    triggerSel.dataset.value = opt.value;
                }
            }
        });

        // Watch for dynamically added / removed options (e.g. project list fetch)
        const observer = new MutationObserver(() => {
            renderOptions();
        });
        observer.observe(selectEl, { childList: true });
    }

    function initAllApexDropdowns() {
        // 1. Initialize hardcoded custom dropdowns
        document.querySelectorAll('.custom-dropdown').forEach(d => {
            initManualCustomDropdown(d);
        });

        // 2. Enhance standard visible <select> elements across all forms
        document.querySelectorAll('select').forEach(sel => {
            if (sel.dataset.noCustom !== 'true') {
                enhanceNativeSelect(sel);
            }
        });
    }

    // Run custom select initialization
    initAllApexDropdowns();
    window.initApexCustomDropdowns = initAllApexDropdowns;

    // Global listener to close dropdowns on outside click
    document.addEventListener('click', () => {
        document.querySelectorAll('.custom-dropdown.open').forEach(d => d.classList.remove('open'));
    });

    // Global listener to close dropdowns on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            document.querySelectorAll('.custom-dropdown.open').forEach(d => d.classList.remove('open'));
        }
    });

    // 3. Mobile Menu Toggle
    const mobileToggle = document.querySelector(".mobile-toggle");
    const navMenu = document.querySelector(".nav-menu");
    
    function updateMobileToggleIcon(isActive) {
        if (mobileToggle) {
            if (isActive) {
                mobileToggle.innerHTML = '<i class="bi bi-x-lg"></i>';
            } else {
                mobileToggle.innerHTML = '<i class="bi bi-list"></i>';
            }
        }
    }

    if (mobileToggle && navMenu) {
        mobileToggle.addEventListener("click", (e) => {
            e.stopPropagation();
            const isActive = navMenu.classList.toggle("active");
            updateMobileToggleIcon(isActive);
        });

        // Close mobile drawer when clicking navigation links
        const navLinks = navMenu.querySelectorAll("a");
        navLinks.forEach(link => {
            link.addEventListener("click", () => {
                navMenu.classList.remove("active");
                updateMobileToggleIcon(false);
            });
        });

        // Close mobile drawer when clicking outside
        document.addEventListener("click", (e) => {
            if (navMenu.classList.contains("active") && !navMenu.contains(e.target) && !mobileToggle.contains(e.target)) {
                navMenu.classList.remove("active");
                updateMobileToggleIcon(false);
            }
        });
    }

    // 3b. Mobile Footer Accordion / Dropdown Toggle
    const footerColumns = document.querySelectorAll('[data-footer-col]');
    footerColumns.forEach(col => {
        const title = col.querySelector('.footer-col-title');
        if (title) {
            title.addEventListener('click', () => {
                if (window.innerWidth <= 768) {
                    const isOpen = col.classList.contains('is-open');
                    footerColumns.forEach(otherCol => {
                        if (otherCol !== col) {
                            otherCol.classList.remove('is-open');
                        }
                    });
                    col.classList.toggle('is-open', !isOpen);
                }
            });
        }
    });

    // 4. Interactive AI Matchmaking Sandbox Simulator
    const simulatorBtn = document.getElementById("simulate-btn");
    const simRole = document.getElementById("sim-role");
    const simDesc = document.getElementById("sim-desc");
    const outputScreen = document.getElementById("sandbox-screen");

    // Simulator Data Store
    const simulationData = {
        "ai-engineer": {
            name: "Alex Thorne",
            title: "Machine Learning Engineer",
            avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&q=80&w=120&h=120",
            match: "99.4%",
            rate: "₹95",
            skills: ["Python", "PyTorch", "OpenAI API", "Data Pipelines"],
            scope: `// PROJECT SCOPE OF WORK & MILESTONES
// PROJECT: AI Chatbot Integration
// FREELANCER: Alex Thorne

1. SYSTEM SETUP (Milestone 1 - 3 Days)
   - Plan database models and API endpoints.
   - Select database vector store for chatbot memory context.

2. BOT LOGIC INTEGRATION (Milestone 2 - 5 Days)
   - Build text parsing and chat history models.
   - Configure chatbot answers using OpenAI models.

3. TESTING & SECURITY (Milestone 3 - 4 Days)
   - Deploy secure backend API endpoints.
   - Test chat responses for data safety and prompt limits.

4. PROJECT APPROVAL
   - ₹1,800.00 Milestone deposits are released upon client review and acceptance of completed work.`
        },
        "fullstack": {
            name: "Sarah Chen",
            title: "Full-Stack Web Developer",
            avatar: "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&q=80&w=120&h=120",
            match: "98.7%",
            rate: "₹80",
            skills: ["React", "Next.js", "Django REST", "PostgreSQL"],
            scope: `// PROJECT SCOPE OF WORK & MILESTONES
// PROJECT: Custom Web Application
// FREELANCER: Sarah Chen

1. DATABASE & USER SIGNUP (Milestone 1 - 4 Days)
   - Build user registration, logins, and profile database tables.
   - Set up secure API routes for client queries.

2. USER DASHBOARD INTERFACE (Milestone 2 - 6 Days)
   - Design clean responsive user interface grids with dark-mode toggle.
   - Connect charts showing monthly site activity.

3. PAYMENT INTEGRATION (Milestone 3 - 4 Days)
   - Integrate credit card processing using Stripe checkout hooks.
   - Test deposits and escrow milestone hold/release systems.

4. FINAL HANDOFF
   - ₹2,240.00 project budget released upon final frontend site approval and deployment checks.`
        },
        "uiux": {
            name: "Liam O'Connor",
            title: "Product & UI/UX Designer",
            avatar: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&q=80&w=120&h=120",
            match: "96.5%",
            rate: "₹75",
            skills: ["Figma", "Wireframing", "Brand Identity", "Responsive Grids"],
            scope: `// PROJECT SCOPE OF WORK & MILESTONES
// PROJECT: Product Rebrand & Design System
// FREELANCER: Liam O'Connor

1. COMPETITOR RESEARCH & MOODBOARDS (Milestone 1 - 3 Days)
   - Study user needs and current industry visual directions.
   - Deliver visual moodboards, branding colors, and typeface choices.

2. WIREFRAMES & USER PLOTS (Milestone 2 - 5 Days)
   - Draw basic layouts for 12 main app page layouts.
   - Create interactive click-through page flows in Figma.

3. FINAL DESIGN HANDOFF (Milestone 3 - 5 Days)
   - Complete final design system with inputs, buttons, and layouts.
   - Export clean image assets and design specs for web developers.

4. ESCROW STIPULATIONS
   - ₹1,500.00 project budget. Milestone 1 released after Figma layout approval, final payment upon asset delivery.`
        }
    };

    if (simulatorBtn) {
        simulatorBtn.addEventListener("click", () => {
            const selectedRole = simRole.value;
            const projectDescription = simDesc.value.trim() || "Create a modern web application with database integration.";
            
            // Clear current screen and show loading
            outputScreen.innerHTML = `
                <div class="sandbox-loader">
                    <div class="spinner"></div>
                    <p style="font-weight: 500;">Searching matching freelancers...</p>
                    <p style="font-size:0.8rem; color:var(--text-muted);" id="sim-status">Analyzing project requirements...</p>
                </div>
            `;

            const statusEl = document.getElementById("sim-status");
            
            // Simulate steps
            setTimeout(() => {
                statusEl.textContent = "Reviewing candidate profiles and availability...";
            }, 800);

            setTimeout(() => {
                statusEl.textContent = "Checking rating history and success rates...";
            }, 1600);

            setTimeout(() => {
                statusEl.textContent = "Organizing project milestones and timeline...";
            }, 2400);

            // Complete simulation and show results (Real Web Application Freelancers from DB)
            setTimeout(() => {
                let realWebProfiles = [];
                const jsonEl = document.getElementById("web-sim-profiles-json");
                if (jsonEl) {
                    try {
                        realWebProfiles = JSON.parse(jsonEl.textContent || "[]");
                    } catch (e) {
                        console.error("Error parsing real web profiles:", e);
                    }
                }

                let profileIndex = parseInt(selectedRole);
                if (isNaN(profileIndex) || profileIndex < 0 || profileIndex >= realWebProfiles.length) {
                    profileIndex = 0;
                }

                const realFl = realWebProfiles[profileIndex] || {
                    name: "Rohit Sharma",
                    title: "Senior Full-Stack Web Application Architect",
                    initials: "RS",
                    skills: ["React.js", "Django", "PostgreSQL", "Web Application Architecture"],
                    rate: "₹95",
                    rating: 4.7,
                    reviews_count: 3,
                    profile_url: "/accounts/profile/rohit_sharma/"
                };

                const scopeText = `// PROJECT SCOPE OF WORK & MILESTONES (WEB APPLICATION)
// PROJECT: ${projectDescription}
// ASSIGNED ARCHITECT: ${realFl.name} (${realFl.title})
// CLIENT ESCROW BUDGET: ${realFl.rate}/hr Milestone Deployment

1. ARCHITECTURAL SETUP & DB SCHEMA (Milestone 1 - 4 Days)
   - Plan normalized relational schemas and data models.
   - Configure RESTful/GraphQL endpoint routes with JWT auth lifecycle.

2. WEB APPLICATION CORE MODULES (Milestone 2 - 7 Days)
   - Build responsive frontend pages and state stores with clean component boundaries.
   - Connect backend business logic and query caching.

3. TESTING, AUTOMATION & SECURITY (Milestone 3 - 4 Days)
   - Implement end-to-end integration test suites and security audit validation.
   - Verify escrow milestones and deploy production staging preview.

4. CLIENT SIGN-OFF & ESCROW RELEASE
   - Funds securely disbursed upon client milestone validation.`;

                outputScreen.innerHTML = `
                    <h5 style="margin-bottom: 12px; font-weight: 600; display:flex; align-items:center; gap:8px;">
                        <i class="bi bi-people-fill" style="color:var(--secondary);"></i> Verified Web Application Match
                    </h5>
                    
                    <div class="matched-freelancer-card" style="display: flex; gap: 16px; align-items: center; background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: var(--radius-sm); padding: 18px;">
                        <div style="width: 58px; height: 58px; border-radius: 50%; background: linear-gradient(135deg, var(--bg-primary), #1a231d); border: 2px solid var(--primary); display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 1.3rem; color: var(--primary); flex-shrink: 0;">
                            ${realFl.initials || realFl.name.substring(0, 2).toUpperCase()}
                        </div>
                        <div class="freelancer-details" style="flex: 1; min-width: 0;">
                            <h4 style="margin: 0 0 4px 0; font-size: 1.05rem; font-weight: 700; color: var(--text-primary);">${realFl.name} <span class="badge badge-primary" style="font-size: 0.65rem; padding: 2px 6px; background: rgba(29, 185, 84, 0.15); color: var(--primary); border: 1px solid rgba(29, 185, 84, 0.3);">VERIFIED WEB DEVELOPER</span></h4>
                            <p style="margin: 0 0 8px 0; font-size: 0.85rem; color: var(--text-secondary);">${realFl.title}</p>
                            <div class="skill-tags" style="display: flex; gap: 6px; flex-wrap: wrap;">
                                ${realFl.skills.map(skill => `<span class="skill-tag" style="font-size: 0.72rem; padding: 2px 8px; background: rgba(255,255,255,0.05); border: 1px solid var(--border-color); border-radius: 4px; color: var(--text-secondary);">${skill}</span>`).join("")}
                            </div>
                        </div>
                        <div class="freelancer-meta" style="text-align: right; flex-shrink: 0;">
                            <div style="color: #f59e0b; font-size: 0.88rem; font-weight: 700; display: flex; align-items: center; justify-content: flex-end; gap: 4px;">
                                <i class="bi bi-star-fill"></i> ${realFl.rating} <span style="color: var(--text-muted); font-size: 0.75rem;">(${realFl.reviews_count || 0})</span>
                            </div>
                            <span class="match-score" style="color: var(--primary); font-weight: 600; font-size: 0.82rem; display: block; margin: 4px 0;">99.2% Match</span>
                            <span class="hourly-rate" style="font-size: 1.15rem; font-weight: 800; color: var(--text-primary);">${realFl.rate}<span>/hr</span></span>
                        </div>
                    </div>
                    
                    <h5 style="margin-top: 20px; margin-bottom: 12px; font-weight: 600; display:flex; align-items:center; gap:8px;">
                        <i class="bi bi-file-earmark-text" style="color:var(--primary);"></i> Web Application Scope & Milestones
                    </h5>
                    
                    <div class="scope-document" id="scope-doc-text" style="font-family: monospace; font-size: 0.82rem; background: #0c0f0d; border: 1px solid var(--border-color); border-radius: var(--radius-sm); padding: 14px; white-space: pre-wrap; color: #a3e635; max-height: 220px; overflow-y: auto;"></div>
                    
                    <div style="margin-top: 16px; display:flex; gap: 10px; justify-content:flex-end; align-items: center;">
                        <a href="${realFl.profile_url}" class="btn btn-secondary btn-sm" style="border: 1px solid var(--border-color); font-weight: 600;"><i class="bi bi-person-circle"></i> View Real Profile</a>
                        <a href="${realFl.profile_url}" class="btn btn-primary btn-sm" style="font-weight: 600;"><i class="bi bi-check-circle-fill"></i> Hire ${realFl.name.split(" ")[0]} Now</a>
                    </div>
                `;

                // Typewriter effect for Scope Document
                const scopeDocText = document.getElementById("scope-doc-text");
                const text = scopeText;
                let index = 0;
                
                function type() {
                    if (index < text.length) {
                        scopeDocText.textContent += text.charAt(index);
                        index++;
                        scopeDocText.scrollTop = scopeDocText.scrollHeight; // Scroll to bottom
                        setTimeout(type, 3); // Fast typing speed
                    }
                }
                type();

            }, 3200);
        });
    }
    // 5. Stats Number Counter Animation
    (function() {
        if (window.__statsCounterInitialized) return;
        
        const statsSection = document.querySelector(".stats");
        if (!statsSection) return;

        const statElements = statsSection.querySelectorAll(".stat-num");
        if (!statElements || statElements.length === 0) return;

        window.__statsCounterInitialized = true;

        const defaultStats = [
            { target: 18, decimals: 0, prefix: "₹", suffix: "M+", final: "₹18M+" },
            { target: 99.4, decimals: 1, prefix: "", suffix: "%", final: "99.4%" },
            { target: 3, decimals: 0, prefix: "< ", suffix: " mins", final: "< 3 mins" },
            { target: 24, decimals: 0, prefix: "", suffix: "/7", final: "24/7" }
        ];

        const items = Array.from(statElements).map((el, i) => {
            const def = defaultStats[i] || {};
            const target = el.dataset.target !== undefined ? parseFloat(el.dataset.target) : (def.target || 0);
            const decimals = el.dataset.decimals !== undefined ? parseInt(el.dataset.decimals, 10) : (def.decimals || 0);
            const prefix = el.dataset.prefix !== undefined ? el.dataset.prefix : (def.prefix || "");
            const suffix = el.dataset.suffix !== undefined ? el.dataset.suffix : (def.suffix || "");
            const final = el.dataset.final || def.final || el.textContent.trim();

            return { el, target, decimals, prefix, suffix, final };
        });

        // Initialize values to 0 before animation
        items.forEach(item => {
            const zeroVal = item.decimals > 0 ? (0).toFixed(item.decimals) : "0";
            item.el.textContent = `${item.prefix}${zeroVal}${item.suffix}`;
        });

        let animated = false;

        function startAnimation() {
            if (animated) return;
            animated = true;

            const duration = 1800; // 1.8 seconds duration
            const startTime = performance.now();

            function easeOutCubic(t) {
                return 1 - Math.pow(1 - t, 3);
            }

            function update(currentTime) {
                const elapsed = currentTime - startTime;
                const progress = Math.min(elapsed / duration, 1);
                const ease = easeOutCubic(progress);

                items.forEach(item => {
                    if (progress >= 1) {
                        item.el.textContent = item.final;
                    } else {
                        const currentVal = item.target * ease;
                        const formatted = item.decimals > 0 
                            ? currentVal.toFixed(item.decimals) 
                            : Math.floor(currentVal);
                        item.el.textContent = `${item.prefix}${formatted}${item.suffix}`;
                    }
                });

                if (progress < 1) {
                    requestAnimationFrame(update);
                }
            }

            requestAnimationFrame(update);
        }

        // Trigger animation when the stats section scrolls into view
        if ("IntersectionObserver" in window) {
            const observer = new IntersectionObserver((entries, obs) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        startAnimation();
                        obs.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.15 });

            observer.observe(statsSection);
        } else {
            startAnimation();
        }
    })();

});

// ==============================================
// APEXLANCER GLOBAL IN-APP TOAST NOTIFICATION SYSTEM
// ==============================================
window.showApexToast = function(message, type = 'info', title = '', duration = 4500) {
    let container = document.getElementById('apex-toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'apex-toast-container';
        container.className = 'apex-toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    const normalizedType = ['success', 'error', 'danger', 'warning', 'info', 'ai'].includes(type) ? type : 'info';
    toast.className = `apex-toast toast-${normalizedType}`;

    let iconHtml = '<i class="bi bi-info-circle-fill"></i>';
    let defaultTitle = 'Apex Notification';

    if (normalizedType === 'success') {
        iconHtml = '<i class="bi bi-check-circle-fill"></i>';
        defaultTitle = 'Success';
    } else if (normalizedType === 'error' || normalizedType === 'danger') {
        iconHtml = '<i class="bi bi-exclamation-triangle-fill"></i>';
        defaultTitle = 'Notice';
    } else if (normalizedType === 'warning') {
        iconHtml = '<i class="bi bi-exclamation-circle-fill"></i>';
        defaultTitle = 'Attention';
    } else if (normalizedType === 'ai' || normalizedType === 'info') {
        iconHtml = '<i class="bi bi-stars"></i>';
        defaultTitle = 'Apex AI';
    }

    const finalTitle = title || defaultTitle;

    toast.innerHTML = `
        <div class="toast-icon">${iconHtml}</div>
        <div class="toast-body">
            <div class="toast-title">${finalTitle}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button type="button" class="toast-close" aria-label="Close">&times;</button>
        <div class="toast-progress" style="animation-duration: ${duration}ms;"></div>
    `;

    container.appendChild(toast);

    // Trigger enter animation
    requestAnimationFrame(() => {
        toast.classList.add('show');
    });

    const closeBtn = toast.querySelector('.toast-close');
    let timer = null;

    function removeToast() {
        if (timer) clearTimeout(timer);
        toast.classList.remove('show');
        toast.classList.add('hide');
        setTimeout(() => {
            if (toast.parentElement) toast.parentElement.removeChild(toast);
        }, 350);
    }

    closeBtn.addEventListener('click', removeToast);
    timer = setTimeout(removeToast, duration);
};

// Aliases
window.showToast = window.showApexToast;
window.apexAlert = window.showApexToast;
