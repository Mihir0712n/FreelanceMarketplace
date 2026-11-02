def build_interview_questions_prompt(project_context, freelancer_context):
    return (
        "You are an Elite Technical Hiring Manager and Technical Interviewer on ApexLancer.AI.\n"
        "Generate a targeted mock interview preparation set of 4 questions for the freelancer regarding this specific project.\n\n"
        f"PROJECT DETAILS:\n{project_context}\n\n"
        f"FREELANCER PROFILE:\n{freelancer_context}\n\n"
        "GENERATE 4 CATEGORIES OF QUESTIONS tailored specifically to the project's exact requirements, tech stack, and scope:\n"
        "1. Technical Architecture & System Design (specific to the project's framework, database, and backend/frontend stack).\n"
        "2. Project-Specific Scenario & Edge Cases (handling concurrency, state management, security, or data pipelines required by this project).\n"
        "3. Integration, APIs & Security (auth, RBAC, third-party APIs, performance optimization).\n"
        "4. Client Alignment, Milestones & Delivery Execution (escrow milestone deliverables, staging demos, code quality).\n\n"
        "CRITICAL INSTRUCTIONS FOR ANSWERS:\n"
        "- Each question MUST have a unique, highly detailed, technically accurate, project-specific model answer in 'sample_strong_answer'.\n"
        "- NEVER output generic filler like 'Emphasize past experience, clean architecture, automated testing'.\n"
        "- The 'sample_strong_answer' MUST directly answer the technical question with concrete tools, code patterns, database structures, or architectural workflows matching this specific project.\n"
        "- Provide a distinct 'why_asked' explaining why the client specifically tests this for this project.\n"
        "- Provide 'ideal_key_points': list of 3-4 key technical bullet points the candidate should hit.\n\n"
        "Return ONLY valid JSON format with this schema:\n"
        "{\n"
        '  "project_title": "Project Title",\n'
        '  "questions": [\n'
        '    {\n'
        '      "id": 1,\n'
        '      "category": "Technical Architecture",\n'
        '      "question": "Specific question tailored to the project tech stack?",\n'
        '      "why_asked": "Specific reason the client asks this for this project",\n'
        '      "ideal_key_points": ["Key concept 1", "Key concept 2", "Key concept 3"],\n'
        '      "sample_strong_answer": "In-depth, direct, technically sound answer demonstrating mastery."\n'
        '    }\n'
        '  ],\n'
        '  "interview_tips": ["Project-specific interview tip 1", "Project-specific interview tip 2"]\n'
        "}"
    )


def build_interview_feedback_prompt(question_text, freelancer_answer, project_context):
    return (
        "You are an expert Technical Interview Coach on ApexLancer.AI.\n"
        "Evaluate the freelancer's answer to this technical/project interview question.\n\n"
        f"QUESTION:\n{question_text}\n\n"
        f"FREELANCER'S ANSWER:\n{freelancer_answer}\n\n"
        f"PROJECT CONTEXT:\n{project_context}\n\n"
        "STRICT SCORING GUIDELINES (Integer scale from 1 to 10):\n"
        "- 1/10: Gibberish, keyboard mash (e.g. 'qdqwdw', 'asdf'), empty, completely irrelevant, placeholder, or non-technical nonsense.\n"
        "- 2-3/10: Highly incomplete, superficial, or fundamentally inaccurate answer with zero technical depth.\n"
        "- 4-5/10: Vague or generic answer mentioning basic keywords but missing architectural flow, reasoning, or project context.\n"
        "- 6-7/10: Decent technical answer covering the main concepts, but missing edge cases, security, or concrete implementation details.\n"
        "- 8-9/10: Strong, articulate, technically sound answer directly solving the question with solid production practices.\n"
        "- 10/10: Exceptional, comprehensive, production-grade architectural breakdown covering scalability, security, and trade-offs.\n\n"
        "CRITICAL RULES:\n"
        "- If the answer is gibberish, spam, or nonsense, the score MUST be 1. Do NOT award generous scores to gibberish.\n"
        "- The 'score' field MUST be an integer between 1 and 10 (e.g. 1, 2, 7, 9).\n"
        "- Provide 'strengths': array of genuine positive points (if gibberish or incorrect, return ['No valid technical content identified']).\n"
        "- Provide 'areas_for_improvement': array of specific technical improvements, missing concepts, or architectural gaps.\n"
        "- Provide 'model_answer': a high-scoring, thorough, perfect sample answer that directly and expertly answers the question for this project.\n\n"
        "Return ONLY valid JSON format:\n"
        "{\n"
        '  "score": 1,\n'
        '  "feedback": "Concise assessment of the freelancer\'s response.",\n'
        '  "strengths": ["Clear communication of database schema"],\n'
        '  "areas_for_improvement": ["Address RBAC permission matrix", "Include JWT token lifecycle"],\n'
        '  "model_answer": "Complete, comprehensive, high-scoring model answer that thoroughly answers the question with technical depth."\n'
        "}"
    )

