"""Gmail SMTP email sender for session summaries."""

import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage

from .template import build_html_email

logger = logging.getLogger(__name__)

GMAIL_SMTP_SERVER = "smtp.gmail.com"
GMAIL_SMTP_PORT = 587


def send_session_summary(session, settings, summary_text: str, ai_summary: str = "") -> bool:
    """
    Send HTML email with graphs and image attachments via Gmail SMTP.

    Args:
        session: Session object containing session data
        settings: Settings object with email configuration
        summary_text: Markdown summary text
        ai_summary: AI-generated session summary (paragraph + bullet points)

    Returns:
        True if email sent successfully, False otherwise
    """
    # Validate configuration
    if not all(
        [settings.gmail_smtp_user, settings.gmail_smtp_password, settings.gmail_recipient_email]
    ):
        logger.error("Gmail credentials not configured in .env")
        logger.error(
            "Set TRACKME_GMAIL_SMTP_USER, TRACKME_GMAIL_SMTP_PASSWORD, and TRACKME_GMAIL_RECIPIENT_EMAIL"
        )
        return False

    # Generate graphs
    logger.info("Generating visualization graphs...")
    try:
        from ..visualization.graphs import generate_session_graphs

        graph_paths = generate_session_graphs(session)
        logger.info(f"Generated {len(graph_paths)} graphs")
    except Exception as e:
        logger.error(f"Graph generation failed: {e}")
        graph_paths = {}

    # Build HTML email
    logger.info("Building HTML email...")
    try:
        html_body = build_html_email(
            summary_text=summary_text,
            session=session,
            graph_paths=graph_paths,
            include_captures=settings.include_captures_in_email,
            ai_summary=ai_summary,
        )
    except Exception as e:
        logger.error(f"Failed to build email template: {e}")
        return False

    # Create multipart message
    msg = MIMEMultipart("related")
    msg["Subject"] = f"Productivity Summary - {session.session_dir.name}"
    msg["From"] = settings.gmail_smtp_user
    msg["To"] = settings.gmail_recipient_email

    # Attach HTML body
    msg.attach(MIMEText(html_body, "html"))

    # Embed graphs as inline images
    for graph_name, graph_path in graph_paths.items():
        try:
            with open(graph_path, "rb") as f:
                img = MIMEImage(f.read())
                img.add_header("Content-ID", f"<{graph_name}>")
                img.add_header("Content-Disposition", "inline", filename=graph_path.name)
                msg.attach(img)
                logger.info(f"Embedded graph: {graph_name}")
        except Exception as e:
            logger.warning(f"Failed to embed graph {graph_name}: {e}")

    # Attach capture images if enabled (limit to 10 max)
    attached_count = 0
    total_size = 0

    if settings.include_captures_in_email:
        capture_files = sorted(session.captures_dir.glob("*.jpg"))
        max_attachments = 10

        # Limit to max 10 images
        if len(capture_files) > max_attachments:
            logger.info(
                f"Limiting attachments to {max_attachments} most recent images (out of {len(capture_files)} total)"
            )
            capture_files = capture_files[-max_attachments:]  # Take last 10 (most recent)

        logger.info(f"Attaching {len(capture_files)} capture images...")

        for capture_file in capture_files:
            try:
                file_size = capture_file.stat().st_size
                total_size += file_size

                # Gmail has a 25MB limit, warn if approaching
                if total_size > 20 * 1024 * 1024:  # 20MB threshold
                    logger.warning(
                        f"Email size approaching Gmail limit ({total_size / (1024 * 1024):.1f}MB)"
                    )
                    logger.warning("Skipping remaining attachments")
                    break

                with open(capture_file, "rb") as f:
                    img = MIMEImage(f.read())
                    img.add_header("Content-Disposition", "attachment", filename=capture_file.name)
                    msg.attach(img)
                    attached_count += 1

            except Exception as e:
                logger.warning(f"Failed to attach {capture_file.name}: {e}")

        logger.info(f"Attached {attached_count} images ({total_size / (1024 * 1024):.1f}MB total)")
    else:
        logger.info("Capture images excluded from email (TRACKME_INCLUDE_CAPTURES_IN_EMAIL=false)")

    # Send email via Gmail SMTP
    try:
        logger.info("Connecting to Gmail SMTP server...")
        with smtplib.SMTP(GMAIL_SMTP_SERVER, GMAIL_SMTP_PORT, timeout=30) as server:
            server.starttls()
            logger.info("Authenticating...")
            server.login(settings.gmail_smtp_user, settings.gmail_smtp_password)

            logger.info(f"Sending email to {settings.gmail_recipient_email}...")
            server.send_message(msg)

        logger.info(f"✓ Email sent successfully to {settings.gmail_recipient_email}")
        return True

    except smtplib.SMTPAuthenticationError as e:
        logger.error("Gmail authentication failed - check your app-specific password")
        logger.error(
            "Make sure you're using an app-specific password, not your regular Gmail password"
        )
        logger.error(f"Error: {e}")
        return False

    except smtplib.SMTPException as e:
        logger.error(f"SMTP error while sending email: {e}")
        return False

    except ConnectionError as e:
        logger.error(f"Network error while connecting to Gmail: {e}")
        logger.error("Check your internet connection")
        return False

    except Exception as e:
        logger.error(f"Unexpected error sending email: {e}")
        return False
