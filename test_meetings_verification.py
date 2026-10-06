import os
import json
import django
from datetime import date, time, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client, TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from projects.models import Project
from proposals.models import Proposal
from chat.models import ConnectionRequest, Message
from accounts.models import ClientProfile, FreelancerProfile
from meetings.models import Meeting

User = get_user_model()

def run_tests():
    print("=== STARTING APEXLANCER VIDEO MEETINGS SYSTEM VERIFICATION ===")

    # 1. Setup Test Users
    client_user, _ = User.objects.get_or_create(
        username='mtg_test_client',
        defaults={'email': 'client_mtg@test.com', 'role': 'client', 'first_name': 'Sarah', 'last_name': 'Connor'}
    )
    client_user.set_password('password123')
    client_user.save()
    ClientProfile.objects.get_or_create(user=client_user, defaults={'company_name': 'Cyberdyne Systems'})

    freelancer_user, _ = User.objects.get_or_create(
        username='mtg_test_freelancer',
        defaults={'email': 'freelancer_mtg@test.com', 'role': 'freelancer', 'first_name': 'John', 'last_name': 'Connor'}
    )
    freelancer_user.set_password('password123')
    freelancer_user.save()
    FreelancerProfile.objects.get_or_create(user=freelancer_user, defaults={'title': 'Full Stack WebRTC Dev', 'hourly_rate': 85})

    random_user, _ = User.objects.get_or_create(
        username='mtg_random_user',
        defaults={'email': 'random@test.com', 'role': 'client'}
    )
    random_user.set_password('password123')
    random_user.save()

    # 2. Setup Project & Proposal
    project, _ = Project.objects.get_or_create(
        title='Internal WebRTC Video Conferencing',
        client=client_user,
        defaults={
            'description': 'Implement peer-to-peer WebRTC video room inside chat.',
            'budget': 2500.00,
            'duration': '2 weeks',
            'status': 'in_progress'
        }
    )

    proposal, _ = Proposal.objects.get_or_create(
        project=project,
        freelancer=freelancer_user,
        defaults={
            'bid_amount': 2500.00,
            'pitch': 'Expert in WebSockets and WebRTC audio/video.',
            'status': 'accepted'
        }
    )

    # Ensure connected
    ConnectionRequest.objects.get_or_create(
        client=client_user,
        freelancer=freelancer_user,
        defaults={'status': 'accepted'}
    )

    c = Client()

    # -------------------------------------------------------------
    # TEST 1: Fetch Shared Projects for Contact
    # -------------------------------------------------------------
    print("\n[Test 1] Fetch Shared Projects API...")
    c.login(username='mtg_test_client', password='password123')
    res = c.get(f'/meetings/api/projects-for-contact/?contact_id={freelancer_user.id}')
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.content}"
    data = res.json()
    assert data.get('status') == 'success'
    proj_ids = [p['id'] for p in data.get('projects', [])]
    assert project.id in proj_ids, f"Project {project.id} not found in {proj_ids}"
    print(f"[PASS] Successfully fetched shared projects ({len(data['projects'])} projects found).")

    # -------------------------------------------------------------
    # TEST 2: Meeting Creation Validation (Missing Fields)
    # -------------------------------------------------------------
    print("\n[Test 2] Meeting Creation Validation (Empty Title)...")
    res_bad = c.post(
        '/meetings/create/',
        data=json.dumps({
            'project_id': project.id,
            'recipient_id': freelancer_user.id,
            'title': '',
            'date': str(date.today()),
            'time': '16:00',
            'duration': 30
        }),
        content_type='application/json'
    )
    assert res_bad.status_code == 400
    assert "title is required" in res_bad.json().get('message', '').lower()
    print("[PASS] Empty title correctly rejected.")

    # -------------------------------------------------------------
    # TEST 3: Unauthorized Meeting Creation
    # -------------------------------------------------------------
    print("\n[Test 3] Unauthorized User Cannot Create Meeting for Project...")
    c.login(username='mtg_random_user', password='password123')
    res_unauth = c.post(
        '/meetings/create/',
        data=json.dumps({
            'project_id': project.id,
            'recipient_id': freelancer_user.id,
            'title': 'Intruder Meeting',
            'date': str(date.today()),
            'time': '16:00',
            'duration': 30
        }),
        content_type='application/json'
    )
    assert res_unauth.status_code == 403
    print("[PASS] Unauthorized user prevented from scheduling project meeting (403).")

    # -------------------------------------------------------------
    # TEST 4: Authorized Meeting Creation & Chat Message Generation
    # -------------------------------------------------------------
    print("\n[Test 4] Client Schedules Meeting with Freelancer...")
    c.login(username='mtg_test_client', password='password123')
    today_str = str(date.today())
    res_create = c.post(
        '/meetings/create/',
        data=json.dumps({
            'project_id': project.id,
            'recipient_id': freelancer_user.id,
            'title': 'Milestone Review & Code Walkthrough',
            'date': today_str,
            'time': '16:30',
            'duration': 45
        }),
        content_type='application/json'
    )
    assert res_create.status_code == 200, f"Expected 200, got {res_create.status_code}: {res_create.content}"
    create_data = res_create.json()
    assert create_data.get('status') == 'success'
    meeting_id = create_data['meeting']['id']
    meeting_code = create_data['meeting']['meeting_code']
    assert meeting_code.startswith('MTG-')
    print(f"[PASS] Meeting created successfully: ID {meeting_id}, Code {meeting_code}.")

    # Verify Meeting in DB
    meeting_db = Meeting.objects.get(id=meeting_id)
    assert meeting_db.title == 'Milestone Review & Code Walkthrough'
    assert meeting_db.duration_minutes == 45
    assert meeting_db.status == 'scheduled'
    assert meeting_db.project == project

    # Verify Chat Message created
    chat_msg = Message.objects.filter(meeting=meeting_db).first()
    assert chat_msg is not None, "Chat message for meeting was not created"
    assert chat_msg.message_type == 'meeting'
    assert chat_msg.sender == client_user
    assert chat_msg.recipient == freelancer_user
    print(f"[PASS] Linked chat message #{chat_msg.id} verified with type='meeting'.")

    # -------------------------------------------------------------
    # TEST 5: Chat History Endpoint Returns Meeting Card
    # -------------------------------------------------------------
    print("\n[Test 5] Chat History Endpoint Renders Meeting Card Data...")
    c.login(username='mtg_test_freelancer', password='password123')
    res_chat = c.get(f'/chat/api/messages/{client_user.id}/')
    assert res_chat.status_code == 200
    chat_data = res_chat.json()
    messages = chat_data.get('messages', [])
    meeting_msgs = [m for m in messages if m.get('message_type') == 'meeting']
    assert len(meeting_msgs) > 0, "No meeting messages found in chat history"
    last_mtg = meeting_msgs[-1]['meeting']
    assert last_mtg['id'] == str(meeting_id)
    assert last_mtg['meeting_code'] == meeting_code
    assert last_mtg['title'] == 'Milestone Review & Code Walkthrough'
    assert f"/meetings/{meeting_id}/" in last_mtg['url']
    print(f"[PASS] Meeting card verified in chat history with URL {last_mtg['url']}.")

    # -------------------------------------------------------------
    # TEST 6: Meeting Room Permissions (Block Random Users)
    # -------------------------------------------------------------
    print("\n[Test 6] Random User Denied Access to Meeting Room...")
    c.login(username='mtg_random_user', password='password123')
    res_room_unauth = c.get(f'/meetings/{meeting_id}/')
    assert res_room_unauth.status_code == 403
    print("[PASS] Random user blocked from accessing meeting room (403).")

    # -------------------------------------------------------------
    # TEST 7: Early Join Notice & Active Meeting Room Access
    # -------------------------------------------------------------
    print("\n[Test 7] Early Join Window & Active Meeting Room Access...")
    c.login(username='mtg_test_freelancer', password='password123')
    # Because meeting was scheduled for 16:30 (future), check too_early notice
    res_room_early = c.get(f'/meetings/{meeting_id}/')
    assert res_room_early.status_code == 200
    assert "Meeting Not Started Yet" in res_room_early.content.decode('utf-8')
    print("[PASS] Early join window properly enforced ('Meeting Not Started Yet' notice shown).")

    # Now transition to active (or imminent time)
    meeting_db.status = 'active'
    meeting_db.save()
    res_room_active = c.get(f'/meetings/{meeting_id}/')
    assert res_room_active.status_code == 200
    content_active = res_room_active.content.decode('utf-8')
    assert "local-video" in content_active
    assert "remote-video" in content_active
    assert meeting_code in content_active
    print("[PASS] Active meeting room opened with local-video and remote-video.")

    # -------------------------------------------------------------
    # TEST 8: Meeting End Flow
    # -------------------------------------------------------------
    print("\n[Test 8] End Meeting API...")
    c.login(username='mtg_test_client', password='password123')
    res_end = c.post(f'/meetings/{meeting_id}/end/')
    assert res_end.status_code == 200
    meeting_db.refresh_from_db()
    assert meeting_db.status == 'ended'
    assert meeting_db.ended_at is not None
    print("[PASS] Meeting successfully marked as 'ended' with ended_at timestamp.")

    # Accessing ended meeting shows notice
    res_ended_room = c.get(f'/meetings/{meeting_id}/')
    assert res_ended_room.status_code == 200
    assert "Meeting Ended" in res_ended_room.content.decode('utf-8')
    print("[PASS] Ended meeting displays clean 'Meeting Ended' notice.")

    # -------------------------------------------------------------
    # TEST 9: Client Starts "Right Now" Instant Meeting
    # -------------------------------------------------------------
    print("\n[Test 9] Client Starts 'Right Now' Instant Meeting...")
    c.login(username='mtg_test_client', password='password123')
    res_instant_client = c.post(
        '/meetings/create/',
        data=json.dumps({
            'project_id': project.id,
            'recipient_id': freelancer_user.id,
            'title': 'Emergency Bug Discussion',
            'duration': 30,
            'is_instant': True
        }),
        content_type='application/json'
    )
    assert res_instant_client.status_code == 200
    instant_client_data = res_instant_client.json()
    assert instant_client_data.get('status') == 'success'
    instant_mtg_id = instant_client_data['meeting']['id']
    assert instant_client_data['meeting']['is_instant'] is True
    assert instant_client_data['meeting']['status'] == 'active'

    # Verify DB state
    instant_db = Meeting.objects.get(id=instant_mtg_id)
    assert instant_db.status == 'active'
    assert instant_db.started_at is not None

    # Verify both client and freelancer can join room immediately (no 'too early' block)
    res_room_client = c.get(f'/meetings/{instant_mtg_id}/')
    assert res_room_client.status_code == 200
    assert "local-video" in res_room_client.content.decode('utf-8')

    c.login(username='mtg_test_freelancer', password='password123')
    res_room_fl = c.get(f'/meetings/{instant_mtg_id}/')
    assert res_room_fl.status_code == 200
    assert "local-video" in res_room_fl.content.decode('utf-8')
    print("[PASS] Client 'Right Now' meeting created with active status and joined immediately by both parties.")

    # Clean up test 9 meeting
    Message.objects.filter(meeting=instant_db).delete()
    instant_db.delete()

    # -------------------------------------------------------------
    # TEST 10: Freelancer Starts "Right Now" Instant Meeting
    # -------------------------------------------------------------
    print("\n[Test 10] Freelancer Starts 'Right Now' Instant Meeting...")
    c.login(username='mtg_test_freelancer', password='password123')
    res_instant_fl = c.post(
        '/meetings/create/',
        data=json.dumps({
            'project_id': project.id,
            'recipient_id': client_user.id,
            'title': 'Quick Code Review',
            'duration': 15,
            'is_instant': True
        }),
        content_type='application/json'
    )
    assert res_instant_fl.status_code == 200
    instant_fl_data = res_instant_fl.json()
    assert instant_fl_data.get('status') == 'success'
    instant_fl_id = instant_fl_data['meeting']['id']
    assert instant_fl_data['meeting']['is_instant'] is True
    assert instant_fl_data['meeting']['status'] == 'active'

    # Verify DB state
    instant_fl_db = Meeting.objects.get(id=instant_fl_id)
    assert instant_fl_db.status == 'active'
    assert instant_fl_db.started_at is not None

    # Verify chat message for freelancer's instant meeting
    chat_instant_msg = Message.objects.filter(meeting=instant_fl_db).first()
    assert chat_instant_msg is not None
    assert "Live Meeting (Started Right Now)" in chat_instant_msg.content

    # Clean up test 10 meeting
    Message.objects.filter(meeting=instant_fl_db).delete()
    instant_fl_db.delete()
    print("[PASS] Freelancer 'Right Now' meeting created with active status, chat card generated, and ready.")

    # Cleanup
    Message.objects.filter(meeting=meeting_db).delete()
    meeting_db.delete()
    proposal.delete()
    project.delete()
    ConnectionRequest.objects.filter(client=client_user, freelancer=freelancer_user).delete()
    client_user.delete()
    freelancer_user.delete()
    random_user.delete()

    print("\n=======================================================")
    print("[SUCCESS] ALL 10 VIDEO MEETING TESTS PASSED WITH ZERO ERRORS!")
    print("=======================================================")

if __name__ == '__main__':
    run_tests()
