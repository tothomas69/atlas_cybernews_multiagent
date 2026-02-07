"""Reddit search tool for ATLAS social media intelligence gathering."""
import logging
import os
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

logger = logging.getLogger("atlas.tools.reddit")


class RedditSearchInput(BaseModel):
    """Input schema for RedditSearchTool."""
    query: str = Field(..., description="Search query to find relevant Reddit posts")
    subreddits: str = Field(
        default="cybersecurity,netsec,blueteamsec",
        description="Comma-separated list of subreddits to search",
    )


class RedditSearchTool(BaseTool):
    """Search Reddit for relevant posts and discussions using PRAW."""

    name: str = "reddit_search"
    description: str = (
        "Searches specified subreddits for posts matching a query. "
        "Returns top posts sorted by engagement (upvotes + comments). "
        "Useful for finding community discussions, emerging threats, and sentiment."
    )
    args_schema: Type[BaseModel] = RedditSearchInput

    def _run(self, query: str, subreddits: str = "cybersecurity,netsec,blueteamsec") -> str:
        client_id = os.environ.get("REDDIT_CLIENT_ID")
        client_secret = os.environ.get("REDDIT_CLIENT_SECRET")

        if not client_id or not client_secret:
            return (
                "[REDDIT UNAVAILABLE] Reddit API credentials not configured. "
                "Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET to enable Reddit search. "
                "Continuing analysis with other available sources."
            )

        user_agent = os.environ.get("REDDIT_USER_AGENT", "ATLAS/1.0")

        try:
            import praw

            reddit = praw.Reddit(
                client_id=client_id,
                client_secret=client_secret,
                user_agent=user_agent,
            )

            sub_list = [s.strip() for s in subreddits.split(",") if s.strip()][:5]
            all_posts = []

            for sub_name in sub_list:
                try:
                    subreddit = reddit.subreddit(sub_name)
                    for post in subreddit.search(query, sort="relevance", time_filter="week", limit=10):
                        all_posts.append({
                            "subreddit": sub_name,
                            "title": post.title,
                            "score": post.score,
                            "num_comments": post.num_comments,
                            "url": f"https://reddit.com{post.permalink}",
                            "created_utc": post.created_utc,
                            "selftext": (post.selftext[:300] + "...") if len(post.selftext) > 300 else post.selftext,
                            "engagement": post.score + post.num_comments,
                        })
                except Exception as e:
                    logger.warning("Failed to search r/%s: %s", sub_name, e)

            if not all_posts:
                return f"[REDDIT] No relevant posts found for '{query}' in subreddits: {subreddits}."

            all_posts.sort(key=lambda p: p["engagement"], reverse=True)
            top_posts = all_posts[:15]

            lines = [f"## Reddit Intelligence for '{query}'\n"]
            for i, post in enumerate(top_posts, 1):
                lines.append(
                    f"{i}. **r/{post['subreddit']}**: {post['title']}\n"
                    f"   - Score: {post['score']} | Comments: {post['num_comments']}\n"
                    f"   - Link: {post['url']}\n"
                    f"   - Preview: {post['selftext'][:200] if post['selftext'] else '(link post)'}\n"
                )

            lines.append(f"\n**Total posts found:** {len(all_posts)} across {len(sub_list)} subreddits")
            return "\n".join(lines)

        except ImportError:
            return "[REDDIT UNAVAILABLE] praw library not installed. Run: uv add praw"
        except Exception as e:
            logger.error("Reddit search failed: %s", e)
            return (
                f"[REDDIT ERROR] Reddit search failed: {e}. "
                "Continuing analysis with other available sources."
            )
