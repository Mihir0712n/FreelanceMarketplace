from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

# Create your views here.
def home(request):
    if request.user.is_authenticated:
        if request.user.role == 'client':
            return redirect('client_dashboard')
        elif request.user.role == 'freelancer':
            return redirect('freelancer_dashboard')
        else:
            # Fallback for admin users without role
            return redirect('client_dashboard')
    return render(request, "home.html")


from projects.models import Project
from proposals.models import Proposal


@login_required
def client_dashboard(request):
    if request.user.role != 'client' and not request.user.is_superuser:
        return redirect('freelancer_dashboard')
    
    client_projects = Project.objects.filter(client=request.user).prefetch_related('proposals', 'milestones').order_by('-created_at')
    active_projects_count = client_projects.filter(status__in=['open', 'in_progress']).count()
    total_budget = sum(p.budget for p in client_projects)
    total_proposals = Proposal.objects.filter(project__client=request.user).count()
    recent_proposals = Proposal.objects.filter(project__client=request.user).select_related('project', 'freelancer').order_by('-created_at')[:10]

    context = {
        'client_projects': client_projects,
        'active_projects_count': active_projects_count,
        'total_budget': total_budget,
        'total_proposals': total_proposals,
        'recent_proposals': recent_proposals,
    }
    return render(request, "dashboard/client_dashboard.html", context)


@login_required
def freelancer_dashboard(request):
    if request.user.role != 'freelancer' and not request.user.is_superuser:
        return redirect('client_dashboard')
    
    open_projects = Project.objects.filter(status='open').select_related('client').prefetch_related('proposals').order_by('-created_at')
    freelancer_proposals = Proposal.objects.filter(freelancer=request.user).select_related('project').order_by('-created_at')
    submitted_proposals_count = freelancer_proposals.count()
    active_contracts_count = Proposal.objects.filter(freelancer=request.user, status='accepted').count()
    bid_project_ids = list(freelancer_proposals.values_list('project_id', flat=True))

    context = {
        'open_projects': open_projects,
        'freelancer_proposals': freelancer_proposals,
        'submitted_proposals_count': submitted_proposals_count,
        'active_contracts_count': active_contracts_count,
        'bid_project_ids': bid_project_ids,
    }
    return render(request, "dashboard/freelancer_dashboard.html", context)


def privacy_policy(request):
    return render(request, "privacy_policy.html")


def terms_and_services(request):
    return render(request, "terms_and_services.html")