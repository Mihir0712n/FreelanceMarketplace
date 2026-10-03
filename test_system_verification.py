import json
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client, TestCase
from django.contrib.auth import get_user_model
from projects.models import Project
from chat.models import ConnectionRequest, are_users_connected, Message
from accounts.models import FreelancerProfile, ClientProfile

User = get_user_model()

def run_tests():
    print("=== STARTING APEXLANCER FULL SYSTEM VERIFICATION ===")
    
    # 1. Setup Test Users & Profiles
    client_user, _ = User.objects.get_or_create(
        username='test_client_user',
        defaults={'email': 'client@test.com', 'role': 'client', 'first_name': 'Alice', 'last_name': 'Client'}
    )
    client_user.set_password('password123')
    client_user.save()
    ClientProfile.objects.get_or_create(user=client_user, defaults={'company_name': 'Test Corp'})
    
    freelancer_user, _ = User.objects.get_or_create(
        username='test_freelancer_user',
        defaults={'email': 'freelancer@test.com', 'role': 'freelancer', 'first_name': 'Bob', 'last_name': 'Dev'}
    )
    freelancer_user.set_password('password123')
    freelancer_user.save()
    
    f_profile, _ = FreelancerProfile.objects.get_or_create(user=freelancer_user, defaults={'hourly_rate': 65, 'title': 'Full Stack Engineer'})
    
    # Setup test project
    project, _ = Project.objects.get_or_create(
        title='AI Marketplace Development',
        client=client_user,
        defaults={
            'description': 'Build a modern freelancing platform using Django and React with AI features.',
            'budget': 3500.00,
            'duration': '3 weeks',
            'skills_required': 'Python, Django, React, AI',
            'status': 'open'
        }
    )
    
    c = Client()
    
    # Clean up previous connection requests between test users
    ConnectionRequest.objects.filter(client=client_user, freelancer=freelancer_user).delete()
    
    # -------------------------------------------------------------
    # TEST 1: Suggest Bid & Timeline with AI
    # -------------------------------------------------------------
    print("\n[Test 1] AI Pricing / Bid & Timeline Suggestion...")
    c.login(username='test_freelancer_user', password='password123')
    res = c.get(f'/api/ai/pricing/estimate/?project_id={project.id}')
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.content}"
    data = res.json()
    assert data.get('success') is True, f"Response unsuccessful: {data}"
    assert 'suggested_bid' in data or 'estimated_price' in data, f"Missing bid in response: {data}"
    print("[PASS] AI Bid & Timeline suggestion returned valid data successfully.")
    
    # -------------------------------------------------------------
    # TEST 2: Draft Proposal with AI
    # -------------------------------------------------------------
    print("\n[Test 2] AI Proposal Draft Generation...")
    res = c.post(
        '/api/ai/proposals/generate/',
        data=json.dumps({'project_id': project.id, 'tone': 'confident'}),
        content_type='application/json'
    )
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.content}"
    data = res.json()
    assert data.get('success') is True, f"Response unsuccessful: {data}"
    draft_pitch = data.get('proposal', {}).get('pitch', '')
    assert len(draft_pitch) > 20, f"Pitch too short or empty: {draft_pitch}"
    print(f"[PASS] AI Draft Proposal generated successfully ({len(draft_pitch)} chars).")
    
    # -------------------------------------------------------------
    # TEST 3: Enhance / Improve Proposal
    # -------------------------------------------------------------
    print("\n[Test 3] AI Proposal Enhance...")
    res = c.post(
        '/api/ai/proposals/improve/',
        data=json.dumps({'project_id': project.id, 'draft_text': draft_pitch, 'mode': 'improve'}),
        content_type='application/json'
    )
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.content}"
    data = res.json()
    assert data.get('success') is True, f"Enhance failed: {data}"
    improved_pitch = data.get('improved_pitch', '')
    assert len(improved_pitch) > 20, "Improved pitch is empty"
    print("[PASS] Proposal enhanced successfully.")
    
    # Test empty text validation returns friendly error
    res_empty = c.post(
        '/api/ai/proposals/improve/',
        data=json.dumps({'project_id': project.id, 'draft_text': '', 'mode': 'improve'}),
        content_type='application/json'
    )
    assert res_empty.status_code == 400
    err_text = (res_empty.json().get('error') or res_empty.json().get('message') or '').lower()
    assert "write or generate a proposal" in err_text or "write or generate a draft" in err_text
    print("[PASS] Empty proposal text properly rejected with user-friendly message.")
    
    # -------------------------------------------------------------
    # TEST 4: Shorten Proposal
    # -------------------------------------------------------------
    print("\n[Test 4] AI Proposal Shorten...")
    res = c.post(
        '/api/ai/proposals/improve/',
        data=json.dumps({'project_id': project.id, 'draft_text': improved_pitch, 'mode': 'shorten'}),
        content_type='application/json'
    )
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.content}"
    data = res.json()
    assert data.get('success') is True, f"Shorten failed: {data}"
    shortened_pitch = data.get('improved_pitch', '')
    assert len(shortened_pitch) > 10, "Shortened pitch empty"
    print(f"[PASS] Proposal shortened successfully ({len(shortened_pitch)} chars).")
    
    # -------------------------------------------------------------
    # TEST 5: Professional Tone Improvement
    # -------------------------------------------------------------
    print("\n[Test 5] AI Proposal Professional Mode...")
    res = c.post(
        '/api/ai/proposals/improve/',
        data=json.dumps({'project_id': project.id, 'draft_text': shortened_pitch, 'mode': 'professional'}),
        content_type='application/json'
    )
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.content}"
    data = res.json()
    assert data.get('success') is True, f"Professional refine failed: {data}"
    print("[PASS] Proposal professional tone applied successfully.")
    
    # -------------------------------------------------------------
    # TEST 6: Message Security (Before Connection)
    # -------------------------------------------------------------
    print("\n[Test 6] Chat Security - Unconnected Users Blocked...")
    assert not are_users_connected(client_user, freelancer_user), "Users should not be connected yet"
    c.login(username='test_client_user', password='password123')
    res = c.get(f'/chat/api/messages/{freelancer_user.id}/')
    assert res.status_code == 403, f"Expected 403 Forbidden for unconnected user, got {res.status_code}"
    print("[PASS] Unconnected users correctly forbidden from accessing chat history (403).")
    
    # -------------------------------------------------------------
    # TEST 7: Send Connection Request (Client -> Freelancer)
    # -------------------------------------------------------------
    print("\n[Test 7] Send Connection Request...")
    res = c.post(
        '/chat/api/connect/',
        data=json.dumps({'freelancer_id': freelancer_user.id}),
        content_type='application/json'
    )
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.content}"
    data = res.json()
    assert data.get('connection_status') == 'pending', f"Unexpected connection_status: {data}"
    req_id = data.get('request_id')
    assert req_id is not None
    print(f"[PASS] Connection request sent (Request ID: {req_id}, Status: pending).")
    
    # Check status endpoint
    res = c.get(f'/chat/api/connections/status/{freelancer_user.username}/')
    assert res.status_code == 200
    assert res.json().get('connection_status') == 'pending'
    print("[PASS] Connection status endpoint returns 'pending'.")
    
    # -------------------------------------------------------------
    # TEST 8: Prevent Duplicate Connection Requests
    # -------------------------------------------------------------
    print("\n[Test 8] Prevent Duplicate Connection Requests...")
    res_dup = c.post(
        '/chat/api/connect/',
        data=json.dumps({'freelancer_id': freelancer_user.id}),
        content_type='application/json'
    )
    assert res_dup.status_code == 200
    assert res_dup.json().get('status') == 'warning' or "already pending" in res_dup.json().get('message', '').lower()
    print("[PASS] Duplicate pending request properly handled.")
    
    # -------------------------------------------------------------
    # TEST 9: Freelancer Incoming Connection Requests
    # -------------------------------------------------------------
    print("\n[Test 9] Freelancer Sees Pending Requests...")
    c.login(username='test_freelancer_user', password='password123')
    res = c.get('/chat/api/connections/pending/')
    assert res.status_code == 200
    pending_list = res.json().get('pending_requests', [])
    assert len(pending_list) == 1
    assert pending_list[0]['id'] == req_id
    assert pending_list[0]['client']['username'] == 'test_client_user'
    print(f"[PASS] Freelancer received pending request from {pending_list[0]['client']['name']}.")
    
    # -------------------------------------------------------------
    # TEST 10: Accept Connection Request
    # -------------------------------------------------------------
    print("\n[Test 10] Freelancer Accepts Connection Request...")
    res = c.post(f'/chat/api/connections/{req_id}/accept/')
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.content}"
    data = res.json()
    assert data.get('connection_status') == 'accepted'
    assert are_users_connected(client_user, freelancer_user) is True
    print("[PASS] Connection accepted. Both users are now connected.")
    
    # -------------------------------------------------------------
    # TEST 11: Chat Access (After Connection Accepted)
    # -------------------------------------------------------------
    print("\n[Test 11] Chat Allowed for Connected Users...")
    res = c.get(f'/chat/api/messages/{client_user.id}/')
    assert res.status_code == 200, f"Expected 200 for connected chat history, got {res.status_code}"
    print("[PASS] Chat history accessible for connected users.")
    
    # -------------------------------------------------------------
    # TEST 12: Decline Flow & Reconnect (Connect Again)
    # -------------------------------------------------------------
    print("\n[Test 12] Decline and Reconnect Flow...")
    # Clean up and test decline
    ConnectionRequest.objects.filter(client=client_user, freelancer=freelancer_user).delete()
    c.login(username='test_client_user', password='password123')
    res = c.post('/chat/api/connect/', data=json.dumps({'freelancer_id': freelancer_user.id}), content_type='application/json')
    req2_id = res.json()['request_id']
    
    c.login(username='test_freelancer_user', password='password123')
    res_dec = c.post(f'/chat/api/connections/{req2_id}/decline/')
    assert res_dec.status_code == 200
    assert res_dec.json().get('connection_status') == 'declined'
    assert not are_users_connected(client_user, freelancer_user)
    print("[PASS] Connection declined successfully.")
    
    # Reconnect (Connect Again)
    c.login(username='test_client_user', password='password123')
    res_status = c.get(f'/chat/api/connections/status/{freelancer_user.username}/')
    assert res_status.json().get('connection_status') == 'declined'
    
    res_reconnect = c.post('/chat/api/connect/', data=json.dumps({'freelancer_id': freelancer_user.id}), content_type='application/json')
    assert res_reconnect.status_code == 200
    assert res_reconnect.json().get('connection_status') == 'pending'
    print("[PASS] Reconnect ('Connect Again') works after decline.")
    
    # Cleanup test data
    ConnectionRequest.objects.filter(client=client_user, freelancer=freelancer_user).delete()
    project.delete()
    f_profile.delete()
    client_user.delete()
    freelancer_user.delete()
    
    print("\n=======================================================")
    print("[SUCCESS] ALL 12 TEST SCENARIOS PASSED WITH ZERO ERRORS!")
    print("=======================================================")

if __name__ == '__main__':
    run_tests()
