"""Background daemon for periodic capture and analysis."""

import sys
import signal
import logging
from datetime import datetime
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler

from .config import Settings
from .capture.screenshot import capture_screenshot
from .capture.webcam import capture_webcam_photo
from .analysis.openai_client import ProductivityAnalyzer
from .storage.session import Session

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("trackme_daemon.log"), logging.StreamHandler()],
)

logger = logging.getLogger(__name__)


class TrackingDaemon:
    """Background daemon for productivity tracking."""

    def __init__(self, settings: Settings, session: Session):
        """
        Initialize the tracking daemon.

        Args:
            settings: Application settings
            session: Session instance for storing data
        """
        self.settings = settings
        self.session = session
        self.scheduler = BlockingScheduler()
        self.analyzer = ProductivityAnalyzer(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            image_detail=settings.openai_image_detail,
        )
        self.shutdown_requested = False
        self.shutdown_complete = False

    def setup_signal_handlers(self) -> None:
        """Set up handlers for graceful shutdown."""

        def handle_signal(signum, frame):
            logger.info(f"Received signal {signum}, initiating shutdown...")
            self.shutdown_requested = True
            self.shutdown()

        signal.signal(signal.SIGTERM, handle_signal)
        signal.signal(signal.SIGINT, handle_signal)

    def capture_and_analyze(self) -> None:
        """Periodic task: capture images, analyze, and clean up."""
        if self.shutdown_requested:
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        logger.info(f"Starting capture cycle: {timestamp}")

        # Get capture paths
        screenshot_path, webcam_path = self.session.get_capture_paths(timestamp)

        try:
            # Capture screenshot
            screenshot_success = capture_screenshot(screenshot_path)
            if not screenshot_success:
                logger.error("Screenshot capture failed")
                return

            # Capture webcam photo
            webcam_success = capture_webcam_photo(webcam_path)
            if not webcam_success:
                logger.error("Webcam capture failed")
                # Clean up screenshot
                screenshot_path.unlink(missing_ok=True)
                return

            logger.info("Captures successful, sending to OpenAI for analysis...")

            # Analyze with OpenAI
            try:
                analysis = self.analyzer.analyze_captures(screenshot_path, webcam_path)
                self.session.add_analysis(analysis)
                logger.info(
                    f"Analysis complete: {analysis.get('analysis', {}).get('activity', 'unknown')}"
                )

            except Exception as e:
                logger.error(f"Analysis failed: {e}")
                # Still save an error record
                error_analysis = {
                    "timestamp": datetime.now().isoformat(),
                    "analysis": {
                        "activity": "Error",
                        "engagement": "Unknown",
                        "application": "Unknown",
                        "productive": False,
                        "notes": f"Analysis failed: {str(e)}",
                    },
                    "error": True,
                }
                self.session.add_analysis(error_analysis)

            # Privacy: Delete images after analysis (unless email is enabled)
            if self.settings.delete_images_after_analysis and not self.settings.send_email_summary:
                screenshot_path.unlink(missing_ok=True)
                webcam_path.unlink(missing_ok=True)
                logger.info("Images deleted for privacy (email disabled)")
            elif self.settings.send_email_summary:
                logger.info("Images preserved for email summary")

        except Exception as e:
            logger.exception(f"Capture cycle error: {e}")

    def start(self) -> None:
        """Start the tracking daemon."""
        logger.info("Starting tracking daemon...")
        logger.info(f"Session directory: {self.session.session_dir}")
        logger.info(f"Capture interval: {self.settings.capture_interval_minutes} minutes")

        # Set up signal handlers
        self.setup_signal_handlers()

        # Schedule periodic captures
        self.scheduler.add_job(
            self.capture_and_analyze,
            "interval",
            minutes=self.settings.capture_interval_minutes,
            id="capture_job",
        )

        # Run first capture immediately
        logger.info("Running initial capture...")
        self.capture_and_analyze()

        # Start scheduler
        try:
            logger.info("Scheduler started. Press Ctrl+C to stop or use 'trackme stop'")
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            self.shutdown()

    def shutdown(self) -> None:
        """Graceful shutdown and summary generation."""
        # Prevent duplicate shutdown
        if self.shutdown_complete:
            logger.debug("Shutdown already completed, skipping")
            return

        self.shutdown_complete = True
        logger.info("Shutting down daemon...")

        # Stop scheduler
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

        # Generate summary
        logger.info("Generating session summary...")
        try:
            summary = self.session.generate_summary()
            logger.info(f"Summary saved to: {self.session.get_summary_path()}")
        except Exception as e:
            logger.error(f"Failed to generate summary: {e}")
            summary = ""

        # Send email summary if configured
        if self.settings.send_email_summary:
            try:
                from .email.gmail_sender import send_session_summary

                # Generate high-level session summary using AI
                logger.info("Generating AI session summary...")
                ai_summary = ""
                try:
                    ai_summary = self.analyzer.generate_session_summary(self.session.analyses)
                except Exception as e:
                    logger.error(f"Failed to generate AI summary: {e}")
                    ai_summary = ""

                logger.info("Sending email summary...")

                email_sent = send_session_summary(
                    session=self.session,
                    settings=self.settings,
                    summary_text=summary,
                    ai_summary=ai_summary,
                )

                if email_sent:
                    logger.info(f"Email sent successfully to {self.settings.gmail_recipient_email}")
                    # Safe to delete images now
                    if self.settings.delete_images_after_analysis:
                        self.session.cleanup_captures()
                        # Also cleanup graphs
                        graphs_dir = self.session.session_dir / "graphs"
                        if graphs_dir.exists():
                            for graph in graphs_dir.glob("*.jpg"):
                                graph.unlink()
                        logger.info("Images and graphs cleaned up after email delivery")
                else:
                    logger.warning("Email sending failed - images preserved for manual review")
                    logger.warning(f"Check images in: {self.session.captures_dir}")

            except Exception as e:
                logger.error(f"Email module error: {e}")
                logger.warning("Images preserved due to email failure")
        else:
            # No email configured, clean up images if privacy setting enabled
            if self.settings.delete_images_after_analysis:
                self.session.cleanup_captures()

        logger.info("Daemon shutdown complete")
        sys.exit(0)


def run_daemon(settings_dict: dict, session_dir: str) -> None:
    """
    Run the daemon in a separate process.

    Args:
        settings_dict: Settings as dictionary
        session_dir: Path to session directory
    """
    # Reconstruct settings and session
    settings = Settings(**settings_dict)
    session = Session(Path(session_dir).parent.parent)

    # Override session directory
    session.session_dir = Path(session_dir)
    session.captures_dir = session.session_dir / "captures"
    session.analysis_file = session.session_dir / "analysis.json"
    session.summary_file = session.session_dir / "summary.md"

    # Ensure directories exist
    session.captures_dir.mkdir(parents=True, exist_ok=True)

    # Create and start daemon
    daemon = TrackingDaemon(settings, session)
    daemon.start()
