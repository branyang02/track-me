#!/usr/bin/env python3
"""Test script to generate mock session data and test graphs + email."""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from trackme.config import Settings
from trackme.storage.session import Session


def create_mock_session_data():
    """Create a mock session with multiple data points for testing."""

    # Create a test session
    settings = Settings()
    session = Session(settings.data_dir)

    print(f"Created test session: {session.session_dir}")

    # Generate mock analysis data (10 captures over 45 minutes)
    start_time = datetime.now() - timedelta(minutes=45)

    activities = [
        "Focused work",
        "Focused work",
        "Research/Learning",
        "Communication",
        "Focused work",
        "Break/Away from desk",
        "Focused work",
        "Distraction",
        "Focused work",
        "Research/Learning",
    ]

    engagements = [
        "Highly engaged",
        "Highly engaged",
        "Moderately engaged",
        "Moderately engaged",
        "Highly engaged",
        "Not present",
        "Moderately engaged",
        "Minimally engaged",
        "Highly engaged",
        "Moderately engaged",
    ]

    applications = [
        "VS Code",
        "Terminal",
        "Browser - Documentation",
        "Slack",
        "PyCharm",
        "Away",
        "Terminal",
        "Browser - YouTube",
        "VS Code",
        "Browser - Stack Overflow",
    ]

    productive_flags = [True, True, True, True, True, False, True, False, True, True]

    notes = [
        "User is actively coding in Python, with a code editor open showing a Flask application. Posture is upright and focused. Multiple terminal windows visible indicating active development work.",
        "Working in terminal with Git commands visible. User is focused on the screen with good posture. Appears to be committing code changes and reviewing diffs.",
        "Reading technical documentation on React hooks. Browser has multiple tabs open with MDN docs and React official site. User is taking notes and appears engaged with the material.",
        "Responding to team messages in Slack. Multiple conversation threads visible. User is typing actively and appears to be in an active discussion about project requirements.",
        "Coding in PyCharm with Django project open. Multiple files visible in the editor. User appears highly focused with hands on keyboard, implementing a new feature.",
        "User not visible at desk. Screen shows lock screen or screensaver. Chair is empty indicating a break or away from workstation.",
        "Back to terminal, running test commands. User appears focused, reviewing test output and making adjustments. Good posture maintained throughout.",
        "Watching YouTube video (appears to be entertainment content). User appears relaxed, leaning back in chair. This is clearly non-work related activity.",
        "Actively coding again in VS Code. Working on JavaScript/TypeScript files. User demonstrates high engagement with frequent keyboard activity and focus on screen.",
        "Searching Stack Overflow for solutions to a technical problem. Reading answers and comparing different approaches. This is productive research related to current work.",
    ]

    # Create analysis entries
    for i in range(10):
        timestamp = start_time + timedelta(minutes=i * 5)

        analysis = {
            "timestamp": timestamp.isoformat(),
            "analysis": {
                "activity": activities[i],
                "engagement": engagements[i],
                "application": applications[i],
                "productive": productive_flags[i],
                "notes": notes[i],
            },
            "model": "gpt-4o-mini",
            "usage": {"prompt_tokens": 6041, "completion_tokens": 120, "total_tokens": 6161},
        }

        session.add_analysis(analysis)

    print(f"Added {len(session.analyses)} mock analysis entries")

    return session


def test_graph_generation(session):
    """Test graph generation."""
    print("\n=== Testing Graph Generation ===")

    from trackme.visualization.graphs import generate_session_graphs

    graph_paths = generate_session_graphs(session)

    print(f"Generated {len(graph_paths)} graphs:")
    for name, path in graph_paths.items():
        print(f"  - {name}: {path}")
        print(f"    Size: {path.stat().st_size / 1024:.1f} KB")

    return graph_paths


def test_email_sending(session):
    """Test email sending."""
    print("\n=== Testing Email Sending ===")

    from trackme.email.gmail_sender import send_session_summary
    from trackme.analysis.openai_client import ProductivityAnalyzer

    settings = Settings()

    # Generate summary
    summary = session.generate_summary()
    print(f"Generated summary ({len(summary)} characters)")

    # Generate AI session summary
    print("\nGenerating AI session summary...")
    analyzer = ProductivityAnalyzer(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        image_detail=settings.openai_image_detail,
    )

    ai_summary = analyzer.generate_session_summary(session.analyses)
    print("\n" + "=" * 50)
    print("AI Session Summary:")
    print("=" * 50)
    print(ai_summary)
    print("=" * 50 + "\n")

    # Check email configuration
    if not settings.send_email_summary:
        print("⚠️  Email is disabled in settings (TRACKME_SEND_EMAIL_SUMMARY=false)")
        print("   Enable it in .env to test email sending")
        return False

    if not all(
        [settings.gmail_smtp_user, settings.gmail_smtp_password, settings.gmail_recipient_email]
    ):
        print("⚠️  Email credentials not configured")
        print(
            "   Set TRACKME_GMAIL_SMTP_USER, TRACKME_GMAIL_SMTP_PASSWORD, and TRACKME_GMAIL_RECIPIENT_EMAIL in .env"
        )
        return False

    print(f"Sending email to: {settings.gmail_recipient_email}")

    success = send_session_summary(
        session=session, settings=settings, summary_text=summary, ai_summary=ai_summary
    )

    if success:
        print("✓ Email sent successfully!")
        print(f"  Check your inbox at {settings.gmail_recipient_email}")
    else:
        print("✗ Email sending failed - check logs above for details")

    return success


def main():
    """Run the test."""
    print("TrackMe Graph & Email Test\n")

    try:
        # Create mock session
        session = create_mock_session_data()

        # Test graph generation
        graph_paths = test_graph_generation(session)

        if not graph_paths:
            print("\n⚠️  Graph generation failed - check errors above")
            return 1

        # Test email
        email_success = test_email_sending(session)

        print("\n" + "=" * 50)
        print("Test Complete!")
        print("=" * 50)
        print(f"\nSession directory: {session.session_dir}")
        print(f"Graphs directory: {session.session_dir / 'graphs'}")
        print(f"Summary file: {session.summary_file}")

        if email_success:
            print("\n✓ All tests passed!")
            print("  - Graphs generated successfully")
            print("  - Email sent successfully")
            print("\nYou can now run 'trackme start' for real tracking!")
        else:
            print("\n⚠️  Email test failed but graphs work!")
            print("  Check the email configuration and try again")

        return 0 if email_success else 1

    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
