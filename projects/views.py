import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
from .models import Project, ProjectMilestone


@login_required
def create_project(request):
    if request.method == 'GET':
        return redirect('/dashboard/client/?tab=post-project')

    if request.user.role != 'client' and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Only clients can post projects.'}, status=403)

    # Support JSON payload or Form data
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON data.'}, status=400)
    else:
        data = request.POST

    title = data.get('title', '').strip()
    category = data.get('category', 'Web Development').strip()
    duration = data.get('duration', '1 to 3 months').strip()
    description = data.get('description', '').strip()
    skills_required = data.get('skills_required', '').strip()
    payment_model = data.get('payment_model', 'Fixed-Price Milestones').strip()
    budget_raw = data.get('budget', '0')

    if not title:
        return JsonResponse({'status': 'error', 'message': 'Project title is required.'}, status=400)
    if not description:
        return JsonResponse({'status': 'error', 'message': 'Project description is required.'}, status=400)

    try:
        budget = float(budget_raw)
    except (ValueError, TypeError):
        budget = 0.0

    project = Project.objects.create(
        client=request.user,
        title=title,
        category=category,
        duration=duration,
        description=description,
        skills_required=skills_required,
        payment_model=payment_model,
        budget=budget,
        status='open'
    )

    # Process milestones if provided
    milestones_data = data.get('milestones', [])
    if isinstance(milestones_data, list):
        for m in milestones_data:
            m_title = m.get('title', '').strip() if isinstance(m, dict) else ''
            m_amount_raw = m.get('amount', 0) if isinstance(m, dict) else 0
            if m_title:
                try:
                    m_amount = float(m_amount_raw)
                except (ValueError, TypeError):
                    m_amount = 0.0
                ProjectMilestone.objects.create(
                    project=project,
                    title=m_title,
                    amount=m_amount
                )

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json' or 'application/json' in request.headers.get('Accept', ''):
        return JsonResponse({
            'status': 'success',
            'message': 'Project posted successfully!',
            'project': {
                'id': project.id,
                'title': project.title,
                'category': project.category,
                'duration': project.duration,
                'description': project.description,
                'skills_required': project.skills_required,
                'skills_list': project.skills_list,
                'payment_model': project.payment_model,
                'budget': float(project.budget),
                'status': project.status,
                'status_display': project.get_status_display(),
                'proposals_count': 0,
                'created_at': project.created_at.strftime('%b %d, %Y'),
                'client_name': project.client.get_full_name() or project.client.username,
            }
        })

    return redirect('client_dashboard')


@login_required
@require_GET
def get_projects_api(request):
    """API endpoint to get open projects for freelancers to browse."""
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()

    projects = Project.objects.filter(status='open')

    if query:
        projects = projects.filter(title__icontains=query) | projects.filter(description__icontains=query) | projects.filter(skills_required__icontains=query)
        projects = projects.distinct()

    if category and category != 'All Fields' and category != 'All':
        projects = projects.filter(category__icontains=category)

    # Check which projects current freelancer has already bid on
    user_bid_project_ids = set()
    if request.user.role == 'freelancer' or request.user.is_superuser:
        user_bid_project_ids = set(request.user.proposals.values_list('project_id', flat=True))

    data = []
    for p in projects:
        data.append({
            'id': p.id,
            'title': p.title,
            'category': p.category,
            'duration': p.duration,
            'description': p.description,
            'skills_list': p.skills_list,
            'payment_model': p.payment_model,
            'budget': float(p.budget),
            'proposals_count': p.proposals.count(),
            'created_at': p.created_at.strftime('%b %d, %Y'),
            'client_username': p.client.username,
            'has_bid': p.id in user_bid_project_ids
        })

    return JsonResponse({'status': 'success', 'projects': data})


@login_required
@require_GET
def get_project_proposals(request, project_id):
    """Client view to see proposals/bids for their project."""
    project = get_object_or_404(Project, id=project_id)
    if project.client != request.user and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Access denied.'}, status=403)

    proposals = project.proposals.select_related('freelancer').all()
    data = []
    for prop in proposals:
        data.append({
            'id': prop.id,
            'freelancer_username': prop.freelancer.username,
            'freelancer_email': prop.freelancer.email,
            'bid_amount': float(prop.bid_amount),
            'estimated_timeline': prop.estimated_timeline,
            'pitch': prop.pitch,
            'status': prop.status,
            'status_display': prop.get_status_display(),
            'created_at': prop.created_at.strftime('%b %d, %Y'),
        })

    return JsonResponse({'status': 'success', 'project_title': project.title, 'proposals': data})


@login_required
@require_POST
def complete_project(request, project_id):
    """Mark a project as completed by either the assigned freelancer or the client."""
    project = get_object_or_404(Project, id=project_id)

    # Check permission: client of the project, or freelancer with an accepted proposal, or superuser
    is_client = (project.client == request.user)
    is_freelancer = project.proposals.filter(freelancer=request.user, status='accepted').exists()

    if not is_client and not is_freelancer and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'You do not have permission to mark this project as completed.'}, status=403)

    project.status = 'completed'
    project.save()

    return JsonResponse({
        'status': 'success',
        'message': f'Project "{project.title}" has been successfully marked as Completed!',
        'project_id': project.id,
        'project_status': project.status,
        'status_display': project.get_status_display()
    })


@login_required
@require_POST
def submit_project_review(request, project_id):
    """
    Client submits a 1-5 star rating and review for the freelancer on a completed project.
    Strictly enforces:
    - User must be the client of the project.
    - Project must be completed.
    - Valid accepted freelancer must exist.
    - No duplicate reviews for the same project by this client.
    - Rating must be between 1 and 5.
    - Description/comment must be provided.
    """
    project = get_object_or_404(Project, id=project_id)

    # 1. Permission check
    if project.client != request.user and not request.user.is_superuser:
        return JsonResponse({'status': 'error', 'message': 'Only the project client can submit a review.'}, status=403)

    # 2. Project completion check
    if project.status != 'completed':
        return JsonResponse({'status': 'error', 'message': 'Reviews can only be submitted after the project is completed.'}, status=400)

    # 3. Locate assigned freelancer from accepted proposal
    accepted_prop = project.proposals.filter(status='accepted').first()
    if not accepted_prop:
        return JsonResponse({'status': 'error', 'message': 'No accepted freelancer found for this project.'}, status=400)

    freelancer = accepted_prop.freelancer

    # 4. Check for duplicate review
    from accounts.models import Review
    if Review.objects.filter(project=project, client=request.user).exists():
        return JsonResponse({'status': 'error', 'message': 'You have already submitted a review for this project.'}, status=400)

    # 5. Parse data
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON format.'}, status=400)
    else:
        data = request.POST

    try:
        rating = int(data.get('rating', 0))
        if rating < 1 or rating > 5:
            return JsonResponse({'status': 'error', 'message': 'Rating must be between 1 and 5 stars.'}, status=400)
    except (ValueError, TypeError):
        return JsonResponse({'status': 'error', 'message': 'Invalid rating value.'}, status=400)

    comment = data.get('comment', '').strip()
    if not comment:
        return JsonResponse({'status': 'error', 'message': 'Please provide a review description.'}, status=400)

    # 6. Create review
    review = Review.objects.create(
        project=project,
        client=request.user,
        freelancer=freelancer,
        rating=rating,
        comment=comment
    )

    # Update freelancer profile rating
    profile = getattr(freelancer, 'freelancer_profile', None)
    if profile:
        profile.update_rating()

    return JsonResponse({
        'status': 'success',
        'message': f'Thank you! Your {rating}-star review for {freelancer.get_full_name() or freelancer.username} has been submitted.',
        'review': {
            'id': review.id,
            'rating': review.rating,
            'comment': review.comment,
            'client_name': request.user.get_full_name() or request.user.username,
            'project_title': project.title,
            'created_at': review.created_at.strftime('%b %d, %Y'),
            'freelancer_avg_rating': profile.average_rating if profile else rating,
            'freelancer_reviews_count': profile.reviews_count if profile else 1
        }
    })


