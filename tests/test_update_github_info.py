import json
import unittest

from scripts.update_github_info import (
    AWESOME_COPILOT_API,
    BLOG_FEED,
    CHANGELOG_FEED,
    build_page,
)


BLOG = b"""<?xml version="1.0"?>
<rss><channel><item>
  <title>New &lt;strong&gt;GitHub&lt;/strong&gt; feature</title>
  <link>https://github.blog/2026/12/27/new-feature/</link>
  <description><![CDATA[<p>A practical update for developers.</p>]]></description>
  <pubDate>Sun, 27 Dec 2026 10:00:00 +0000</pubDate>
</item></channel></rss>"""

CHANGELOG = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom"><entry>
  <title>Actions improvement</title>
  <link href="https://github.blog/changelog/2026/12/27/actions/"/>
  <summary>Less repetitive automation.</summary>
  <updated>2026-12-27T11:00:00Z</updated>
</entry></feed>"""

AWESOME = json.dumps(
    [
        {
            "name": "weekly-report.md",
            "type": "file",
            "html_url": "https://github.com/github/awesome-copilot/blob/main/workflows/weekly-report.md",
        }
    ]
).encode()


class UpdateGithubInfoTests(unittest.TestCase):
    def test_builds_source_attributed_markdown_deterministically(self):
        responses = {
            BLOG_FEED: BLOG,
            CHANGELOG_FEED: CHANGELOG,
            f"{AWESOME_COPILOT_API}?ref=main": AWESOME,
        }
        page = build_page(lambda url: responses[url])

        self.assertIn("### New GitHub feature", page)
        self.assertIn("A practical update for developers.", page)
        self.assertIn("Source: [GitHub Blog]", page)
        self.assertIn("Source: [GitHub Changelog]", page)
        self.assertIn("Source: [Awesome Copilot]", page)
        self.assertEqual(page, build_page(lambda url: responses[url]))

    def test_rejects_feed_links_outside_source_domain(self):
        malicious_feed = BLOG.replace(
            b"https://github.blog/2026/12/27/new-feature/",
            b"https://example.com/not-github/",
        )
        responses = {
            BLOG_FEED: malicious_feed,
            CHANGELOG_FEED: CHANGELOG,
            f"{AWESOME_COPILOT_API}?ref=main": AWESOME,
        }

        with self.assertRaisesRegex(ValueError, "Unexpected source URL"):
            build_page(lambda url: responses[url])

    def test_rejects_non_https_source_links(self):
        insecure_feed = BLOG.replace(
            b"https://github.blog/2026/12/27/new-feature/",
            b"http://github.blog/2026/12/27/new-feature/",
        )
        responses = {
            BLOG_FEED: insecure_feed,
            CHANGELOG_FEED: CHANGELOG,
            f"{AWESOME_COPILOT_API}?ref=main": AWESOME,
        }

        with self.assertRaisesRegex(ValueError, "Unexpected source URL"):
            build_page(lambda url: responses[url])

    def test_propagates_missing_source_failure(self):
        def fail_on_changelog(url):
            if url == CHANGELOG_FEED:
                raise RuntimeError("source unavailable")
            return BLOG

        with self.assertRaisesRegex(RuntimeError, "source unavailable"):
            build_page(fail_on_changelog)


if __name__ == "__main__":
    unittest.main()
