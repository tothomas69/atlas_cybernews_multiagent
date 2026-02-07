# Social Media Integration Design Document

## Overview

ATLAS now includes a **Social Media Analyst** agent that searches Reddit and Bluesky for community discussions, expert opinions, and emerging trends related to user queries. This agent is positioned second in the sequential pipeline, immediately after the News Analyst.

## Pipeline Order

1. **News Analyst** → ResilientSerperTool (web search)
2. **Social Media Analyst** → ResilientRedditTool + ResilientBlueskyTool (NEW)
3. **RSS Cache Manager** → ResilientScrapeTool (feed scraping)
4. **Threat Intel Analyst** → ResilientSerperTool (web search)
5. **Local Cache Search** → FileReadTool (cached data)
6. **Report Synthesizer** → No tools (reasoning only)

## API Setup

### Reddit (via PRAW)

1. Go to https://reddit.com/prefs/apps
2. Create a new "script" application
3. Set the following environment variables:
   - `REDDIT_CLIENT_ID` — the app ID shown under the app name
   - `REDDIT_CLIENT_SECRET` — the app secret
   - `REDDIT_USER_AGENT` — optional, defaults to `ATLAS/1.0`

PRAW is used in **read-only mode** — no Reddit account login is required beyond the API credentials.

### Bluesky (via AT Protocol)

1. Go to https://bsky.app/settings → App Passwords
2. Create a new app password
3. Set the following environment variables:
   - `BLUESKY_HANDLE` — your Bluesky handle (e.g., `user.bsky.social`)
   - `BLUESKY_PASSWORD` — the app password (not your account password)

## Subreddit and Hashtag Mappings

### Cybersecurity
- **Subreddits:** cybersecurity, netsec, blueteamsec, hacking, AskNetsec
- **Hashtags:** cybersecurity, infosec, threatintel, 0day, vulnerability

### Technology
- **Subreddits:** technology, programming, singularity, hardware, startups
- **Hashtags:** tech, AI, cloud, devops, programming

### Finance
- **Subreddits:** finance, investing, stocks, economics, wallstreetbets
- **Hashtags:** markets, fintech, economics, trading, investing

## Error Handling

Both tools implement **graceful degradation**:

- If API credentials are not set, the tool returns `[REDDIT UNAVAILABLE]` or `[BLUESKY UNAVAILABLE]` with a clear message. The agent continues with whichever platform is available.
- If the library is not installed, a helpful error message is returned.
- If an API call fails at runtime, the resilient wrapper retries up to 2 times with exponential backoff (2s, 4s).
- If all retries fail, a graceful failure message is returned and the pipeline continues.
- Individual subreddit/hashtag search failures are logged and skipped without affecting other searches.

## Execution Limits

- **max_iter:** 5 (enough for both Reddit and Bluesky searches)
- **max_execution_time:** 120 seconds
- **Reddit:** 5 subreddits max, 10 posts each, time_filter=week
- **Bluesky:** 48-hour post window, 25 posts per search term, deduplicated by URL

## Report Integration

The final synthesis report includes a new **Social Media Intelligence** section between News Intelligence and {category} Intelligence, containing:
- Top community discussions and trending posts
- Expert opinions and commentary
- Community sentiment analysis
- Early warning signals from social platforms
