import io
import json
import os
import re
import logging
import requests
from datetime import datetime

from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required

# ReportLab imports
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from ai.services.project_estimator import ProjectEstimatorService

logger = logging.getLogger(__name__)

GEMINI_MODELS = [
    'gemini-2.5-flash',
    'gemini-2.0-flash',
    'gemini-1.5-flash',
    'gemini-1.5-pro',
    'gemini-flash-latest',
    'gemini-flash-lite-latest',
    'gemma-4-31b-it',
]

def get_system_prompt(user_role='client', username='User'):
    if user_role == 'client':
        role_instructions = (
            "You are assisting a CLIENT on ApexLancer. "
            "Help them write high-converting project descriptions, structure milestone budgets, define technical requirements, "
            "and evaluate freelancer proposals effectively."
        )
    elif user_role == 'freelancer':
        role_instructions = (
            "You are assisting a FREELANCER on ApexLancer. "
            "Help them draft winning proposal pitches, highlight their technical strengths, suggest realistic timelines and rates, "
            "and stand out to hiring clients."
        )
    else:
        role_instructions = "You are assisting a user on ApexLancer Freelance Marketplace."

    return (
        "You are Apex AI, the intelligent pair-programming and freelance marketplace assistant for ApexLancer.\n"
        f"The current logged-in user is @{username} (Role: {user_role.upper()}).\n\n"
        f"{role_instructions}\n\n"
        "Guidelines:\n"
        "1. Be concise, highly professional, encouraging, and actionable.\n"
        "2. Format answers with clean markdown (bullet points, bold text, code blocks if writing tech specs).\n"
        "3. Provide ready-to-use snippets when the user asks for project scopes, milestones, or proposal pitches.\n"
        "4. Emphasize ApexLancer's safe escrow milestone contracts when discussing payments.\n"
    )

def extract_json_spec(raw_text):
    """
    Resilient JSON parser that extracts project specification from any LLM response format.
    """
    if not raw_text:
        return None

    cleaned = raw_text.strip()
    # Strip markdown code blocks
    cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'```\s*$', '', cleaned, flags=re.MULTILINE).strip()

    # Direct parse attempt
    try:
        data = json.loads(cleaned, strict=False)
        if isinstance(data, dict) and (data.get('title') or data.get('description')):
            return data
    except Exception:
        pass

    # Extract matching outermost { ... }
    match = re.search(r'(\{[\s\S]*\})', cleaned)
    if match:
        json_str = match.group(1)
        # Remove trailing commas before closing braces/brackets
        json_str = re.sub(r',\s*([\}\]])', r'\1', json_str)
        try:
            data = json.loads(json_str, strict=False)
            if isinstance(data, dict):
                return data
        except Exception:
            pass

    # Regex based extraction fallback
    spec = {}
    title_m = re.search(r'"title"\s*:\s*"([^"]+)"', raw_text)
    if title_m: spec['title'] = title_m.group(1)

    cat_m = re.search(r'"category"\s*:\s*"([^"]+)"', raw_text)
    if cat_m: spec['category'] = cat_m.group(1)

    dur_m = re.search(r'"duration"\s*:\s*"([^"]+)"', raw_text)
    if dur_m: spec['duration'] = dur_m.group(1)

    skills_m = re.search(r'"skills_required"\s*:\s*"([^"]+)"', raw_text)
    if skills_m: spec['skills_required'] = skills_m.group(1)

    pay_m = re.search(r'"payment_model"\s*:\s*"([^"]+)"', raw_text)
    if pay_m: spec['payment_model'] = pay_m.group(1)

    budget_m = re.search(r'"budget"\s*:\s*([0-9\.]+)', raw_text)
    if budget_m:
        try:
            spec['budget'] = float(budget_m.group(1))
        except ValueError:
            pass

    desc_m = re.search(r'"description"\s*:\s*"([\s\S]*?)"\s*,\s*"(?:skills|payment|budget|milestones)', raw_text)
    if desc_m:
        raw_desc = desc_m.group(1)
        spec['description'] = raw_desc.replace('\\n', '\n').replace('\\"', '"')

    # Milestones regex extraction
    ms_m = re.search(r'"milestones"\s*:\s*(\[[\s\S]*?\])', raw_text)
    if ms_m:
        try:
            ms_json = re.sub(r',\s*\]', ']', ms_m.group(1))
            spec['milestones'] = json.loads(ms_json, strict=False)
        except Exception:
            pass

    if spec.get('title') or spec.get('description'):
        return spec

    return None

def generate_smart_fallback_spec(prompt_input):
    """
    Intelligent dynamic rule-based fallback project architect using ProjectEstimatorService.
    Calculates realistic complexity, budget, duration, and tailored milestones.
    """
    return ProjectEstimatorService.generate_smart_estimation(prompt_input)

@login_required
@require_POST
def chat_api(request):
    """
    Handles user chat messages to Gemini AI Assistant.
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    user_message = data.get('message', '').strip()
    history = data.get('history', [])
    context = data.get('context', '')

    if not user_message:
        return JsonResponse({'status': 'error', 'message': 'Message cannot be empty.'}, status=400)

    api_key = getattr(settings, 'GEMINI_API_KEY', '') or os.getenv('GEMINI_API_KEY', '')

    user = request.user
    role = getattr(user, 'role', 'client')
    username = user.username or 'User'
    system_prompt = get_system_prompt(user_role=role, username=username)

    if context:
        system_prompt += f"\n\nCurrent Dashboard Context: {context}\n"

    # Build Gemini contents payload with history
    contents = []

    for turn in history[-6:]:
        turn_role = turn.get('role', 'user')
        turn_text = turn.get('content', '').strip()
        if turn_text:
            contents.append({
                'role': 'user' if turn_role == 'user' else 'model',
                'parts': [{'text': turn_text}]
            })

    # Add current user message
    contents.append({
        'role': 'user',
        'parts': [{'text': f"{user_message}"}]
    })

    payload = {
        'system_instruction': {
            'parts': [{'text': system_prompt}]
        },
        'contents': contents,
        'generationConfig': {
            'temperature': 0.7,
            'maxOutputTokens': 1024,
        }
    }

    ai_reply = None
    last_error = None

    if api_key:
        for model_name in GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            try:
                resp = requests.post(url, json=payload, timeout=18)
                if resp.status_code == 200:
                    result = resp.json()
                    candidates = result.get('candidates', [])
                    if candidates:
                        parts = candidates[0].get('content', {}).get('parts', [])
                        if parts and 'text' in parts[0]:
                            ai_reply = parts[0]['text'].strip()
                            break
                else:
                    last_error = resp.text
            except Exception as e:
                last_error = str(e)
                continue

    if ai_reply:
        return JsonResponse({
            'status': 'success',
            'reply': ai_reply,
            'user_role': role
        })
    else:
        # Graceful fallback response
        fallback_reply = (
            f"Hello @{username}! I received your query. "
            "I'm ready to help you draft your project specs, organize milestone budgets, and review top freelancer bids on ApexLancer. "
            "Feel free to ask for specific requirements, rate suggestions, or technical stack advice!"
        )
        return JsonResponse({
            'status': 'success',
            'reply': fallback_reply,
            'user_role': role
        })


@login_required
@require_POST
def generate_project_spec_api(request):
    """
    Takes client's rough idea and generates an intelligent, dynamic,
    complexity-based project specification, duration, budget, and milestones.
    """
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST

    prompt_input = data.get('prompt', '').strip()
    if not prompt_input:
        return JsonResponse({'status': 'error', 'message': 'Please enter a rough project idea or brief description.'}, status=400)

    try:
        spec = ProjectEstimatorService.generate_project_spec(prompt_input, user=request.user)
        return JsonResponse({
            'status': 'success',
            'spec': spec
        })
    except Exception as e:
        logger.exception("Error in generate_project_spec_api: %s", e)
        fallback = ProjectEstimatorService.generate_smart_estimation(prompt_input)
        spec = ProjectEstimatorService.validate_and_normalize_spec(fallback, fallback_prompt=prompt_input)
        return JsonResponse({
            'status': 'success',
            'spec': spec
        })


@login_required
def export_project_pdf(request):
    """
    Generates and exports a project specification as a PDF file using ReportLab.
    Accepts GET or POST with project fields, including complexity and budget breakdown.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = request.POST
    else:
        data = request.GET

    title = data.get('title') or 'ApexLancer Project Specification'
    category = data.get('category') or 'Web Development'
    complexity = data.get('complexity') or 'Medium'
    duration = data.get('duration') or '1 to 3 months'
    description = data.get('description') or 'No description provided.'
    skills_required = data.get('skills_required') or 'General Software Development'
    payment_model = data.get('payment_model') or 'Fixed-Price Milestones'
    budget = data.get('budget') or '0'
    budget_breakdown = data.get('budget_breakdown') or {}
    if isinstance(budget_breakdown, str):
        try:
            budget_breakdown = json.loads(budget_breakdown)
        except Exception:
            budget_breakdown = {}

    milestones = data.get('milestones', [])
    if isinstance(milestones, str):
        try:
            milestones = json.loads(milestones)
        except Exception:
            milestones = []

    client_name = request.user.username if request.user.is_authenticated else 'ApexLancer Client'

    # Build PDF buffer
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # Custom styles
    brand_title_style = ParagraphStyle(
        'BrandTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0f172a')
    )

    brand_subtitle_style = ParagraphStyle(
        'BrandSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#10b981')
    )

    section_heading_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=6,
        spaceBefore=14
    )

    body_text_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#334155')
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.white
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#1e293b')
    )

    table_cell_muted = ParagraphStyle(
        'TableCellMuted',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor('#64748b')
    )

    elements = []

    # 1. Header Banner
    header_table_data = [
        [
            Paragraph("<b>APEXLANCER</b>", brand_title_style),
            Paragraph("<b>AI PROJECT SPECIFICATION &amp; BRIEF</b><br/><font color='#64748b'>Intelligent Dynamic Estimation Model</font>", brand_subtitle_style)
        ]
    ]
    header_table = Table(header_table_data, colWidths=[200, 332])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN', (1,0), (1,0), 'RIGHT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(header_table)
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#10b981'), spaceAfter=14))

    # 2. Project Title & Overview
    elements.append(Paragraph(f"<b>{title}</b>", brand_title_style))
    elements.append(Spacer(1, 10))

    # 3. Key Project Metadata Table
    try:
        formatted_budget = f"₹{float(budget):,.2f} INR"
    except Exception:
        formatted_budget = f"₹{budget} INR"

    now_str = datetime.now().strftime("%B %d, %Y")

    # Complexity color indicator
    complexity_color = '#0284c7'
    if complexity == 'Simple':
        complexity_color = '#10b981'
    elif complexity == 'Medium':
        complexity_color = '#3b82f6'
    elif complexity == 'Complex':
        complexity_color = '#f59e0b'
    elif complexity == 'Advanced':
        complexity_color = '#8b5cf6'

    meta_data = [
        [
            Paragraph("<b>Client / Posted By:</b>", table_cell_style),
            Paragraph(f"@{client_name}", table_cell_style),
            Paragraph("<b>Target Category:</b>", table_cell_style),
            Paragraph(str(category), table_cell_style)
        ],
        [
            Paragraph("<b>Project Complexity:</b>", table_cell_style),
            Paragraph(f"<b><font color='{complexity_color}'>{complexity}</font></b>", table_cell_style),
            Paragraph("<b>Payment Model:</b>", table_cell_style),
            Paragraph(str(payment_model), table_cell_style)
        ],
        [
            Paragraph("<b>Estimated Duration:</b>", table_cell_style),
            Paragraph(str(duration), table_cell_style),
            Paragraph("<b>Total Escrow Budget:</b>", table_cell_style),
            Paragraph(f"<b><font color='#059669'>{formatted_budget}</font></b>", table_cell_style)
        ],
        [
            Paragraph("<b>Required Skills:</b>", table_cell_style),
            Paragraph(str(skills_required), table_cell_style),
            Paragraph("<b>Date Generated:</b>", table_cell_style),
            Paragraph(now_str, table_cell_style)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[120, 146, 120, 146])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 10))

    # 4. Budget Estimation Breakdown Box (if available)
    if budget_breakdown and isinstance(budget_breakdown, dict) and budget_breakdown.get('hourly_rate'):
        hr_rate = budget_breakdown.get('hourly_rate', 0)
        base_cost = budget_breakdown.get('base_cost', 0)
        cont_pct = budget_breakdown.get('contingency_pct', 0)
        cont_amt = budget_breakdown.get('contingency_amount', 0)
        min_b = budget_breakdown.get('minimum', 0)
        max_b = budget_breakdown.get('maximum', 0)
        explanation = budget_breakdown.get('explanation', 'Calculated dynamically based on architectural requirements and complexity.')

        breakdown_rows = [
            [
                Paragraph("<b>Hourly Rate</b>", table_cell_muted),
                Paragraph("<b>Base Cost</b>", table_cell_muted),
                Paragraph("<b>Contingency Buffer</b>", table_cell_muted),
                Paragraph("<b>Budget Range</b>", table_cell_muted)
            ],
            [
                Paragraph(f"₹{hr_rate:,.0f}/hr", table_cell_style),
                Paragraph(f"₹{base_cost:,.0f}", table_cell_style),
                Paragraph(f"{cont_pct}% (₹{cont_amt:,.0f})", table_cell_style),
                Paragraph(f"₹{min_b:,.0f} - ₹{max_b:,.0f}", table_cell_style)
            ],
            [
                Paragraph(f"<b>Estimation Note:</b> {explanation}", table_cell_muted),
                '', '', ''
            ]
        ]
        breakdown_table = Table(breakdown_rows, colWidths=[133, 133, 133, 133])
        breakdown_table.setStyle(TableStyle([
            ('SPAN', (0,2), (3,2)),
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1f5f9')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        elements.append(breakdown_table)
        elements.append(Spacer(1, 10))

    # 5. Detailed Project Description
    elements.append(Paragraph("<b>1. Detailed Scope &amp; Technical Requirements</b>", section_heading_style))
    
    desc_paragraphs = str(description).split('\n')
    for p in desc_paragraphs:
        p_clean = p.strip()
        if p_clean:
            p_formatted = p_clean.replace('**', '<b>', 1)
            while '**' in p_formatted:
                p_formatted = p_formatted.replace('**', '</b>', 1).replace('**', '<b>', 1)
            elements.append(Paragraph(p_formatted, body_text_style))
            elements.append(Spacer(1, 3))

    elements.append(Spacer(1, 8))

    # 6. Milestone Breakdown Table
    elements.append(Paragraph("<b>2. Suggested Milestone Deliverables &amp; Escrow Plan</b>", section_heading_style))

    if milestones and len(milestones) > 0:
        milestone_rows = [
            [
                Paragraph("<b>Milestone &amp; Scope</b>", table_header_style),
                Paragraph("<b>Est. Duration</b>", table_header_style),
                Paragraph("<b>Escrow Amount (₹)</b>", table_header_style),
                Paragraph("<b>Verification</b>", table_header_style)
            ]
        ]
        for idx, m in enumerate(milestones, start=1):
            m_title = m.get('title') if isinstance(m, dict) else str(m)
            m_amount = m.get('amount', 0) if isinstance(m, dict) else 0
            m_duration = m.get('estimated_duration', '') if isinstance(m, dict) else ''
            m_hours = m.get('estimated_hours', '') if isinstance(m, dict) else ''
            duration_str = m_duration or (f"{m_hours} hrs" if m_hours else "-")

            deliverables = m.get('deliverables', []) if isinstance(m, dict) else []
            deliv_text = ""
            if deliverables and isinstance(deliverables, list):
                deliv_text = f"<br/><font color='#64748b'>• {', '.join(str(d) for d in deliverables[:3])}</font>"

            try:
                m_amount_str = f"₹{float(m_amount):,.2f}"
            except Exception:
                m_amount_str = f"₹{m_amount}"

            milestone_rows.append([
                Paragraph(f"<b>Milestone {idx}:</b> {m_title}{deliv_text}", table_cell_style),
                Paragraph(duration_str, table_cell_style),
                Paragraph(m_amount_str, table_cell_style),
                Paragraph("Pre-Funded Escrow", table_cell_style)
            ])

        m_table = Table(milestone_rows, colWidths=[250, 95, 95, 92])
        m_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        elements.append(m_table)
    else:
        elements.append(Paragraph("<i>Single-phase delivery or custom milestone schedule to be finalized upon contract agreement.</i>", body_text_style))

    elements.append(Spacer(1, 16))

    # 7. Terms & Escrow Assurance Footer
    footer_box = [
        [
            Paragraph(
                "<b>ApexLancer Escrow Guarantee:</b> All contract milestones are secured via smart contract escrow. "
                "Funds are only released to freelancers upon client code review and automated CI validation.",
                ParagraphStyle('FooterNotice', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=11, textColor=colors.HexColor('#64748b'))
            )
        ]
    ]
    f_table = Table(footer_box, colWidths=[532])
    f_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1f5f9')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    elements.append(KeepTogether([f_table]))

    doc.build(elements)

    pdf_value = buffer.getvalue()
    buffer.close()

    filename = f"ApexLancer_Project_Spec_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    response = HttpResponse(pdf_value, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
