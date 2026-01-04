# TrackMe

A macOS productivity tracker that uses webcam and screenshot captures combined with AI analysis to help you understand your work patterns.

## Features

- Periodic screenshots and webcam captures (default: every 5 minutes)
- AI-powered productivity analysis using OpenAI's Vision API
- Privacy-focused: images are deleted immediately after analysis
- Background operation with simple CLI commands
- Markdown summary reports at the end of each session
- Cost-effective: ~$4/month using GPT-4o-mini

## Requirements

- macOS (tested on macOS 26.0)
- Python 3.11 or higher
- Webcam
- OpenAI API key

## Installation

### 1. Clone or download this repository

```bash
cd track-me
```

### 2. Create a virtual environment

```bash
# Using uv (recommended)
uv venv
source .venv/bin/activate

# Or using standard Python
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install the package

```bash
# Using uv
uv pip install -e .

# Or using pip
pip install -e .
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```bash
TRACKME_OPENAI_API_KEY=sk-your-api-key-here
```

### 5. Set up macOS permissions

TrackMe requires two permissions:

#### Screen Recording Permission
1. Open **System Settings**
2. Go to **Privacy & Security** → **Screen Recording**
3. Add your terminal app (Terminal, iTerm2, etc.) to the allowed apps

#### Camera Permission
1. Open **System Settings**
2. Go to **Privacy & Security** → **Camera**
3. Add your terminal app to the allowed apps

**Note:** You may need to restart your terminal after enabling permissions.

## Usage

### Start tracking

```bash
trackme start
```

This will:
- Check for required permissions
- Start capturing screenshots and webcam photos every 5 minutes
- Analyze each capture using OpenAI's Vision API
- Run in the background until stopped

### Check status

```bash
trackme status
```

Shows current session information including:
- Process ID
- Start time and duration
- Number of captures so far
- Session directory

### Stop tracking

```bash
trackme stop
```

This will:
- Stop the background daemon
- Generate a markdown summary of your session
- Display the summary location
- Optionally show the summary in your terminal

### Custom capture interval

```bash
trackme start --interval 10
```

This sets captures to every 10 minutes (instead of the default 5).

## Configuration

All configuration is done via environment variables in `.env`:

```bash
# Required
TRACKME_OPENAI_API_KEY=sk-your-api-key-here

# Optional
TRACKME_OPENAI_MODEL=gpt-4o-mini
TRACKME_CAPTURE_INTERVAL_MINUTES=5
TRACKME_DELETE_IMAGES_AFTER_ANALYSIS=true
TRACKME_LOG_LEVEL=INFO
```

## Session Data

Data is stored in the `data/sessions/` directory:

```
data/
└── sessions/
    └── 2026-01-03_14-30-00/
        ├── analysis.json          # Raw analysis data
        └── summary.md             # Generated summary
```

Each session gets a timestamped directory containing:
- `analysis.json`: All analysis results from OpenAI
- `summary.md`: Human-readable summary with statistics and timeline

## Summary Example

```markdown
# Productivity Session Summary

**Session**: 2026-01-03_14-30-00
**Total Captures**: 24
**Productive Periods**: 18/24 (75.0%)

## Activity Breakdown

- **Focused work (coding)**: 15 (62.5%)
- **Communication (email)**: 3 (12.5%)
- **Research/Learning**: 4 (16.7%)
- **Break/Away from desk**: 2 (8.3%)

## Detailed Timeline

### [1] 14:30:00 ✓

- **Activity**: Focused work (coding)
- **Engagement**: Highly engaged
- **Application**: VS Code
- **Notes**: Writing Python code with documentation open

...
```

## Privacy & Security

- **Images are deleted immediately** after AI analysis (configurable)
- Only text analysis results are stored locally
- OpenAI processes images according to their data retention policy
- All data stays on your machine except for API calls to OpenAI
- No data is sent to third parties

## Cost Estimate

Using GPT-4o-mini Vision API:
- **~$0.002 per analysis** (2 images)
- **5-minute intervals**: 12 captures/hour
- **8-hour workday**: ~$0.19/day
- **Monthly cost** (20 workdays): ~$4/month

## Troubleshooting

### "Missing required permissions" error

Make sure you've enabled both Screen Recording and Camera permissions in System Settings, then restart your terminal.

### "Configuration error" when starting

Ensure your `.env` file exists and contains a valid OpenAI API key.

### Daemon not stopping gracefully

If `trackme stop` hangs, you can force kill the process:

```bash
# Find the process
ps aux | grep trackme

# Kill it
kill -9 <PID>

# Clean up state
rm data/.trackme_state.json
```

### Camera/screenshot capture fails

Check the daemon logs:

```bash
cat trackme_daemon.log
```

## Development

### Run tests

```bash
pytest
```

### Code formatting

```bash
black src/
ruff check src/
```

## Limitations

- macOS only (uses native `screencapture` utility)
- Tracking stops on logout/restart
- Requires active terminal session (daemon stops if terminal closes)
- Single session at a time

## Future Enhancements

- Web dashboard for viewing historical data
- Weekly/monthly productivity trends
- Integration with calendar (auto-pause during meetings)
- Multi-monitor support
- Native launchd integration for persistence
- Local ML model option (privacy-focused, no API calls)

## License

MIT

## Support

For issues or questions, please open an issue on GitHub.
