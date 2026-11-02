import re
from ai.services.ai_client import GeminiClient
from ai.services.context_builder import format_freelancer_context, format_project_context
from ai.prompts.interview_prompts import build_interview_questions_prompt, build_interview_feedback_prompt


def is_nonsense_answer(text):
    if not text:
        return True
    cleaned = text.strip()
    if len(cleaned) < 5:
        return True

    # Check if there are any letters
    words = re.findall(r'[a-zA-Z]+', cleaned)
    if not words:
        return True

    # If the text has no vowels and is 4+ letters (e.g. "qdqwdw", "asdfgh")
    vowels = re.findall(r'[aeiouAEIOU]', cleaned)
    if len(vowels) == 0 and len(cleaned) >= 4:
        return True

    # Check ratio of unique characters in the text
    alpha_only = re.sub(r'[^a-zA-Z]', '', cleaned.lower())
    if len(alpha_only) >= 5 and len(set(alpha_only)) <= 3:
        return True

    # Check common keyboard mash patterns (consecutive keys or repeated letters)
    mash_patterns = [
        r'^[asdfghjklqwertyuiopzxcvbnm]{4,}$',
    ]
    # If the words don't look like English or technical terms (e.g., consonant clusters > 5)
    if re.search(r'[bcdfghjklmnpqrstvwxyzBCDFGHJKLMNPQRSTVWXYZ]{5,}', cleaned):
        return True

    return False


def generate_fallback_interview_questions(project):
    skills = [s.strip() for s in (project.skills_required or '').split(',') if s.strip()]
    tech_stack = ", ".join(skills[:3]) if skills else (project.category or "Full Stack")
    title = project.title or "this project"

    q1_answer = (
        f"For {title}, I will establish a layered modular architecture using {tech_stack}. "
        "The backend will maintain clear service layers decoupled from API controllers, with strict repository patterns "
        "for database transactions. For relational persistence, I design normalized schemas with compound indexes on frequently "
        "filtered foreign keys and timestamp ranges, backed by automated database migration rollbacks."
    )
    q2_answer = (
        "I implement stateless token-based authorization (JWT/OAuth2) with short-lived access tokens and secure HttpOnly refresh cookies. "
        "Role-based access control (RBAC) is enforced at both the API middleware layer and granular object permissions in the ORM. "
        "On the client, protected route guards sync with permission context to conditionally render views without exposing unauthorized routes."
    )
    q3_answer = (
        f"To ensure optimal latency for {title}, I utilize Redis for high-frequency cached queries and session state, "
        "coupled with database read-replicas for heavy reporting. On the frontend, I implement optimistic UI updates, lazy-loaded route bundles, "
        "and CDN asset caching with aggressive stale-while-revalidate headers."
    )
    q4_answer = (
        "I structure the delivery into verified escrow milestones with isolated staging environments for client review. "
        "Each milestone includes automated unit and integration test suites (targeting >85% branch coverage), continuous integration builds, "
        "and explicit milestone sign-off criteria before triggering fund disbursement."
    )

    return {
        "project_title": project.title,
        "questions": [
            {
                "id": 1,
                "category": "Technical Architecture",
                "question": f"How will you structure the core application architecture and database schema using {tech_stack}?",
                "why_asked": f"To assess your ability to design a scalable, maintainable codebase suited for {project.title}.",
                "ideal_key_points": ["Layered modular design", "Database indexing & relationships", "Data migration strategy"],
                "sample_strong_answer": q1_answer,
                "ideal_answer": q1_answer
            },
            {
                "id": 2,
                "category": "Security & Access Control",
                "question": "How will you architect role-based access control (RBAC) and secure authentication across client and backend?",
                "why_asked": "To verify that student/admin/client data is strictly protected against unauthorized privilege escalation.",
                "ideal_key_points": ["JWT lifecycle & secure cookies", "Middleware permission gates", "Client route guarding"],
                "sample_strong_answer": q2_answer,
                "ideal_answer": q2_answer
            },
            {
                "id": 3,
                "category": "Performance & Scalability",
                "question": f"What caching and concurrency strategy will you implement to handle high traffic spikes in \"{title}\"?",
                "why_asked": "To ensure the system remains responsive under concurrent user sessions and heavy database read operations.",
                "ideal_key_points": ["Redis query caching", "Asynchronous task queues", "Database query profiling"],
                "sample_strong_answer": q3_answer,
                "ideal_answer": q3_answer
            },
            {
                "id": 4,
                "category": "Milestone & QA Delivery",
                "question": "How do you structure milestone delivery validation, automated testing, and client staging demos?",
                "why_asked": "To evaluate your professional delivery reliability, test coverage, and transparent communication.",
                "ideal_key_points": ["Automated test suites (unit & integration)", "Staging demo deployments", "Escrow verification checklist"],
                "sample_strong_answer": q4_answer,
                "ideal_answer": q4_answer
            }
        ],
        "interview_tips": [
            f"Highlight your direct experience with {tech_stack} in production settings.",
            "Demonstrate how your milestone delivery process keeps the client updated with staging previews."
        ]
    }


class InterviewGeneratorService:
    @staticmethod
    def generate_interview_prep(freelancer, project):
        freelancer_ctx = format_freelancer_context(freelancer)
        project_ctx = format_project_context(project)
        prompt = build_interview_questions_prompt(project_ctx, freelancer_ctx)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.35,
            user=freelancer,
            feature='interview_prep'
        )

        if not result or not isinstance(result, dict) or not result.get('questions'):
            result = generate_fallback_interview_questions(project)
        else:
            # Normalize returned questions to ensure all fields are consistently populated
            for idx, q in enumerate(result.get('questions', [])):
                strong_ans = q.get('sample_strong_answer') or q.get('ideal_answer') or q.get('model_answer')
                if not strong_ans:
                    points = q.get('ideal_key_points') or q.get('key_talking_points') or []
                    if isinstance(points, list) and points:
                        strong_ans = f"In my implementation, I focus on: {'; '.join(points)}. I ensure complete test coverage and clear documentation."
                    else:
                        strong_ans = f"I architect a modular solution adhering to clean design patterns, utilizing {project.category or 'the specified stack'} with robust error handling and automated validation."
                q['sample_strong_answer'] = strong_ans
                q['ideal_answer'] = strong_ans
                if not q.get('why_asked'):
                    q['why_asked'] = f"To evaluate practical technical mastery and production readiness for {project.title}."
                if not q.get('ideal_key_points'):
                    q['ideal_key_points'] = ["Architecture design", "Security & error handling", "Production test coverage"]

        return result

    @staticmethod
    def evaluate_interview_answer(freelancer, project, question_text, answer_text):
        cleaned_answer = (answer_text or '').strip()

        # Immediate detection for gibberish, keyboard mash, or empty input
        if is_nonsense_answer(cleaned_answer):
            return {
                "score": 1,
                "feedback": "The submitted response appears to be keyboard mash or incoherent text and fails to address the question.",
                "strengths": ["No valid technical content identified"],
                "areas_for_improvement": [
                    "Directly address the architectural requirements mentioned in the question.",
                    "Explain specific design patterns, frameworks, and data validation rules.",
                    "Provide concrete details on error handling and security practices."
                ],
                "model_answer": f"A comprehensive response should explain your technical methodology for '{question_text}' including component separation, API contracts, and testing strategies."
            }

        project_ctx = format_project_context(project)
        prompt = build_interview_feedback_prompt(question_text, cleaned_answer, project_ctx)

        result = GeminiClient.generate_json(
            prompt=prompt,
            temperature=0.3,
            user=freelancer,
            feature='interview_feedback'
        )

        if not result or not isinstance(result, dict) or not result.get('feedback'):
            # Fallback evaluation based on substance and length
            word_count = len(cleaned_answer.split())
            if word_count < 15:
                calc_score = 3
                feedback_str = "Brief response that mentions high-level intent but lacks technical specificity and architectural detail."
            elif word_count < 45:
                calc_score = 6
                feedback_str = "Good initial direction addressing the question. Incorporate specific libraries, error boundaries, and performance benchmarks to make it compelling."
            else:
                calc_score = 8
                feedback_str = "Thorough and structured technical answer demonstrating hands-on experience and solid understanding of the domain requirements."

            result = {
                "score": calc_score,
                "feedback": feedback_str,
                "strengths": [
                    "Addresses the primary problem statement",
                    "Mentions relevant stack considerations"
                ],
                "areas_for_improvement": [
                    "Add concrete details on automated test coverage and edge-case handling",
                    "Elaborate on database indexing and transaction safety"
                ],
                "model_answer": f"For '{question_text}', detail your architecture using decoupled modules, explicit API error contracts, and milestone staging verification."
            }
        else:
            # Score normalization: enforce 1-10 integer
            raw_score = result.get('score', 6)
            try:
                score_num = float(raw_score)
                if score_num > 10:
                    score_num = round(score_num / 10)
                final_score = max(1, min(10, int(round(score_num))))
            except (ValueError, TypeError):
                final_score = 6

            # Ironclad safeguard: if feedback or answer indicates nonsense/incoherence/short length
            feedback_lower = (result.get('feedback') or '').lower()
            if any(term in feedback_lower for term in [
                'incoherent', 'gibberish', 'nonsense', 'fails to address', 
                'failed to address', 'does not address', 'irrelevant', 'meaningless'
            ]):
                final_score = min(final_score, 2)

            word_count = len(cleaned_answer.split())
            if word_count < 8:
                final_score = min(final_score, 3)

            if is_nonsense_answer(cleaned_answer):
                final_score = 1

            result['score'] = final_score
            result['strengths'] = result.get('strengths') or ["Clear technical communication"]
            result['areas_for_improvement'] = (
                result.get('areas_for_improvement')
                or result.get('missing_concepts')
                or result.get('weaknesses')
                or ["Include specific error recovery and monitoring details"]
            )
            result['model_answer'] = (
                result.get('model_answer')
                or result.get('stronger_example_answer')
                or result.get('sample_strong_answer')
                or ""
            )

        return result
