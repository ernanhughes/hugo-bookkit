# Review carousel

`review-carousel` is a reusable, static-first carousel for annual reviews,
book-series pages, monthly summaries and application showcases. It collects
real Hugo pages from the site's own content records; it does not carry a
separate list of titles, dates or images to maintain.

## Usage

```gohtml
{{< review-carousel year="2026" type="fiction" >}}
{{< review-carousel year="2026" type="nonfiction" >}}
{{< review-carousel year="2026" type="posts" >}}
{{< review-carousel year="2026" type="applications" >}}
```

## Parameters

| Parameter | Default | Meaning |
|---|---|---|
| `year` | current year | Four-digit year used to filter page dates. |
| `type` | `books` | `fiction`, `nonfiction`, `books`, `posts` or `applications`. Any other value is treated as a section name. |
| `section` | – | Comma-separated section names, overriding `type` for collection. |
| `title` | type label | Heading override. |
| `limit` | `0` (all) | Maximum number of items. |
| `order` | `date-desc` | `date-desc`, `date-asc` or `title`. |
| `includeEmpty` | `false` | Keep pages with no body text. |

## What each type collects

- `fiction` and `nonfiction`: book section pages below `books`.
- `posts`: regular pages in the `post` section.
- `applications`: regular pages and sections in `solutions` and `products`.

Pages are filtered by the year of `date` (falling back to `publishDate`),
deduplicated by permalink, and sorted newest first by default. The page that
contains the shortcode is excluded, as are empty pages and pages with
`bookkit_review_exclude = true`.

## Metadata reused

| Display | Source |
|---|---|
| Title | `title` |
| Link | page permalink |
| Date | `date` or `publishDate` |
| Description | `description`, then type-specific fields (`subtitle`, `lead`) and the page summary |
| Image | Book: the shared BookKit cover resolver. Other pages: `thumbnail`, `image`, `cover`, `cover_image`, `screenshot`, `og_image`, `featured_image`, then a matching page resource. |

Books are classified as fiction when metadata says so:

```toml
fiction = true
# or
book_type = "fiction"
# or a matching category, tag, genre, series or keyword:
categories = ["Fiction"]
```

`nonfiction = true` wins over an inferred fiction term. Unmarked books are
nonfiction.

## Behaviour

- Every slide is present in the HTML. Without JavaScript the track is a
  native horizontal scroller with scroll snapping, so all items remain
  reachable.
- JavaScript adds previous/next buttons, a position indicator, and
  `ArrowLeft`, `ArrowRight`, `Home` and `End` navigation. It never advances
  automatically.
- Touch and trackpad scrolling use the browser's native gesture handling.
- Images use `loading="lazy"` and `decoding="async"`.
- Book covers are contained in a fixed media box, preserving their aspect
  ratio. Post and application images use a 16:9 crop.
- Controls are real buttons with labels; the track is focusable; the position
  indicator is a polite live region.
- `prefers-reduced-motion` disables smooth scrolling.

## Assets

The shortcode inlines `assets/css/bookkit-carousel.css` once per page and emits
one fingerprinted `assets/js/bookkit-carousel.js` script. A consuming site can
override either asset by placing a file with the same path in its own
`assets/` directory.
