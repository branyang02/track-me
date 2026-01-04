"""HTML email template for productivity summaries."""

from pathlib import Path


def build_html_email(
    summary_text: str,
    session,
    graph_paths: dict[str, Path],
    include_captures: bool = False,
    ai_summary: str = "",
) -> str:
    """
    Build HTML email with embedded graphs and styled content.

    Args:
        summary_text: Markdown summary text
        session: Session object with session data
        graph_paths: Dictionary of graph names to paths
        include_captures: Whether to include capture images
        ai_summary: AI-generated session summary

    Returns:
        HTML email content
    """
    # Parse summary for key metrics
    lines = summary_text.split("\n")
    session_name = ""
    total_captures = ""
    productive_periods = ""

    for line in lines:
        if line.startswith("**Session"):
            session_name = (
                line.split("**Session**: ")[1]
                if "**Session**:" in line
                else session.session_dir.name
            )
        elif line.startswith("**Total Captures"):
            total_captures = (
                line.split("**Total Captures**: ")[1] if "**Total Captures**:" in line else "N/A"
            )
        elif line.startswith("**Productive Periods"):
            productive_periods = (
                line.split("**Productive Periods**: ")[1]
                if "**Productive Periods**:" in line
                else "N/A"
            )

    # Build HTML
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Productivity Summary - {session_name}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            background-color: #ffffff;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #4CAF50 0%, #2196F3 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
            font-weight: 600;
        }}
        .header p {{
            margin: 10px 0 0 0;
            font-size: 16px;
            opacity: 0.9;
        }}
        .stats {{
            background-color: #f8f9fa;
            padding: 25px;
            margin: 0;
            border-bottom: 1px solid #e0e0e0;
        }}
        .stats-grid {{
            display: table;
            width: 100%;
            border-spacing: 15px 0;
        }}
        .stat-item {{
            display: table-cell;
            text-align: center;
            padding: 15px;
            background-color: white;
            border-radius: 6px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        .stat-value {{
            font-size: 24px;
            font-weight: bold;
            color: #4CAF50;
            margin: 0;
        }}
        .stat-label {{
            font-size: 13px;
            color: #666;
            margin: 5px 0 0 0;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .section {{
            padding: 30px;
        }}
        .section h2 {{
            color: #2196F3;
            font-size: 22px;
            margin: 0 0 20px 0;
            padding-bottom: 10px;
            border-bottom: 2px solid #e0e0e0;
        }}
        .graph {{
            margin: 25px 0;
            text-align: center;
        }}
        .graph h3 {{
            color: #555;
            font-size: 18px;
            margin: 0 0 15px 0;
        }}
        .graph img {{
            max-width: 100%;
            height: auto;
            border-radius: 6px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .footer {{
            background-color: #f8f9fa;
            padding: 20px;
            text-align: center;
            font-size: 13px;
            color: #666;
            border-top: 1px solid #e0e0e0;
        }}
        .footer p {{
            margin: 5px 0;
        }}
        .attachment-note {{
            background-color: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            margin: 20px 0;
            border-radius: 4px;
        }}
        .attachment-note strong {{
            color: #856404;
        }}
        .summary-box {{
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            border-radius: 8px;
            padding: 25px;
            margin: 20px 0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .summary-box h2 {{
            color: #2196F3;
            font-size: 20px;
            margin: 0 0 15px 0;
        }}
        .summary-box p {{
            color: #333;
            line-height: 1.8;
            margin: 0 0 15px 0;
            font-size: 15px;
        }}
        .summary-box ul {{
            margin: 10px 0;
            padding-left: 25px;
        }}
        .summary-box li {{
            color: #555;
            margin: 8px 0;
            line-height: 1.6;
        }}
        .summary-box strong {{
            color: #2196F3;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 Productivity Session Summary</h1>
            <p>{session_name}</p>
        </div>

        <div class="stats">
            <div class="stats-grid">
                <div class="stat-item">
                    <p class="stat-value">{total_captures.split()[0] if total_captures != "N/A" else "0"}</p>
                    <p class="stat-label">Total Captures</p>
                </div>
                <div class="stat-item">
                    <p class="stat-value">{productive_periods.split()[0] if productive_periods != "N/A" else "0"}</p>
                    <p class="stat-label">Productive Periods</p>
                </div>
            </div>
        </div>

        {_generate_summary_section_html(ai_summary)}

        <div class="section">
            <h2>📈 Visualizations</h2>

            {_generate_graph_html("Productivity Over Time", "productivity_timeline", graph_paths)}
            {_generate_graph_html("Activity Breakdown", "activity_breakdown", graph_paths)}
            {_generate_graph_html("Engagement Heatmap", "engagement_heatmap", graph_paths)}
        </div>

        <div class="section">
            {_generate_attachment_note_html(include_captures)}
        </div>

        <div class="footer">
            <p><strong>TrackMe Productivity Tracker</strong></p>
            <p>Generated automatically at the end of your session</p>
            <p style="margin-top: 15px; font-size: 12px;">
                To view the complete summary with detailed timeline, check the summary.md file in your session folder.
            </p>
        </div>
    </div>
</body>
</html>"""

    return html


def _generate_graph_html(title: str, graph_key: str, graph_paths: dict[str, Path]) -> str:
    """
    Generate HTML for a single graph section.

    Args:
        title: Display title for the graph
        graph_key: Key in graph_paths dictionary
        graph_paths: Dictionary of graph names to paths

    Returns:
        HTML string for the graph section
    """
    if graph_key not in graph_paths:
        return f"""
            <div class="graph">
                <h3>{title}</h3>
                <p style="color: #999; font-style: italic;">Graph not available</p>
            </div>
        """

    return f"""
        <div class="graph">
            <h3>{title}</h3>
            <img src="cid:{graph_key}" alt="{title}">
        </div>
    """


def _generate_attachment_note_html(include_captures: bool) -> str:
    """
    Generate HTML for attachment note based on whether captures are included.

    Args:
        include_captures: Whether screenshot/webcam captures are attached

    Returns:
        HTML string for the attachment note
    """
    if include_captures:
        return """
            <div class="attachment-note">
                <strong>📎 Session Images</strong><br>
                Up to 10 most recent screenshot and webcam captures are attached to this email for your review.
            </div>
        """
    else:
        return """
            <div class="attachment-note">
                <strong>ℹ️ Session Images</strong><br>
                Screenshots and webcam captures were not included in this email to save space.
                Enable TRACKME_INCLUDE_CAPTURES_IN_EMAIL in your .env file to include them.
            </div>
        """


def _generate_summary_section_html(ai_summary: str) -> str:
    """
    Generate HTML for the AI-generated session summary section.

    Args:
        ai_summary: AI-generated summary text (markdown format)

    Returns:
        HTML string for the summary section
    """
    if (
        not ai_summary
        or ai_summary
        == "Session summary generation failed. Please check the detailed timeline below."
    ):
        return ""

    # Convert markdown-style bullet points to HTML
    # Split by **Key Activities:** or similar markers
    summary_html = ai_summary

    # Replace **text** with <strong>text</strong>
    import re

    summary_html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", summary_html)

    # Convert bullet points to <ul><li> format
    lines = summary_html.split("\n")
    html_lines = []
    in_list = False

    for line in lines:
        line = line.strip()
        if not line:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            continue

        if line.startswith("- "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            html_lines.append(f"<li>{line[2:]}</li>")
        else:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            html_lines.append(f"<p>{line}</p>")

    if in_list:
        html_lines.append("</ul>")

    formatted_summary = "\n".join(html_lines)

    return f"""
        <div class="section">
            <div class="summary-box">
                <h2>📝 Session Summary</h2>
                {formatted_summary}
            </div>
        </div>
    """
