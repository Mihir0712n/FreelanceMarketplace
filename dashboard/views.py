from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.utils import timezone
from datetime import datetime
from projects.models import Project
from proposals.models import Proposal
from chat.models import Message, ConnectionRequest
from django.contrib.auth import get_user_model

User = get_user_model()


def home(request):
    import json
    from accounts.models import FreelancerProfile

    # Fetch real verified freelancers from the database for Talent Pool
    real_freelancers = FreelancerProfile.objects.filter(
        user__is_active=True
    ).select_related('user').prefetch_related('skills').order_by('-rating', '-total_earnings')

    # Specifically filter real Web Application Specialists for Interactive Preview
    web_freelancers_qs = real_freelancers.filter(
        Q(title__icontains='web') | 
        Q(title__icontains='full-stack') | 
        Q(title__icontains='frontend') | 
        Q(title__icontains='backend') | 
        Q(skills__name__icontains='react') | 
        Q(skills__name__icontains='django') |
        Q(skills__name__icontains='web')
    ).distinct()

    talent_pool = list(real_freelancers[:8])
    web_freelancers = list(web_freelancers_qs[:6])

    # Build web application freelancers list for interactive simulator
    web_sim_profiles = []
    for fl in web_freelancers:
        skills = [s.name for s in fl.skills.all()[:4]]
        initials = (fl.user.first_name[:1] + fl.user.last_name[:1]).upper() if fl.user.first_name else fl.user.username[:2].upper()
        web_sim_profiles.append({
            'id': fl.user.id,
            'username': fl.user.username,
            'name': fl.user.get_full_name() or fl.user.username,
            'initials': initials,
            'title': fl.title or 'Senior Web Application Developer',
            'rate': f"₹{fl.hourly_rate:.0f}" if fl.hourly_rate else "₹85",
            'rating': float(fl.average_rating) if fl.average_rating > 0 else 5.0,
            'reviews_count': fl.reviews_count,
            'skills': skills or ['React.js', 'Django', 'Web Application Architecture'],
            'city': fl.city or 'Bengaluru',
            'country': fl.country or 'India',
            'profile_url': f"/accounts/profile/{fl.user.username}/"
        })

    context = {
        'talent_pool': talent_pool,
        'web_freelancers': web_freelancers,
        'web_sim_profiles_json': json.dumps(web_sim_profiles),
    }
    return render(request, "home.html", context)


@login_required
def client_dashboard(request):
    if request.user.role != 'client' and not request.user.is_superuser:
        return redirect('freelancer_dashboard')
        
    from accounts.models import ClientProfile
    profile, created = ClientProfile.objects.get_or_create(user=request.user)
    if not profile.onboarding_completed:
        return redirect('client_onboarding')
    
    client_projects = Project.objects.filter(client=request.user).prefetch_related('proposals', 'milestones').order_by('-created_at')
    active_projects_count = client_projects.filter(status__in=['open', 'in_progress']).count()
    total_budget = sum(p.budget for p in client_projects)
    total_proposals = Proposal.objects.filter(project__client=request.user).count()
    recent_proposals = Proposal.objects.filter(project__client=request.user).select_related('project', 'freelancer').order_by('-created_at')[:10]

    # Auto-sync accepted proposals into connections
    accepted_proposal_fl_ids = Proposal.objects.filter(
        project__client=request.user, status='accepted'
    ).values_list('freelancer_id', flat=True)
    for fl_id in accepted_proposal_fl_ids:
        ConnectionRequest.objects.get_or_create(
            client=request.user, freelancer_id=fl_id,
            defaults={'status': 'accepted'}
        )

    # Fetch ONLY accepted connected freelancers for client chat
    accepted_connections = ConnectionRequest.objects.filter(
        client=request.user,
        status='accepted'
    ).select_related('freelancer', 'freelancer__freelancer_profile')

    connected_freelancer_ids = [c.freelancer_id for c in accepted_connections]
    connected_freelancers = User.objects.filter(id__in=connected_freelancer_ids)

    contacts = []
    for contact in connected_freelancers:
        last_msg = Message.objects.filter(
            Q(sender=request.user, recipient=contact) |
            Q(sender=contact, recipient=request.user)
        ).order_by('-timestamp').first()

        if last_msg:
            if last_msg.file:
                from pathlib import Path
                last_msg_text = f"📎 {Path(last_msg.file.name).name}"
            else:
                last_msg_text = last_msg.content
            last_time = last_msg.timestamp.strftime("%I:%M %p")
            last_ts = last_msg.timestamp
        else:
            last_msg_text = "Connection accepted. Start chatting!"
            last_time = ""
            last_ts = timezone.make_aware(datetime(1970, 1, 1))

        initials = (contact.first_name[:1] + contact.last_name[:1]).upper() if (contact.first_name or contact.last_name) else contact.username[:2].upper()
        if not initials:
            initials = "??"

        contacts.append({
            'user': contact,
            'last_message': last_msg_text,
            'last_time': last_time,
            'last_timestamp': last_ts,
            'initials': initials
        })

    # Sort contacts by last message timestamp (newest first)
    contacts.sort(key=lambda x: x['last_timestamp'], reverse=True)

    from accounts.models import FreelancerProfile
    freelancer_profiles = list(FreelancerProfile.objects.select_related('user').prefetch_related('skills').all())

    # Map connection statuses for Find Talent UI
    connection_map = {
        req.freelancer_id: req.status
        for req in ConnectionRequest.objects.filter(client=request.user)
    }
    for fl in freelancer_profiles:
        fl.connection_status = connection_map.get(fl.user_id, 'none')

    context = {
        'client_projects': client_projects,
        'active_projects_count': active_projects_count,
        'total_budget': total_budget,
        'total_proposals': total_proposals,
        'recent_proposals': recent_proposals,
        'contacts': contacts,
        'freelancer_profiles': freelancer_profiles,
        'client_profile': profile,
    }
    return render(request, "dashboard/client_dashboard.html", context)


@login_required
def freelancer_dashboard(request):
    if request.user.role != 'freelancer' and not request.user.is_superuser:
        return redirect('client_dashboard')
    
    from accounts.models import FreelancerProfile
    freelancer_profile, created = FreelancerProfile.objects.get_or_create(user=request.user)
    if not freelancer_profile.onboarding_completed:
        return redirect('freelancer_onboarding')
    
    open_projects = Project.objects.filter(status='open').select_related('client').prefetch_related('proposals').order_by('-created_at')
    freelancer_proposals = Proposal.objects.filter(freelancer=request.user).select_related('project').order_by('-created_at')
    submitted_proposals_count = freelancer_proposals.count()
    active_contracts_count = Proposal.objects.filter(freelancer=request.user, status='accepted').count()
    bid_project_ids = list(freelancer_proposals.values_list('project_id', flat=True))

    # Auto-sync accepted proposals into connections
    accepted_proposal_client_ids = Proposal.objects.filter(
        freelancer=request.user, status='accepted'
    ).values_list('project__client_id', flat=True)
    for cl_id in accepted_proposal_client_ids:
        ConnectionRequest.objects.get_or_create(
            client_id=cl_id, freelancer=request.user,
            defaults={'status': 'accepted'}
        )

    # Incoming connection requests for freelancer
    incoming_connections = ConnectionRequest.objects.filter(
        freelancer=request.user
    ).select_related('client', 'client__client_profile').order_by('-created_at')
    
    pending_connections = incoming_connections.filter(status='pending')
    pending_connections_count = pending_connections.count()

    # Fetch ONLY accepted connected clients for freelancer chat
    accepted_client_ids = incoming_connections.filter(status='accepted').values_list('client_id', flat=True)
    connected_clients = User.objects.filter(id__in=accepted_client_ids)

    contacts = []
    for contact in connected_clients:
        last_msg = Message.objects.filter(
            Q(sender=request.user, recipient=contact) |
            Q(sender=contact, recipient=request.user)
        ).order_by('-timestamp').first()

        if last_msg:
            if last_msg.file:
                from pathlib import Path
                last_msg_text = f"📎 {Path(last_msg.file.name).name}"
            else:
                last_msg_text = last_msg.content
            last_time = last_msg.timestamp.strftime("%I:%M %p")
            last_ts = last_msg.timestamp
        else:
            last_msg_text = "Connection accepted. Start chatting!"
            last_time = ""
            last_ts = timezone.make_aware(datetime(1970, 1, 1))

        initials = (contact.first_name[:1] + contact.last_name[:1]).upper() if (contact.first_name or contact.last_name) else contact.username[:2].upper()
        if not initials:
            initials = "??"

        contacts.append({
            'user': contact,
            'last_message': last_msg_text,
            'last_time': last_time,
            'last_timestamp': last_ts,
            'initials': initials
        })

    # Sort contacts by last message timestamp (newest first)
    contacts.sort(key=lambda x: x['last_timestamp'], reverse=True)

    from ai.services.project_matching import ProjectMatchingService
    from ai.services.dashboard_insights import DashboardInsightsService

    # Calculate AI Match score for each open project
    projects_list = list(open_projects)
    matches_map = ProjectMatchingService.match_projects_batch(request.user, projects_list)

    for p in projects_list:
        p.ai_match = matches_map.get(p.id, {
            'match_percentage': 80,
            'matched_skills': p.skills_list[:2],
            'missing_skills': [],
            'reason': 'Good match based on your experience.'
        })

    # Recommended projects sorted by match percentage
    recommended_projects = sorted(
        projects_list,
        key=lambda x: getattr(x, 'ai_match', {}).get('match_percentage', 0),
        reverse=True
    )

    ai_insights = DashboardInsightsService.get_freelancer_insights(request.user)

    context = {
        'open_projects': projects_list,
        'recommended_projects': recommended_projects,
        'ai_insights': ai_insights,
        'freelancer_proposals': freelancer_proposals,
        'submitted_proposals_count': submitted_proposals_count,
        'active_contracts_count': active_contracts_count,
        'bid_project_ids': bid_project_ids,
        'contacts': contacts,
        'incoming_connections': incoming_connections,
        'pending_connections': pending_connections,
        'pending_connections_count': pending_connections_count,
        'freelancer_profile': freelancer_profile,
    }
    return render(request, "dashboard/freelancer_dashboard.html", context)


def privacy_policy(request):
    return render(request, "privacy_policy.html")


def terms_and_services(request):
    return render(request, "terms_and_services.html")


def redirect_post_project(request):
    return redirect('/dashboard/client/?tab=post-project')
