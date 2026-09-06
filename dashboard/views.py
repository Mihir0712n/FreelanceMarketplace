from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.utils import timezone
from datetime import datetime
from projects.models import Project
from proposals.models import Proposal
from chat.models import Message
from django.contrib.auth import get_user_model

User = get_user_model()

# Create your views here.
def home(request):
    return render(request, "home.html")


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

    # Fetch real contacts (freelancers) for client
    freelancers = User.objects.filter(role='freelancer')
    contacts = []
    for contact in freelancers:
        last_msg = Message.objects.filter(
            Q(sender=request.user, recipient=contact) |
            Q(sender=contact, recipient=request.user)
        ).order_by('-timestamp').first()

        contacts.append({
            'user': contact,
            'last_message': last_msg.content if last_msg else "No messages yet. Start chatting!",
            'last_time': last_msg.timestamp.strftime("%I:%M %p") if last_msg else "",
            'last_timestamp': last_msg.timestamp if last_msg else timezone.make_aware(datetime(1970, 1, 1)),
            'initials': (contact.first_name[:1] + contact.last_name[:1]).upper() or contact.username[:2].upper()
        })

    # Sort contacts by last message timestamp (newest first)
    contacts.sort(key=lambda x: x['last_timestamp'], reverse=True)

    from accounts.models import FreelancerProfile
    freelancer_profiles = FreelancerProfile.objects.select_related('user').prefetch_related('skills').all()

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

    # Fetch real contacts (clients) for freelancer
    clients = User.objects.filter(role='client')
    contacts = []
    for contact in clients:
        last_msg = Message.objects.filter(
            Q(sender=request.user, recipient=contact) |
            Q(sender=contact, recipient=request.user)
        ).order_by('-timestamp').first()

        contacts.append({
            'user': contact,
            'last_message': last_msg.content if last_msg else "No messages yet. Start chatting!",
            'last_time': last_msg.timestamp.strftime("%I:%M %p") if last_msg else "",
            'last_timestamp': last_msg.timestamp if last_msg else timezone.make_aware(datetime(1970, 1, 1)),
            'initials': (contact.first_name[:1] + contact.last_name[:1]).upper() or contact.username[:2].upper()
        })

    # Sort contacts by last message timestamp (newest first)
    contacts.sort(key=lambda x: x['last_timestamp'], reverse=True)

    context = {
        'open_projects': open_projects,
        'freelancer_proposals': freelancer_proposals,
        'submitted_proposals_count': submitted_proposals_count,
        'active_contracts_count': active_contracts_count,
        'bid_project_ids': bid_project_ids,
        'contacts': contacts,
        'freelancer_profile': freelancer_profile,
    }
    return render(request, "dashboard/freelancer_dashboard.html", context)


def privacy_policy(request):
    return render(request, "privacy_policy.html")


def terms_and_services(request):
    return render(request, "terms_and_services.html")