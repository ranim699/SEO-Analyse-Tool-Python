# SEO Analyzer (Python, Tkinter)

> Desktop program that checks a website for SEO factors and shows how it looks on Google, Facebook and Twitter.

## Origin

Based on a repository by [ranim699](https://github.com/ranim699).

## What it does

You enter a URL. The program downloads the page, checks title, meta description, headings, images (alt texts), links and structured data, lists problems and can save the report as JSON.

## Tech stack

| Technology | Used for |
|---|---|
| Python | Programming language. |
| Tkinter | Desktop user interface with tabs (included with Python). |
| requests | Downloads the website. |
| BeautifulSoup | Parses the HTML to find elements. |
| Pillow | Shows images. |

## Project structure

| Path | Content |
|---|---|
| `main.py` | Everything in one file (about 1,000 lines). |
| `class SEOAnalyzer` | The actual analysis (`analyze_title`, `analyze_images`, ...). |
| `classes *Preview` | Previews for Google, Facebook and Twitter. |
| `class SEOAnalyzerGUI` | The window. |

## How to run

1. Run `pip install -r requirements.txt`.
2. Run `python main.py`.
3. Enter a URL and click *Analyze SEO*.

## Key concepts

- HTTP requests and HTML structure.
- OOP: one class per task, methods return dictionaries.
- Threads, so the window does not freeze during the analysis.
- SEO basics – relevant for digital business and online marketing.

## Known issues

- One very long file – hard to keep track of.

## Ideas for improvements

- Split the code into modules (`analyzer.py`, `gui.py`).
- Calculate a score (0–100) and export the report as PDF or CSV.
- Compare several URLs (e.g. your own site vs. a competitor).

## My changes

- _(describe here what you built or improved yourself)_
