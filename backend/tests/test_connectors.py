"""The LinkedIn/X and web search connectors.

Tavily treats include_domains as a ranking preference rather than a filter, and
returns articles and platform pages alongside real posts, so the connector has
to enforce both itself. Verified against live results on 18 Sep 2026.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No network calls: the search response is supplied by the test.
"""
import unittest
from unittest.mock import AsyncMock, patch

import httpx

from app.config import settings
from app.services.connectors import (list_sources, reddit, source_available, source_name,
                                     tavily_social, tavily_web)


def search_response(*urls: str) -> httpx.Response:
    # raise_for_status() needs a request attached to the response.
    return httpx.Response(200, request=httpx.Request("POST", "https://api.tavily.com/search"),
                          json={"results": [
                              {"url": url, "title": f"title for {url}", "content": "body text",
                               "published_date": None} for url in urls
                          ]})


class TavilyConnectorTests(unittest.IsolatedAsyncioTestCase):
    async def fetch(self, connector, *urls, limit=10):
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=search_response(*urls))):
            async with httpx.AsyncClient() as client:
                return await connector(client, "sharepoint migration help", limit)

    async def test_offsite_results_are_dropped_from_the_social_source(self):
        """Tavily returns YouTube and blogs even when only LinkedIn and X are asked for."""
        posts = await self.fetch(
            tavily_social,
            "https://www.linkedin.com/posts/someone_needs-help-activity-123",
            "https://www.youtube.com/watch?v=abc",
            "https://medium.com/@writer/sharepoint-migration",
        )
        self.assertEqual([p.url for p in posts],
                         ["https://www.linkedin.com/posts/someone_needs-help-activity-123"])

    async def test_published_articles_are_not_treated_as_posts(self):
        posts = await self.fetch(
            tavily_social,
            "https://www.linkedin.com/pulse/sharepoint-migrations-strategy-guide-author",
            "https://www.linkedin.com/posts/buyer_we-need-a-partner-activity-999",
        )
        self.assertEqual([p.url for p in posts],
                         ["https://www.linkedin.com/posts/buyer_we-need-a-partner-activity-999"],
                         "a /pulse/ article is vendor marketing, not someone asking for help")

    async def test_platform_pages_are_not_treated_as_posts(self):
        posts = await self.fetch(
            tavily_social,
            "https://vn.linkedin.com",
            "https://www.linkedin.com/learning/sharepoint-migrating-from-classic",
            "https://www.linkedin.com/products/vendor-migration-tool",
            "https://x.com/someprofile",
        )
        self.assertEqual(posts, [], "login screens, courses, product pages and bare profiles are not posts")

    async def test_real_posts_updates_jobs_and_tweets_are_kept(self):
        wanted = [
            "https://www.linkedin.com/posts/buyer_we-need-help-activity-1",
            "https://www.linkedin.com/feed/update/urn:li:activity:2",
            "https://ie.linkedin.com/jobs/view/project-manager-box-to-sharepoint-migration",
            "https://x.com/someone/status/3",
        ]
        posts = await self.fetch(tavily_social, *wanted)
        self.assertEqual([p.url for p in posts], wanted)

    async def test_regional_linkedin_hosts_are_labelled_linkedin(self):
        posts = await self.fetch(tavily_social, "https://ie.linkedin.com/jobs/view/a-real-job")
        self.assertEqual(posts[0].platform, "LinkedIn (public post)")

    async def test_x_and_twitter_share_one_label(self):
        posts = await self.fetch(tavily_social, "https://x.com/a/status/1", "https://twitter.com/b/status/2")
        self.assertEqual({p.platform for p in posts}, {"X / Twitter"})

    async def test_the_social_source_asks_for_extra_results_to_filter_from(self):
        """Filtering locally is only useful if enough candidates were requested."""
        with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=search_response())) as post:
            async with httpx.AsyncClient() as client:
                await tavily_social(client, "query", 5)
        payload = post.await_args.kwargs["json"]
        self.assertEqual(payload["include_domains"], ["linkedin.com", "x.com", "twitter.com"])
        self.assertGreater(payload["max_results"], 5)
        self.assertLessEqual(payload["max_results"], 20, "Tavily rejects very large result counts")

    async def test_the_web_source_keeps_any_domain(self):
        """Open web search is where community questions and buyer pages come from."""
        urls = ["https://www.reddit.com/r/sharepoint/comments/1/help", "https://forum.example.com/thread/2"]
        posts = await self.fetch(tavily_web, *urls)
        self.assertEqual([p.url for p in posts], urls)

    async def test_the_limit_is_respected_after_filtering(self):
        posts = await self.fetch(
            tavily_social,
            *[f"https://www.linkedin.com/posts/person{i}_activity-{i}" for i in range(9)],
            limit=3,
        )
        self.assertEqual(len(posts), 3)


class RedditRouteTests(unittest.IsolatedAsyncioTestCase):
    """Reddit refuses unauthenticated API access, so the source has two routes.

    Verified 20 Sep 2026: the API returns 403 without credentials and the public feed
    returns 429 after a couple of requests, so web search is the keyless route.
    """

    async def fetch_without_credentials(self, *urls, limit=10):
        with patch.object(settings, "reddit_client_id", ""), \
             patch.object(settings, "reddit_client_secret", ""), \
             patch.object(settings, "tavily_api_key", "test-key"), \
             patch("httpx.AsyncClient.post", new=AsyncMock(return_value=search_response(*urls))) as post:
            async with httpx.AsyncClient() as client:
                return await reddit(client, "sharepoint consultant", limit), post

    async def test_without_credentials_threads_come_through_web_search(self):
        posts, post = await self.fetch_without_credentials(
            "https://www.reddit.com/r/sharepoint/comments/1/seeking_a_sharepoint_consultant",
            "https://www.reddit.com/r/PowerApps/comments/2/hiring_a_power_apps_developer",
        )
        self.assertEqual(post.await_args.kwargs["json"]["include_domains"], ["reddit.com"])
        self.assertEqual([p.platform for p in posts],
                         ["Reddit r/sharepoint (via web search)", "Reddit r/PowerApps (via web search)"])
        self.assertTrue(all(p.extra["kind"] == "forum" for p in posts))

    async def test_the_label_never_claims_more_than_the_route_delivers(self):
        """A thread found through a search engine is not a thread read from Reddit."""
        posts, _ = await self.fetch_without_credentials("https://www.reddit.com/comments/3/no_subreddit_here")
        self.assertEqual(posts[0].platform, "Reddit (via web search)")

    async def test_pages_that_are_not_reddit_are_dropped(self):
        posts, _ = await self.fetch_without_credentials(
            "https://www.reddit.com/r/sharepoint/comments/1/real_thread",
            "https://medium.com/@writer/reddit-sharepoint-roundup",
        )
        self.assertEqual([p.url for p in posts], ["https://www.reddit.com/r/sharepoint/comments/1/real_thread"])


class SourceAvailabilityTests(unittest.TestCase):
    def test_reddit_is_offered_when_either_route_is_configured(self):
        with patch.object(settings, "reddit_client_id", ""), patch.object(settings, "tavily_api_key", "test-key"):
            self.assertTrue(source_available("reddit"))
            self.assertEqual(source_name("reddit"), "Reddit threads (via web search)")
        with patch.object(settings, "reddit_client_id", "id"), patch.object(settings, "tavily_api_key", ""):
            self.assertTrue(source_available("reddit"))
            self.assertEqual(source_name("reddit"), "Reddit", "credentials mean the real API is used")

    def test_reddit_is_locked_when_neither_route_is_configured(self):
        with patch.object(settings, "reddit_client_id", ""), patch.object(settings, "tavily_api_key", ""):
            self.assertFalse(source_available("reddit"))
            row = next(s for s in list_sources() if s["id"] == "reddit")
            self.assertEqual(row["requires"], "REDDIT_CLIENT_ID")


if __name__ == "__main__":
    unittest.main()
