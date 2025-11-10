#!/usr/bin/env python3
"""
Seed test data for behavioral gates.

Per mandate: "For critical invariants, at least one gate must seed data
equivalent to real-world scenarios and verify console behavior end-to-end."

This script seeds realistic email data for testing:
- Ben Fan: Contact with conversation history
- Multiple threads with different topics
- Recent and older emails
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path.home() / "executive-ai-assistant" / "data" / "email_cache.db"

def seed_ben_fan_emails():
    """Seed Ben Fan email conversation history"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Clear existing Ben Fan test data (both old test email and real email)
    cursor.execute("DELETE FROM emails WHERE from_email = 'benfan87@gmail.com' OR to_email = 'benfan87@gmail.com'")
    cursor.execute("DELETE FROM emails WHERE from_email = 'benfan87@gmail.com' OR to_email = 'benfan87@gmail.com'")

    now = datetime.now()

    # Email 1: Recent - Chipotle funding discussion (most recent)
    cursor.execute("""
        INSERT INTO emails (id, thread_id, subject, from_email, to_email, snippet, body, labels, received_at, synced_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "test_ben_1",
        "thread_chipotle",
        "Re: Chipotle Funding Round",
        "benfan87@gmail.com",
        "user@executive-ai.com",
        "Thanks for the intro! I think the $2M seed round makes sense for Chipotle's expansion plans...",
        "Hi,\n\nThanks for the intro! I think the $2M seed round makes sense for Chipotle's expansion plans. The unit economics look solid and the market timing is right.\n\nLet me know if you want to discuss further.\n\nBest,\nBen",
        '["INBOX","UNREAD"]',
        (now - timedelta(days=2)).isoformat(),
        now.isoformat()
    ))

    # Email 2: Week ago - Toyota Supra discussion
    cursor.execute("""
        INSERT INTO emails (id, thread_id, subject, from_email, to_email, snippet, body, labels, received_at, synced_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "test_ben_2",
        "thread_supra",
        "Toyota Supra Customization Ideas",
        "user@executive-ai.com",
        "benfan87@gmail.com",
        "I'm thinking about getting a Toyota Supra and customizing it. Do you have any recommendations?",
        "Hey Ben,\n\nI'm thinking about getting a Toyota Supra and customizing it. Do you have any recommendations for:\n- Performance upgrades\n- Aesthetic modifications\n- Reliable shops in the area\n\nLet me know your thoughts!\n\nThanks",
        '["SENT"]',
        (now - timedelta(days=7)).isoformat(),
        now.isoformat()
    ))

    # Email 3: 2 weeks ago - Meeting follow-up
    cursor.execute("""
        INSERT INTO emails (id, thread_id, subject, from_email, to_email, snippet, body, labels, received_at, synced_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "test_ben_3",
        "thread_meeting",
        "Great catching up yesterday",
        "benfan87@gmail.com",
        "user@executive-ai.com",
        "It was great catching up at the coffee shop yesterday. Let's definitely schedule that follow-up call next week.",
        "Hi,\n\nIt was great catching up at the coffee shop yesterday. Let's definitely schedule that follow-up call next week to discuss the Q4 planning in more detail.\n\nTalk soon!\nBen",
        '["INBOX"]',
        (now - timedelta(days=14)).isoformat(),
        now.isoformat()
    ))

    # Email 4: Older - Initial introduction
    cursor.execute("""
        INSERT INTO emails (id, thread_id, subject, from_email, to_email, snippet, body, labels, received_at, synced_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "test_ben_4",
        "thread_intro",
        "Introduction from Sarah",
        "benfan87@gmail.com",
        "user@executive-ai.com",
        "Sarah mentioned you might be interested in collaborating on the new project. I'd love to chat!",
        "Hi,\n\nSarah mentioned you might be interested in collaborating on the new project. I'd love to chat about potential synergies.\n\nAre you free for a quick call this week?\n\nBest,\nBen Fan",
        '["INBOX"]',
        (now - timedelta(days=30)).isoformat(),
        now.isoformat()
    ))

    conn.commit()
    conn.close()

    print(f"✅ Seeded 4 Ben Fan emails into {DB_PATH}")
    print("   - Most recent: Chipotle funding (2 days ago)")
    print("   - Recent: Toyota Supra (7 days ago)")
    print("   - Older: Meeting follow-up (14 days ago)")
    print("   - Oldest: Initial intro (30 days ago)")

if __name__ == "__main__":
    if not DB_PATH.exists():
        print(f"❌ Database not found: {DB_PATH}")
        print("   Make sure the app is running and has created the database.")
        exit(1)

    seed_ben_fan_emails()
    print("\n✅ Test data seeding complete!")
