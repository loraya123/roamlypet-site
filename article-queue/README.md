# Scheduled articles

Add one JSON file per article in this folder. Use a different Wednesday for each article. Articles appear on the website at or after 10:00 Asia/Shanghai on the specified date. GitHub can queue scheduled runs past their nominal start time.

Template for a manuscript (save as a .json file):

```json
{
  "publish_on": "2026-12-09",
  "slug": "example-article",
  "title": "Article title",
  "description": "A short description of the article.",
  "paragraphs": ["First paragraph.", "Second paragraph."]
}
```

Keep published manuscripts here so later deployments continue to include them. The repository is public, so queued manuscripts can be read on GitHub before their scheduled website publication. The Pages deployment does not serve the queue directory.
