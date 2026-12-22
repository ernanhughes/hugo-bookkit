"""Review carousel: fixture-site build tests.

Builds a temporary consumer site (module replace => this repo) with dated
books, posts, solutions and products, then checks the reusable shortcode's
collection rules, metadata reuse, static fallback and asset wiring.
"""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReviewCarouselTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.site = Path(cls.temp.name)
        cls.write("go.mod", "module example.com/reviewcarousel\n\ngo 1.23.0\nrequire github.com/ernanhughes/hugo-bookkit v0.0.0\nreplace github.com/ernanhughes/hugo-bookkit => %s\n" % ROOT.as_posix())
        cls.write("hugo.toml", """baseURL = "https://example.org/library/"
title = "Review carousel fixture"
disableKinds = ["taxonomy", "term", "rss"]
[module]
  [[module.imports]]
    path = "github.com/ernanhughes/hugo-bookkit"
[params.bookkit]
  brandLabel = "Fixture"
""")
        cls.write("static/images/post/demo.svg", "<svg xmlns='http://www.w3.org/2000/svg' width='16' height='9'><title>Post thumbnail</title></svg>")
        cls.write("static/images/app.svg", "<svg xmlns='http://www.w3.org/2000/svg' width='16' height='9'><title>Application image</title></svg>")

        cls.write("content/books/alpha/_index.md", """+++
title = "Alpha Fiction"
date = 2026-02-01
description = "An invented world, explicitly classified as fiction."
book_type = "fiction"
publication_status = "published"
+++

Alpha book body.
""")
        cls.write("content/books/alpha/cover.svg", "<svg xmlns='http://www.w3.org/2000/svg' width='20' height='30'><title>Alpha cover</title></svg>")
        cls.write("content/books/beta/_index.md", """+++
title = "Beta Nonfiction"
date = 2026-03-01
description = "A technical book with no fiction marker."
publication_status = "published"
+++

Beta book body.
""")
        cls.write("content/books/gamma/_index.md", """+++
title = "Gamma Undated"
description = "No date, so no year bucket."
+++

Gamma book body.
""")
        cls.write("content/books/delta/_index.md", """+++
title = "Delta Last Year"
date = 2025-06-01
description = "Published last year."
+++

Delta book body.
""")

        cls.write("content/post/first.md", """+++
title = "First Post"
date = 2026-04-01
description = "A dated post with a thumbnail."
thumbnail = "/images/post/demo.svg"
+++

First post body.
""")
        cls.write("content/post/second.md", """+++
title = "Second Post"
date = 2025-04-01
description = "Last year's post."
+++

Second post body.
""")
        cls.write("content/post/empty.md", """+++
title = "Empty Post"
date = 2026-05-01
+++
""")
        cls.write("content/post/excluded.md", """+++
title = "Excluded Post"
date = 2026-05-02
bookkit_review_exclude = true
+++

This page opts out.
""")

        cls.write("content/solutions/one.md", """+++
title = "Solution One"
date = 2026-06-01
description = "Short solution description."
lead = "A longer lead used in preference to the description."
+++

Solution body.
""")
        cls.write("content/solutions/old.md", """+++
title = "Old Solution"
date = 2025-06-01
description = "Last year's solution."
+++

Old solution body.
""")
        cls.write("content/products/tool/_index.md", """+++
title = "Tool Product"
date = 2026-07-01
image = "/images/app.svg"
+++

Product body with a screenshot path in front matter.
""")

        cls.write("layouts/_default/single.html", "{{ define \"main\" }}{{ .Content }}{{ end }}")
        cls.write("layouts/_default/list.html", "{{ define \"main\" }}{{ .Content }}{{ end }}")

        cls.write("content/post/review-demo.md", """+++
title = "Review Demo"
date = 2026-12-20
+++

Intro paragraph.

{{< review-carousel year="2026" type="fiction" >}}

{{< review-carousel year="2026" type="nonfiction" >}}

{{< review-carousel year="2026" type="posts" >}}

{{< review-carousel year="2026" type="applications" >}}

{{< review-carousel year="2026" type="posts" title="Latest few" limit="1" >}}

{{< review-carousel year="2030" type="posts" >}}
""")
        cls.pages, cls.log = cls.build("normal")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @classmethod
    def write(cls, relpath, body):
        target = cls.site / relpath
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")

    @classmethod
    def build(cls, name):
        dest = cls.site / name
        run = subprocess.run(
            [os.environ.get("HUGO_BINARY", "hugo"), "--source", str(cls.site), "--destination", str(dest)],
            capture_output=True, text=True, check=True,
        )
        pages = {
            p.relative_to(dest).as_posix(): p.read_text(encoding="utf-8")
            for p in dest.rglob("*") if p.suffix in (".html", ".js", ".css")
        }
        return pages, run.stdout + run.stderr

    @property
    def review(self):
        return self.pages["post/review-demo/index.html"]

    def carousel(self, html, title):
        start = html.index(f'>{title}</h2>')
        end = html.find("<section", start)
        return html[start:end if end != -1 else None]

    def test_fiction_and_nonfiction_are_explicit(self):
        fiction = self.carousel(self.review, "Fiction books")
        nonfiction = self.carousel(self.review, "Nonfiction books")
        self.assertIn("Alpha Fiction", fiction)
        self.assertNotIn("Beta Nonfiction", fiction)
        self.assertIn("Beta Nonfiction", nonfiction)
        self.assertNotIn("Alpha Fiction", nonfiction)
        self.assertNotIn("Gamma Undated", nonfiction)
        self.assertNotIn("Delta Last Year", nonfiction)

    def test_posts_use_dates_and_skip_empty_and_self(self):
        posts = self.carousel(self.review, "Blog posts")
        self.assertIn("First Post", posts)
        self.assertNotIn("Second Post", posts)
        self.assertNotIn("Empty Post", posts)
        self.assertNotIn("Excluded Post", posts)
        self.assertNotIn("Review Demo", posts)
        self.assertIn("1 total", posts)

    def test_applications_combine_solutions_and_products(self):
        apps = self.carousel(self.review, "Applications")
        self.assertIn("Solution One", apps)
        self.assertIn("Tool Product", apps)
        self.assertNotIn("Old Solution", apps)
        self.assertIn("2 total", apps)

    def test_metadata_is_reused(self):
        fiction = self.carousel(self.review, "Fiction books")
        self.assertIn("An invented world", fiction)
        self.assertIn("Feb 1, 2026", fiction)
        self.assertIn('href="/library/books/alpha/"', fiction)
        self.assertIn('src="/library/books/alpha/cover.svg"', fiction)
        posts = self.carousel(self.review, "Blog posts")
        self.assertIn('src="/library/images/post/demo.svg"', posts)
        apps = self.carousel(self.review, "Applications")
        self.assertIn("A longer lead", apps)
        self.assertIn('src="/library/images/app.svg"', apps)

    def test_limit_and_empty_state(self):
        limited = self.carousel(self.review, "Latest few")
        self.assertIn("First Post", limited)
        self.assertIn("1 total", limited)
        # The 2030 carousel is the last one and shares its title with the first.
        tail = self.review[self.review.rindex(">Blog posts</h2>"):]
        self.assertIn("Nothing published in this category in 2030.", tail)
        self.assertIn("0 total", tail)

    def test_static_fallback_and_accessible_controls(self):
        self.assertIn("bookkit-carousel__track", self.review)
        self.assertIn('tabindex="0"', self.review)
        self.assertIn('aria-roledescription="carousel"', self.review)
        self.assertIn('aria-roledescription="slide"', self.review)
        self.assertIn('aria-live="polite"', self.review)
        self.assertIn("Swipe, scroll or use the arrow keys", self.review)
        css = (ROOT / "assets/css/bookkit-carousel.css").read_text(encoding="utf-8")
        self.assertIn("scroll-snap-type: x mandatory", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn(".bookkit-carousel.is-enhanced .bookkit-carousel__controls", css)
        self.assertIn('rel="stylesheet"', self.review)
        self.assertIn("bookkit-carousel", self.review)

    def test_book_covers_use_list_thumbnail_size(self):
        css = (ROOT / "assets/css/bookkit-carousel.css").read_text(encoding="utf-8")
        self.assertIn("--bookkit-carousel-media-width: 7.5rem", css)
        self.assertIn("--bookkit-carousel-media-width: 5rem", css)
        self.assertIn("aspect-ratio: 2 / 3", css)

    def test_javascript_is_progressive_and_has_no_autoplay(self):
        script = next(value for key, value in self.pages.items() if "bookkit-carousel." in key and key.endswith(".js"))
        for token in ("ArrowLeft", "ArrowRight", "scrollTo", "aria-current", "is-enhanced", "data-bookkit-carousel-ready"):
            self.assertIn(token, script)
        for token in ("setInterval", "setTimeout", "autoplay", "innerHTML"):
            self.assertNotIn(token, script)

    def test_assets_are_emitted_idempotently(self):
        self.assertEqual(self.review.count("data-bookkit-carousel-track"), 5)
        script_sources = re.findall(r'<script src="([^"]*bookkit-carousel[^"]*)"', self.review)
        self.assertGreaterEqual(len(script_sources), 1)
        self.assertEqual(len(set(script_sources)), 1)
        stylesheet_hrefs = re.findall(r'<link rel="stylesheet" href="([^"]*bookkit-carousel[^"]*)"', self.review)
        self.assertGreaterEqual(len(stylesheet_hrefs), 1)
        self.assertEqual(len(set(stylesheet_hrefs)), 1)

    def test_deterministic_rebuild(self):
        again, _ = self.build("repeat")
        self.assertEqual(again["post/review-demo/index.html"], self.review)

    def test_no_build_warnings(self):
        self.assertNotIn("WARN", self.log)


if __name__ == "__main__":
    unittest.main()
