"""Bluesky search tool for ATLAS social media intelligence gathering."""
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

logger = logging.getLogger("atlas.tools.bluesky")


class BlueskySearchInput(BaseModel):
    """Input schema for BlueskySearchTool."""
    query: str = Field(..., description="Search query to find relevant Bluesky posts")
    hashtags: str = Field(
        default="cybersecurity,infosec,threatintel",
        description="Comma-separated list of hashtags to include in search",
    )


class BlueskySearchTool(BaseTool):
    """Search Bluesky for relevant posts using the AT Protocol."""

    name: str = "bluesky_search"
    description: str = (
        "Searches Bluesky social network for posts matching a query and hashtags. "
        "Returns recent posts sorted by engagement (likes + reposts). "
        "Useful for finding real-time discussions and expert opinions."
    )
    args_schema: Type[BaseModel] = BlueskySearchInput

    def _run(self, query: str, hashtags: str = "cybersecurity,infosec,threatintel") -> str:
        handle = os.environ.get("BLUESKY_HANDLE")
        password = os.environ.get("BLUESKY_PASSWORD")

        if not handle or not password:
            return (
                "[BLUESKY UNAVAILABLE] Bluesky credentials not configured. "
                "Set BLUESKY_HANDLE and BLUESKY_PASSWORD to enable Bluesky search. "
                "Continuing analysis with other available sources."
            )

        try:
            from atproto import Client

            client = Client()
            client.login(handle, password)

            tag_list = [t.strip() for t in hashtags.split(",") if t.strip()][:5]
            all_posts = []
            cutoff = datetime.now(timezone.utc) - timedelta(hours=48)

            # Search with main query
            search_terms = [query] + [f"#{tag}" for tag in tag_list[:3]]

            for term in search_terms:
                try:
                    response = client.app.bsky.feed.search_posts(
                        params={"q": term, "limit": 25}
                    )
                    for post in response.posts:
                        # Parse post timestamp
                        created = post.record.created_at
                        if isinstance(created, str):
                            try:
                                post_time = datetime.fromisoformat(created.replace("Z", "+00:00"))
                            except ValueError:
                                post_time = datetime.now(timezone.utc)
                        else:
                            post_time = created if created.tzinfo else created.replace(tzinfo=timezone.utc)

                        if post_time < cutoff:
                            continue

                        likes = post.like_count or 0
                        reposts = post.repost_count or 0
                        replies = post.reply_count or 0
                        engagement = likes + reposts + replies

                        post_uri = post.uri
                        # Build web URL from AT URI
                        # at://did:plc:xxx/app.bsky.feed.post/yyy -> https://bsky.app/profile/did:plc:xxx/post/yyy
                        web_url = post_uri
                        if post_uri.startswith("at://"):
                            parts = post_uri[5:].split("/")
                            if len(parts) >= 3:
                                web_url = f"https://bsky.app/profile/{parts[0]}/post/{parts[2]}"

                        text = post.record.text or ""
                        all_posts.append({
                            "author": post.author.handle,
                            "text": (text[:300] + "...") if len(text) > 300 else text,
                            "likes": likes,
                            "reposts": reposts,
                            "replies": replies,
                            "engagement": engagement,
                            "url": web_url,
                            "created": post_time.isoformat(),
                        })
                except Exception as e:
                    logger.warning("Bluesky search failed for '%s': %s", term, e)

            # Deduplicate by URL
            seen_urls = set()
            unique_posts = []
            for post in all_posts:
                if post["url"] not in seen_urls:
                    seen_urls.add(post["url"])
                    unique_posts.append(post)

            if not unique_posts:
                return f"[BLUESKY] No relevant posts found for '{query}' in the last 48 hours."

            unique_posts.sort(key=lambda p: p["engagement"], reverse=True)
            top_posts = unique_posts[:15]

            lines = [f"## Bluesky Intelligence for '{query}'\n"]
            for i, post in enumerate(top_posts, 1):
                lines.append(
                    f"{i}. **@{post['author']}**: {post['text'][:200]}\n"
                    f"   - Likes: {post['likes']} | Reposts: {post['reposts']} | Replies: {post['replies']}\n"
                    f"   - Link: {post['url']}\n"
                )

            lines.append(f"\n**Total unique posts found:** {len(unique_posts)} in the last 48 hours")
            return "\n".join(lines)

        except ImportError:
            return "[BLUESKY UNAVAILABLE] atproto library not installed. Run: uv add atproto"
        except Exception as e:
            logger.error("Bluesky search failed: %s", e)
            return (
                f"[BLUESKY ERROR] Bluesky search failed: {e}. "
                "Continuing analysis with other available sources."
            )
