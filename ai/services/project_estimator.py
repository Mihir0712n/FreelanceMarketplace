import math
import re
import json
import logging
from decimal import Decimal, ROUND_HALF_UP

from ai.services.ai_client import GeminiClient

logger = logging.getLogger(__name__)

# ==============================================================================
# Configurable Hourly Rates & Contingency Matrix (in INR)
# ==============================================================================

DEFAULT_HOURLY_RATES = {
    'Blockchain & Smart Contracts': {
        'Simple': Decimal('900.00'),
        'Medium': Decimal('1350.00'),
        'Complex': Decimal('1900.00'),
        'Advanced': Decimal('2600.00')
    },
    'AI & Machine Learning': {
        'Simple': Decimal('850.00'),
        'Medium': Decimal('1300.00'),
        'Complex': Decimal('1800.00'),
        'Advanced': Decimal('2500.00')
    },
    'Web Development': {
        'Simple': Decimal('600.00'),
        'Medium': Decimal('850.00'),
        'Complex': Decimal('1200.00'),
        'Advanced': Decimal('1700.00')
    },
    'Mobile Applications': {
        'Simple': Decimal('650.00'),
        'Medium': Decimal('950.00'),
        'Complex': Decimal('1300.00'),
        'Advanced': Decimal('1800.00')
    },
    'Design & UI/UX': {
        'Simple': Decimal('500.00'),
        'Medium': Decimal('750.00'),
        'Complex': Decimal('1100.00'),
        'Advanced': Decimal('1500.00')
    },
    'Other': {
        'Simple': Decimal('550.00'),
        'Medium': Decimal('800.00'),
        'Complex': Decimal('1150.00'),
        'Advanced': Decimal('1600.00')
    }
}

CONTINGENCY_RATES = {
    'Simple': Decimal('0.10'),    # 10% contingency
    'Medium': Decimal('0.12'),    # 12% contingency
    'Complex': Decimal('0.15'),   # 15% contingency
    'Advanced': Decimal('0.20')   # 20% contingency
}

VALID_CATEGORIES = [
    'Blockchain & Smart Contracts',
    'AI & Machine Learning',
    'Web Development',
    'Mobile Applications',
    'Design & UI/UX',
    'Other'
]

VALID_DURATIONS = [
    'Less than 1 month',
    '1 to 3 months',
    '3 to 6 months',
    'More than 6 months'
]


class ProjectEstimatorService:
    """
    Intelligent dynamic project requirement, complexity, budget, duration,
    and milestone estimation engine for ApexLancer AI.
    """

    @classmethod
    def classify_category(cls, text: str) -> str:
        """
        Infers the project category from client text using word boundaries.
        """
        low = text.lower()
        if re.search(r'\b(blockchain|smart contracts?|solidity|tokens?|crypto|nfts?|web3|dex|dao|dapp)\b', low):
            return 'Blockchain & Smart Contracts'
        if re.search(r'\b(ai|artificial intelligence|machine learning|llm|gpt|rag|vector db|langchain|computer vision|deep learning|nlp|chatbots?|neural|ai-powered)\b', low):
            return 'AI & Machine Learning'
        if re.search(r'\b(mobile|ios|android|flutter|react native|swift|kotlin|mobile apps?)\b', low):
            return 'Mobile Applications'
        if re.search(r'\b(ui/ux|ui|ux|figma|wirefram(?:e|es|ing)|prototypes?|branding|logos?|graphic design)\b', low) and not any(k in low for k in ['develop', 'backend', 'full-stack', 'api', 'django', 'database']):
            return 'Design & UI/UX'
        return 'Web Development'

    @classmethod
    def classify_complexity(cls, text: str, category: str = None) -> str:
        """
        Dynamically classifies project complexity into: Simple, Medium, Complex, or Advanced.
        Aligned with ApexLancer specification tiers:
        - Simple: landing pages, portfolios, static informational sites, small UI changes
        - Medium: CRUD applications, basic dashboards, auth systems, student/employee management systems
        - Complex: e-commerce, multi-user platforms, payment gateways, booking systems, real-time messaging
        - Advanced: AI-powered platforms, blockchain/smart contracts, complex SaaS, multi-tier architectures
        """
        low = text.lower()

        # Direct classification heuristics based on project archetypes
        has_ai_web3 = bool(re.search(r'\b(ai-powered|machine learning|vector|rag|llm|blockchain|smart contracts?|web3|crypto|solidity)\b', low))
        has_ecommerce_payments = bool(re.search(r'\b(e-commerce|ecommerce|shopping cart|payment gateway|stripe|razorpay|paypal|checkout|orders)\b', low))
        has_realtime = bool(re.search(r'\b(websocket|real-time|realtime|push notifications?|file sharing|typing indicators?)\b', low))
        has_management_crud = bool(re.search(r'\b(student management|school management|attendance|crud|grade submission|class roster|portal|directory)\b', low))
        is_simple_site = bool(re.search(r'\b(portfolio|landing page|static website|simple website|personal website|resume)\b', low))

        # Check explicit hints
        if is_simple_site and not (has_ai_web3 or has_ecommerce_payments or has_realtime or has_management_crud):
            return 'Simple'

        # Student management / CRUD systems
        if has_management_crud and not (has_ai_web3 or has_ecommerce_payments):
            return 'Medium'

        # Real-time chat & e-commerce applications
        if (has_ecommerce_payments or has_realtime) and not has_ai_web3:
            return 'Complex'

        # AI-powered platforms & Web3 systems
        if has_ai_web3:
            return 'Advanced'

        # Fallback scoring model
        score = 0
        if re.search(r'\b(advanced|large-scale|large scale|enterprise|multi-tenant)\b', low):
            score += 10
        elif re.search(r'\b(complex|high-complexity|multi-vendor)\b', low):
            score += 7
        elif re.search(r'\b(medium|medium-level|mid-level)\b', low):
            score += 4
        elif re.search(r'\b(simple|basic|minimal|static)\b', low):
            score -= 3

        if re.search(r'\b(auth|login|signin|register|rbac|roles?|sessions?)\b', low):
            score += 2
        if re.search(r'\b(dashboard|admin panel|reporting)\b', low):
            score += 2
        if re.search(r'\b(payment|stripe|billing|checkout)\b', low):
            score += 4
        if re.search(r'\b(real-time|websocket|chat|notification)\b', low):
            score += 4
        if re.search(r'\b(ai|machine learning|vector|recommendation)\b', low):
            score += 6
        if re.search(r'\b(smart contract|solidity|blockchain)\b', low):
            score += 6

        if score <= 3:
            return 'Simple'
        elif score <= 7:
            return 'Medium'
        elif score <= 13:
            return 'Complex'
        else:
            return 'Advanced'

    @classmethod
    def decompose_tasks_and_hours(cls, text: str, category: str, complexity: str) -> tuple[list[dict], int]:
        """
        Decomposes requirements into concrete tasks with estimated development hours.
        Returns: (tasks_list, total_hours)
        """
        low = text.lower()
        tasks = []

        # 1. Architecture & Design Phase
        if complexity == 'Simple':
            tasks.append({'task': 'Wireframing, Visual Design & Typography', 'estimated_hours': 6, 'category': 'Design'})
            tasks.append({'task': 'Responsive Web Layout & Component Development', 'estimated_hours': 10, 'category': 'Frontend'})
        elif complexity == 'Medium':
            tasks.append({'task': 'Database Schema & Relational Modeling', 'estimated_hours': 12, 'category': 'Backend'})
            tasks.append({'task': 'Responsive Dashboard Layout & Component UI', 'estimated_hours': 16, 'category': 'Frontend'})
            tasks.append({'task': 'User Authentication & Role-Based Session Control', 'estimated_hours': 14, 'category': 'Backend'})
        elif complexity == 'Complex':
            tasks.append({'task': 'System Architecture & Database Schema Design', 'estimated_hours': 16, 'category': 'Architecture'})
            tasks.append({'task': 'Interactive UI/UX & Responsive Client Application', 'estimated_hours': 26, 'category': 'Frontend'})
            tasks.append({'task': 'Role-Based Authentication, OAuth & User Profiles', 'estimated_hours': 16, 'category': 'Backend'})
            tasks.append({'task': 'Core REST/GraphQL API & Business Workflow Engine', 'estimated_hours': 30, 'category': 'Backend'})
        else:  # Advanced
            tasks.append({'task': 'Enterprise System Architecture & Scalability Design', 'estimated_hours': 26, 'category': 'Architecture'})
            tasks.append({'task': 'Multi-Tier Database Architecture & Caching Layer', 'estimated_hours': 24, 'category': 'Database'})
            tasks.append({'task': 'High-Performance Frontend SPA / Mobile Application', 'estimated_hours': 40, 'category': 'Frontend'})
            tasks.append({'task': 'Distributed Microservices & Async Task Orchestration', 'estimated_hours': 38, 'category': 'Backend'})

        # 2. Specific Functional Modules
        # E-Commerce
        if any(k in low for k in ['e-commerce', 'ecommerce', 'cart', 'store', 'shop']):
            tasks.append({'task': 'Product Catalog, Variants & Inventory Engine', 'estimated_hours': 24, 'category': 'Backend'})
            tasks.append({'task': 'Shopping Cart & Multi-Step Checkout Flow', 'estimated_hours': 20, 'category': 'Frontend'})

        # Payments / Gateway / Escrow
        if any(k in low for k in ['payment', 'stripe', 'razorpay', 'paypal', 'escrow', 'billing']):
            h = 28 if complexity in ('Complex', 'Advanced') else 16
            tasks.append({'task': 'Payment Gateway Integration & Webhook Reconciliation', 'estimated_hours': h, 'category': 'Payments'})

        # Real-time / WebSockets / Chat
        if any(k in low for k in ['websocket', 'real-time', 'realtime', 'chat', 'messaging']):
            h = 32 if complexity in ('Complex', 'Advanced') else 20
            tasks.append({'task': 'WebSocket Connection Manager, Group Channels & 1-on-1 Messaging', 'estimated_hours': h, 'category': 'Realtime'})

        # File Sharing / Media
        if any(k in low for k in ['file', 'media', 'upload', 's3', 'attachment', 'sharing']):
            tasks.append({'task': 'Cloud Media Upload, Secure S3 Storage & Thumbnail Processing', 'estimated_hours': 16, 'category': 'Storage'})

        # Notifications
        if any(k in low for k in ['notification', 'push', 'sms', 'email', 'alert']):
            tasks.append({'task': 'Push Notification Engine & Presence Status Tracking', 'estimated_hours': 14, 'category': 'Services'})

        # AI / ML
        if any(k in low for k in ['ai', 'machine learning', 'llm', 'rag', 'vector', 'recommendation', 'matching algorithm']):
            h = 44 if complexity == 'Advanced' else 26
            tasks.append({'task': 'AI Matching Engine, Vector Embeddings & Recommendation Pipeline', 'estimated_hours': h, 'category': 'AI/ML'})

        # Blockchain & Smart Contracts
        if any(k in low for k in ['blockchain', 'smart contract', 'solidity', 'web3', 'nft', 'crypto', 'escrow deposit']):
            h = 48 if complexity == 'Advanced' else 28
            tasks.append({'task': 'Smart Contract Escrow, Gas Optimization & Tokenomics', 'estimated_hours': h, 'category': 'Blockchain'})

        # Management / Student / School
        if any(k in low for k in ['student', 'management', 'school', 'attendance', 'grade', 'report card']):
            tasks.append({'task': 'Student Enrollment & Class Roster Management', 'estimated_hours': 14, 'category': 'Backend'})
            tasks.append({'task': 'Attendance Tracking & Gradebook Calculation Engine', 'estimated_hours': 18, 'category': 'Backend'})
            tasks.append({'task': 'Automated Report Card Generation & Data Export', 'estimated_hours': 12, 'category': 'Features'})

        # Dispute / Code Check / Review
        if any(k in low for k in ['dispute', 'code review', 'code check', 'verification']):
            tasks.append({'task': 'Automated Code Verification & Dispute Resolution Portal', 'estimated_hours': 20, 'category': 'Compliance'})

        # 3. Quality Assurance, Security & Deployment
        if complexity == 'Simple':
            tasks.append({'task': 'Cross-Browser Verification, SEO & Production Deployment', 'estimated_hours': 6, 'category': 'QA/DevOps'})
        elif complexity == 'Medium':
            tasks.append({'task': 'Data Validation, Integration Testing & Staging Launch', 'estimated_hours': 14, 'category': 'QA/DevOps'})
        elif complexity == 'Complex':
            tasks.append({'task': 'End-to-End Testing, Security Hardening & CI/CD Pipeline', 'estimated_hours': 20, 'category': 'QA/DevOps'})
        else:
            tasks.append({'task': 'Smart Contract/Security Audits, Load Testing & Cloud Deployment', 'estimated_hours': 32, 'category': 'QA/DevOps'})

        total_hours = sum(t['estimated_hours'] for t in tasks)

        # Enforce realistic bounds per complexity
        bounds = {
            'Simple': (16, 36),
            'Medium': (55, 95),
            'Complex': (120, 200),
            'Advanced': (240, 420)
        }
        min_h, max_h = bounds.get(complexity, (50, 120))
        if total_hours < min_h:
            scale = min_h / total_hours
            for t in tasks:
                t['estimated_hours'] = max(4, round(t['estimated_hours'] * scale))
            total_hours = sum(t['estimated_hours'] for t in tasks)
        elif total_hours > max_h:
            scale = max_h / total_hours
            for t in tasks:
                t['estimated_hours'] = max(4, round(t['estimated_hours'] * scale))
            total_hours = sum(t['estimated_hours'] for t in tasks)

        return tasks, total_hours

    @classmethod
    def calculate_budget(cls, category: str, complexity: str, total_hours: int, prompt_text: str = '') -> dict:
        """
        Calculates Base Development Cost, Contingency, Recommended, Min, and Max Budget in INR.
        Uses Python Decimal for exact financial precision.
        """
        rates_for_category = DEFAULT_HOURLY_RATES.get(category, DEFAULT_HOURLY_RATES['Web Development'])
        hourly_rate = rates_for_category.get(complexity, Decimal('850.00'))

        contingency_rate = CONTINGENCY_RATES.get(complexity, Decimal('0.15'))

        base_cost = (Decimal(str(total_hours)) * hourly_rate).quantize(Decimal('1.00'), rounding=ROUND_HALF_UP)
        contingency_amount = (base_cost * contingency_rate).quantize(Decimal('1.00'), rounding=ROUND_HALF_UP)
        recommended_raw = base_cost + contingency_amount

        # Round recommended budget to a clean number (nearest 50 for Simple, nearest 100 for others)
        round_unit = 50 if complexity == 'Simple' else 100
        rec_rounded = int(math.ceil(float(recommended_raw) / round_unit) * round_unit)
        recommended_budget = Decimal(str(rec_rounded)).quantize(Decimal('1.00'))

        min_budget = (recommended_budget * Decimal('0.85')).quantize(Decimal('1.00'), rounding=ROUND_HALF_UP)
        min_budget = Decimal(str(int(math.floor(float(min_budget) / round_unit) * round_unit))).quantize(Decimal('1.00'))

        max_budget = (recommended_budget * Decimal('1.20')).quantize(Decimal('1.00'), rounding=ROUND_HALF_UP)
        max_budget = Decimal(str(int(math.ceil(float(max_budget) / round_unit) * round_unit))).quantize(Decimal('1.00'))

        explanation = (
            f"Estimated {total_hours} development hours at ₹{hourly_rate:,.0f}/hr base rate "
            f"(₹{base_cost:,.0f}) plus {int(contingency_rate * 100)}% complexity contingency "
            f"(₹{contingency_amount:,.0f}) for {complexity.lower()} project scope."
        )

        return {
            'minimum': int(min_budget),
            'maximum': int(max_budget),
            'recommended': int(recommended_budget),
            'currency': 'INR',
            'hourly_rate': int(hourly_rate),
            'base_cost': int(base_cost),
            'contingency_pct': int(contingency_rate * 100),
            'contingency_amount': int(contingency_amount),
            'explanation': explanation,
            'provisional': False
        }

    @classmethod
    def calculate_duration(cls, total_hours: int, complexity: str) -> dict:
        """
        Calculates project duration in hours, working days, and weeks.
        Maps to standard model dropdown choices:
        ['Less than 1 month', '1 to 3 months', '3 to 6 months', 'More than 6 months'].
        """
        daily_hours = 7
        weekly_hours = 35

        # Buffer for QA, testing, revisions & deployment
        buffers = {
            'Simple': 0.10,
            'Medium': 0.15,
            'Complex': 0.20,
            'Advanced': 0.25
        }
        buffer = buffers.get(complexity, 0.15)
        total_duration_hours = int(math.ceil(total_hours * (1 + buffer)))

        working_days = int(math.ceil(total_duration_hours / daily_hours))
        working_weeks = max(1, int(math.ceil(total_duration_hours / weekly_hours)))

        # Format human-readable text
        if working_days <= 5:
            duration_text = f"{working_days} days"
        elif working_days <= 10:
            duration_text = f"{working_days} days (~2 weeks)"
        elif working_weeks <= 4:
            duration_text = f"{working_weeks} week{'s' if working_weeks > 1 else ''}"
        elif working_weeks <= 8:
            duration_text = f"{working_weeks} weeks (~{round(working_weeks / 4, 1)} months)"
        else:
            months = round(working_weeks / 4.2, 1)
            duration_text = f"{months:g} months ({working_weeks} weeks)"

        # Map to valid dropdown options
        if working_weeks <= 4:
            dropdown_val = 'Less than 1 month'
        elif working_weeks <= 12:
            dropdown_val = '1 to 3 months'
        elif working_weeks <= 24:
            dropdown_val = '3 to 6 months'
        else:
            dropdown_val = 'More than 6 months'

        return {
            'estimated_hours': total_duration_hours,
            'estimated_days': working_days,
            'estimated_weeks': working_weeks,
            'estimated_duration_text': duration_text,
            'duration_dropdown': dropdown_val
        }

    @classmethod
    def generate_dynamic_milestones(cls, tasks: list[dict], total_hours: int, total_budget: int, complexity: str) -> list[dict]:
        """
        Generates project-specific milestones tailored to actual tasks.
        Distributes total budget proportionally based on estimated hours.
        Guarantees that sum(milestone.amount) == total_budget with 100% exactness.
        """
        if complexity == 'Simple':
            target_count = 2
        elif complexity == 'Medium':
            target_count = 3 if len(tasks) <= 4 else 4
        elif complexity == 'Complex':
            target_count = 4 if len(tasks) <= 6 else 5
        else:
            target_count = 5 if len(tasks) <= 7 else 6

        # Group tasks into sequential milestone buckets
        buckets = [[] for _ in range(target_count)]
        total_tasks = len(tasks)
        for i, t in enumerate(tasks):
            bucket_idx = min(target_count - 1, int(i * target_count / total_tasks))
            buckets[bucket_idx].append(t)

        milestones = []
        for idx, bucket in enumerate(buckets, start=1):
            if not bucket:
                continue
            b_hours = sum(t['estimated_hours'] for t in bucket)
            b_task_names = [t['task'] for t in bucket]
            primary_cat = bucket[0].get('category', 'Development')

            if idx == 1:
                title = f"Milestone 1: {bucket[0]['task']}"
                if len(bucket) > 1:
                    title += f" & {bucket[1]['task']}"
            elif idx == len(buckets):
                title = f"Milestone {idx}: Final Integration, QA & Production Deployment"
            else:
                title = f"Milestone {idx}: {bucket[0]['task']}"

            if len(title) > 90:
                title = title[:87] + "..."

            description = f"Implement and verify: {', '.join(b_task_names)}."
            deliverables = b_task_names
            completion_criteria = f"All {primary_cat.lower()} deliverables complete, verified via code review and milestone testing."

            m_days = max(1, int(math.ceil(b_hours / 7)))
            m_duration_str = f"{m_days} day{'s' if m_days > 1 else ''}" if m_days < 7 else f"{max(1, round(m_days / 5))} week{'s' if round(m_days / 5) > 1 else ''}"

            milestones.append({
                'title': title,
                'description': description,
                'estimated_hours': b_hours,
                'estimated_duration': m_duration_str,
                'deliverables': deliverables,
                'completion_criteria': completion_criteria,
                'sequence': idx
            })

        # Distribute budget using Decimal
        budget_dec = Decimal(str(total_budget))
        total_m_hours = Decimal(str(sum(m['estimated_hours'] for m in milestones)))
        running_sum = Decimal('0')

        for i, m in enumerate(milestones):
            if i == len(milestones) - 1:
                m_amount = budget_dec - running_sum
            else:
                ratio = Decimal(str(m['estimated_hours'])) / total_m_hours
                m_amount = (budget_dec * ratio).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
                running_sum += m_amount

            m['amount'] = int(m_amount)

        return milestones

    @classmethod
    def generate_smart_estimation(cls, prompt_input: str) -> dict:
        """
        Deterministic, domain-aware estimation fallback when external AI API is unavailable.
        Analyzes the actual requirements, detects complexity, tasks, hours, rates,
        contingency, duration, and milestones dynamically.
        """
        text = prompt_input.strip()
        category = cls.classify_category(text)
        complexity = cls.classify_complexity(text, category)
        tasks, total_hours = cls.decompose_tasks_and_hours(text, category, complexity)
        budget_data = cls.calculate_budget(category, complexity, total_hours, text)
        duration_data = cls.calculate_duration(total_hours, complexity)
        milestones = cls.generate_dynamic_milestones(tasks, total_hours, budget_data['recommended'], complexity)

        title = cls._build_smart_title(text, category, complexity)
        description = cls._build_smart_description(text, category, complexity, tasks, milestones)
        skills = cls._extract_skills(text, category)

        return {
            'title': title,
            'category': category,
            'complexity': complexity,
            'duration': duration_data['duration_dropdown'],
            'duration_details': duration_data,
            'description': description,
            'skills_required': skills,
            'payment_model': 'Fixed-Price Milestones',
            'budget': budget_data['recommended'],
            'budget_breakdown': budget_data,
            'estimated_tasks': tasks,
            'milestones': milestones,
            'estimation_method': 'deterministic_complexity_model'
        }

    @classmethod
    def _build_smart_title(cls, text: str, category: str, complexity: str) -> str:
        words = text.split()
        if len(words) <= 7 and len(text) >= 10:
            return text.strip().capitalize()
        clean_prompt = re.sub(r'^(i want to build|build a|create a|develop a|need a)\s+', '', text, flags=re.IGNORECASE).strip()
        first_clause = clean_prompt.split('.')[0].split(',')[0].strip()
        if len(first_clause) > 50:
            first_clause = first_clause[:48] + "..."
        return f"{complexity} {category}: {first_clause.capitalize()}"

    @classmethod
    def _build_smart_description(cls, text: str, category: str, complexity: str, tasks: list[dict], milestones: list[dict]) -> str:
        task_bullets = "\n".join(f"- {t['task']} (~{t['estimated_hours']} hrs)" for t in tasks)
        milestone_bullets = "\n".join(f"{idx}. **{m['title']}** (₹{m['amount']:,} - {m['estimated_duration']})\n   {m['description']}" for idx, m in enumerate(milestones, 1))

        return (
            f"### Project Overview & Objectives\n"
            f"We are seeking an experienced developer / team to build: {text.strip()}\n\n"
            f"**Project Complexity Level:** {complexity}\n"
            f"**Domain:** {category}\n\n"
            f"### Scope of Work & Estimated Development Tasks\n"
            f"{task_bullets}\n\n"
            f"### Milestone Deliverables & Escrow Payment Schedule\n"
            f"{milestone_bullets}\n\n"
            f"### Acceptance & Quality Criteria\n"
            f"- Responsive, secure, well-documented source code.\n"
            f"- Code delivered via version-controlled repository with automated verification.\n"
            f"- Milestones released upon client verification of defined completion criteria."
        )

    @classmethod
    def _extract_skills(cls, text: str, category: str) -> str:
        low = text.lower()
        skills = []
        skill_map = {
            'react': 'React', 'vue': 'Vue.js', 'angular': 'Angular', 'next.js': 'Next.js', 'nextjs': 'Next.js',
            'django': 'Django', 'python': 'Python', 'fastapi': 'FastAPI', 'flask': 'Flask',
            'node': 'Node.js', 'express': 'Express', 'typescript': 'TypeScript', 'javascript': 'JavaScript',
            'solidity': 'Solidity', 'hardhat': 'Hardhat', 'ethers': 'Ethers.js', 'web3': 'Web3.js',
            'flutter': 'Flutter', 'react native': 'React Native', 'swift': 'Swift', 'kotlin': 'Kotlin',
            'postgres': 'PostgreSQL', 'postgresql': 'PostgreSQL', 'mysql': 'MySQL', 'mongodb': 'MongoDB',
            'docker': 'Docker', 'aws': 'AWS', 'firebase': 'Firebase', 'tailwind': 'TailwindCSS',
            'stripe': 'Stripe API', 'razorpay': 'Razorpay API', 'webrtc': 'WebRTC', 'websocket': 'WebSockets',
            'figma': 'Figma', 'ui/ux': 'UI/UX Design', 'html': 'HTML5', 'css': 'CSS3'
        }
        for k, v in skill_map.items():
            if k in low and v not in skills:
                skills.append(v)

        if not skills:
            defaults = {
                'Blockchain & Smart Contracts': ['Solidity', 'Hardhat', 'Ethers.js', 'React', 'Smart Contract Auditing'],
                'AI & Machine Learning': ['Python', 'FastAPI', 'PyTorch', 'OpenAI / Gemini API', 'Vector DB'],
                'Web Development': ['React', 'Node.js', 'Python', 'PostgreSQL', 'REST APIs'],
                'Mobile Applications': ['Flutter', 'React Native', 'Firebase', 'REST APIs', 'Mobile UI'],
                'Design & UI/UX': ['Figma', 'UI/UX Prototyping', 'Responsive Design', 'Design Systems'],
                'Other': ['Full-Stack Development', 'REST APIs', 'Database Architecture', 'Git']
            }
            skills = defaults.get(category, defaults['Web Development'])

        return ", ".join(skills[:6])

    @classmethod
    def estimate_with_ai(cls, prompt_input: str, user=None) -> dict:
        """
        Calls Gemini API with an exhaustive instruction prompt demanding:
        - Requirements breakdown
        - Complexity classification (Simple, Medium, Complex, Advanced)
        - Detailed task hours
        - Base cost + contingency formula
        - Distributed milestones matching recommended budget exactly
        """
        system_instruction = (
            "You are an elite Software Architect and Technical Estimation Engineer on ApexLancer.AI.\n"
            "Analyze the client's project requirements in full detail. You MUST calculate a realistic, dynamic, "
            "complexity-based budget, duration, and milestones based on actual work involved.\n\n"
            "ESTIMATION RULES & FORMULAS:\n"
            "1. COMPLEXITY CLASSIFICATION:\n"
            "   - 'Simple': basic landing pages, portfolios, static sites, small UI changes (15-40 hrs, budget ₹8k-₹25k)\n"
            "   - 'Medium': CRUD apps, student/staff portals, basic dashboards, auth systems (40-100 hrs, budget ₹35k-₹75k)\n"
            "   - 'Complex': e-commerce, multi-user platforms, payment gateways, booking systems (100-200 hrs, budget ₹90k-₹220k)\n"
            "   - 'Advanced': AI platforms, real-time WebSockets/WebRTC, blockchain/smart contracts, complex SaaS (220-450+ hrs, budget ₹250k-₹800k+)\n"
            "2. BUDGET FORMULA (in INR):\n"
            "   Base Cost = Total Hours * Hourly Rate (₹600-₹2600 based on complexity & domain)\n"
            "   Recommended Budget = Base Cost + Contingency (10% for Simple, 12% for Medium, 15% for Complex, 20% for Advanced)\n"
            "   DO NOT use fixed 5000 or identical numbers for different projects.\n"
            "3. DURATION:\n"
            "   Calculate from total hours (Weekly Available Hours = 35 hrs/wk). Duration choice must be one of:\n"
            "   'Less than 1 month', '1 to 3 months', '3 to 6 months', 'More than 6 months'\n"
            "4. MILESTONES:\n"
            "   Never use identical phases. Generate 2 to 6 project-specific milestones matching the actual features.\n"
            "   Milestone Budget = Total Budget * (Milestone Hours / Total Hours)\n"
            "   CRITICAL: The sum of all milestone amounts MUST EQUAL the recommended budget.\n\n"
            "Return ONLY valid JSON matching this schema:\n"
            "{\n"
            '  "title": "Clear project title",\n'
            '  "category": "One of: \'Blockchain & Smart Contracts\', \'AI & Machine Learning\', \'Web Development\', \'Mobile Applications\', \'Design & UI/UX\', \'Other\'",\n'
            '  "complexity": "Simple | Medium | Complex | Advanced",\n'
            '  "duration": "One of: \'Less than 1 month\', \'1 to 3 months\', \'3 to 6 months\', \'More than 6 months\'",\n'
            '  "description": "Structured Markdown brief with Overview, Core Features & Technical Requirements.",\n'
            '  "skills_required": "Comma-separated list of 4-6 skills",\n'
            '  "payment_model": "Fixed-Price Milestones",\n'
            '  "budget": 38000,\n'
            '  "budget_breakdown": {\n'
            '    "minimum": 32000,\n'
            '    "maximum": 46000,\n'
            '    "recommended": 38000,\n'
            '    "currency": "INR",\n'
            '    "hourly_rate": 850,\n'
            '    "base_cost": 34000,\n'
            '    "contingency_pct": 12,\n'
            '    "contingency_amount": 4000,\n'
            '    "explanation": "Calculated from estimated development hours and complexity contingency."\n'
            '  },\n'
            '  "duration_details": {\n'
            '    "estimated_hours": 46,\n'
            '    "estimated_days": 7,\n'
            '    "estimated_weeks": 2,\n'
            '    "estimated_duration_text": "2 weeks"\n'
            '  },\n'
            '  "estimated_tasks": [\n'
            '    {"task": "Task name", "estimated_hours": 14}\n'
            '  ],\n'
            '  "milestones": [\n'
            '    {\n'
            '      "title": "Milestone title",\n'
            '      "description": "Milestone description",\n'
            '      "estimated_hours": 14,\n'
            '      "estimated_duration": "4 days",\n'
            '      "amount": 11500,\n'
            '      "deliverables": ["Deliverable 1", "Deliverable 2"],\n'
            '      "completion_criteria": "Acceptance criteria"\n'
            '    }\n'
            '  ]\n'
            "}"
        )

        user_prompt = f"Client Project Requirement:\n{prompt_input.strip()}"

        try:
            parsed = GeminiClient.generate_json(
                prompt=user_prompt,
                system_instruction=system_instruction,
                temperature=0.3,
                max_tokens=2048,
                user=user,
                feature='project_estimation'
            )
            if parsed and isinstance(parsed, dict) and parsed.get('title'):
                parsed['estimation_method'] = 'ai_llm_model'
                return parsed
        except Exception as e:
            logger.warning(f"Gemini estimation API call failed: {e}")

        return None

    @classmethod
    def validate_and_normalize_spec(cls, spec: dict, fallback_prompt: str = '') -> dict:
        """
        Validates AI or fallback output:
        - Ensures Decimal arithmetic: sum(milestones) == recommended budget exactly
        - Ensures positive hours and amounts
        - Validates category and duration dropdowns
        - Enforces complexity categorization
        """
        if not isinstance(spec, dict):
            return cls.generate_smart_estimation(fallback_prompt)

        # 1. Normalize Title & Description
        title = str(spec.get('title', '')).strip()
        if not title:
            title = 'Custom ApexLancer Development Project'

        description = str(spec.get('description', '')).strip()
        if not description:
            description = f"Project specification based on client requirements: {fallback_prompt}"

        # 2. Validate Category
        category = spec.get('category')
        if category not in VALID_CATEGORIES:
            category = cls.classify_category(title + ' ' + description + ' ' + fallback_prompt)

        # 3. Validate Complexity
        complexity = spec.get('complexity')
        if complexity not in ('Simple', 'Medium', 'Complex', 'Advanced'):
            complexity = cls.classify_complexity(title + ' ' + description + ' ' + fallback_prompt, category)

        # 4. Validate Budget
        raw_budget = spec.get('budget')
        try:
            budget_val = int(Decimal(str(raw_budget)))
            if budget_val <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            base_hours = {'Simple': 24, 'Medium': 75, 'Complex': 150, 'Advanced': 290}.get(complexity, 75)
            budget_calc = cls.calculate_budget(category, complexity, base_hours)
            budget_val = budget_calc['recommended']

        budget_dec = Decimal(str(budget_val))

        # Validate budget_breakdown
        breakdown = spec.get('budget_breakdown')
        if not isinstance(breakdown, dict) or not breakdown.get('recommended'):
            base_hours = {'Simple': 24, 'Medium': 75, 'Complex': 150, 'Advanced': 290}.get(complexity, 75)
            breakdown = cls.calculate_budget(category, complexity, base_hours)
            breakdown['recommended'] = budget_val
        else:
            breakdown['recommended'] = budget_val
            breakdown['minimum'] = int(Decimal(str(breakdown.get('minimum', budget_val * 0.85))))
            breakdown['maximum'] = int(Decimal(str(breakdown.get('maximum', budget_val * 1.20))))
            breakdown['currency'] = 'INR'

        # 5. Validate Milestones & Exact Mathematical Sum
        milestones = spec.get('milestones', [])
        if not isinstance(milestones, list) or len(milestones) == 0:
            tasks, total_h = cls.decompose_tasks_and_hours(description, category, complexity)
            milestones = cls.generate_dynamic_milestones(tasks, total_h, budget_val, complexity)
        else:
            cleaned_m = []
            for idx, m in enumerate(milestones, 1):
                if isinstance(m, dict):
                    m_title = str(m.get('title', f"Milestone {idx}")).strip()
                    m_hours = max(4, int(m.get('estimated_hours', 12)))
                    m_desc = str(m.get('description', '')).strip() or m_title
                    m_duration = str(m.get('estimated_duration', f"{max(1, math.ceil(m_hours/7))} days"))
                    deliverables = m.get('deliverables', [m_title])
                    if isinstance(deliverables, str):
                        deliverables = [deliverables]
                    criteria = str(m.get('completion_criteria', 'Delivered to client specification and verified.'))
                    cleaned_m.append({
                        'title': m_title,
                        'description': m_desc,
                        'estimated_hours': m_hours,
                        'estimated_duration': m_duration,
                        'deliverables': deliverables,
                        'completion_criteria': criteria,
                        'amount': m.get('amount', 0),
                        'sequence': idx
                    })
            if not cleaned_m:
                tasks, total_h = cls.decompose_tasks_and_hours(description, category, complexity)
                cleaned_m = cls.generate_dynamic_milestones(tasks, total_h, budget_val, complexity)
            milestones = cleaned_m

        # Enforce exact Decimal distribution so sum(milestone.amount) == budget_val
        total_m_hours = Decimal(str(sum(m['estimated_hours'] for m in milestones)))
        if total_m_hours <= Decimal('0'):
            total_m_hours = Decimal(str(len(milestones) * 10))
            for m in milestones:
                m['estimated_hours'] = 10

        running_sum = Decimal('0')
        for i, m in enumerate(milestones):
            if i == len(milestones) - 1:
                m_amount = budget_dec - running_sum
            else:
                ratio = Decimal(str(m['estimated_hours'])) / total_m_hours
                m_amount = (budget_dec * ratio).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
                running_sum += m_amount
            if m_amount <= Decimal('0'):
                m_amount = Decimal('100')
            m['amount'] = int(m_amount)

        # 6. Validate Duration
        duration_dropdown = spec.get('duration')
        if duration_dropdown not in VALID_DURATIONS:
            total_est_hours = sum(m['estimated_hours'] for m in milestones)
            dur_calc = cls.calculate_duration(total_est_hours, complexity)
            duration_dropdown = dur_calc['duration_dropdown']
            duration_details = dur_calc
        else:
            duration_details = spec.get('duration_details')
            if not isinstance(duration_details, dict):
                total_est_hours = sum(m['estimated_hours'] for m in milestones)
                duration_details = cls.calculate_duration(total_est_hours, complexity)

        # 7. Validate Skills & Payment Model
        skills = str(spec.get('skills_required', '')).strip()
        if not skills:
            skills = cls._extract_skills(description, category)

        payment_model = spec.get('payment_model', 'Fixed-Price Milestones')
        if payment_model not in ('Fixed-Price Milestones', 'Hourly Contract'):
            payment_model = 'Fixed-Price Milestones'

        return {
            'title': title,
            'category': category,
            'complexity': complexity,
            'duration': duration_dropdown,
            'duration_details': duration_details,
            'description': description,
            'skills_required': skills,
            'payment_model': payment_model,
            'budget': budget_val,
            'budget_breakdown': breakdown,
            'estimated_tasks': spec.get('estimated_tasks', []),
            'milestones': milestones,
            'estimation_method': spec.get('estimation_method', 'deterministic_complexity_model')
        }

    @classmethod
    def generate_project_spec(cls, prompt_input: str, user=None) -> dict:
        """
        Public entry point:
        1. Attempts AI generation via Gemini
        2. Falls back to deterministic rule-based complexity estimator if AI is unavailable
        3. Validates and normalizes all fields with exact Decimal arithmetic
        """
        spec = cls.estimate_with_ai(prompt_input, user=user)
        if not spec:
            spec = cls.generate_smart_estimation(prompt_input)

        return cls.validate_and_normalize_spec(spec, fallback_prompt=prompt_input)
