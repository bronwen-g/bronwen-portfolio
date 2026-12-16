# Personal portfolio

A calm, editorial-style portfolio generated as a static website. It uses plain HTML, CSS, JavaScript, and Python's standard library: no database, paid hosting, package installation, or server is required. Each published item has a shareable page, and GitHub Actions rebuilds and deploys the site to GitHub Pages when `main` changes.

The portfolio features Bronwen Goodsmith’s research, writing and podcast. The example coding project is unpublished.

## Publish with GitHub Pages

1. In this repository, open **Settings → Pages**.
2. Under **Build and deployment**, choose **GitHub Actions** as the source.
3. Open the **Actions** tab and allow workflows if GitHub asks. The `Build and deploy portfolio` workflow runs on commits to `main`.
4. When it completes, your site is available at `https://bronwen-g.github.io/bronwen-portfolio/`.

The workflow builds the files in `dist/` and deploys only that generated site. The builder detects the repository name and sets the correct base path, so links work under GitHub Pages' repository subdirectory.

You can make all content changes in GitHub's website: navigate to a file or folder, choose **Add file → Create new file** or **Upload files**, edit, and commit to `main`. Every commit is a new public version of the repository.

## Change your name and introduction

Open `profile/profile.json`, choose **Edit**, and replace the example values. The name, role, introduction, short summary, location, email, LinkedIn, GitHub, CV path, portrait path, and optional social preview image are all managed there. Keep empty values as `""` to hide optional details. A default editorial social preview image is included; set `social_image` to a repository-relative image path to use your own.

To add your biography, replace the prompts in `profile/about.md`. Add education, experience, skills, and academic interests or career ambitions to `profile/education.md`, `profile/experience.md`, `profile/skills.md`, and `profile/interests.md`. Optional profile sections disappear automatically when their files contain no rendered content. Basic Markdown headings, paragraphs, bullets, emphasis, inline code, and links are supported.

## Add a profile picture or CV

The simplest option is to [upload a single portrait](https://github.com/bronwen-g/bronwen-portfolio/upload/main/assets/portrait) as JPG, PNG or WebP. Leave the headshot setting empty for automatic detection. To specify an image or add a CV, follow these steps.

1. Open `assets/images/` or `assets/documents/`, then choose **Add file → Upload files**.
2. Upload a small, web-optimised portrait such as `assets/images/portrait.jpg`. Put your CV in `assets/documents/cv.pdf`.
3. Set `"headshot": "assets/images/portrait.jpg"` and `"headshot_alt": "Portrait of Your Name"` in `profile/profile.json`.
4. Set `"cv": "assets/documents/cv.pdf"` to show the CV download link.

Only referenced profile files are copied to the deployed site. Use an accessible alternative-text description for your portrait.

## Add academic work

Upload a PDF into `content/academic-papers/`. The build automatically discovers it and uses its filename as the default title. To customise the entry, create a Markdown file beside it with the same base name. For example, `content/academic-papers/example-study.pdf` can have `content/academic-papers/example-study.md`.

Copy this template into that sidecar Markdown file and edit the values:

```markdown
---
title: "Your paper title"
description: "A short abstract or description."
date: "2025-03-20"
category: "Academic paper"
subject: "Your subject"
institution: "University or institution"
grade: ""
tags: [research methods, topic]
keywords: [search terms, alternate phrase]
thumbnail: "assets/images/paper-cover.jpg"
file: ""
external_link: ""
featured: false
order: 10
published: true
---

Add a longer abstract, context, or notes here. This content appears on the paper's individual page.
```

The PDF file is used automatically, so you can leave `file` empty. The page includes a responsive PDF reader and a download link. `grade` is optional; leave it blank if you do not want to display a mark. Use `published: false` to exclude an item and its attached files from the generated site.

## Add a podcast

Upload an MP3, M4A, WAV, or OGG file to `content/podcasts/`; the file name becomes the title unless you add a matching `.md` sidecar. For large audio, use a public direct audio URL or a Spotify episode URL instead of uploading the media, and set it as `external_link`.

```markdown
---
title: "Episode title"
description: "What listeners will hear."
date: "2025-03-20"
category: "Podcast"
subject: "Topic"
tags: [conversation, research]
thumbnail: "assets/images/episode-cover.jpg"
file: ""
external_link: ""
transcript: "content/podcasts/episode-transcript.md"
featured: false
order: 10
published: true
---

Add episode notes or context here.
```

For an external podcast page, paste its URL into `external_link`. Spotify links are embedded; direct MP3/M4A/WAV/OGG links are played in the audio player. A transcript Markdown file is optional.

## Add a video

For YouTube or Vimeo, create a Markdown file in `content/videos/` and set `external_link` to the video URL. You can also upload an MP4 or WebM beside the Markdown file. For large files, use a YouTube/Vimeo link or a direct hosted video URL.

```markdown
---
title: "Video title"
description: "A concise description of the talk or film."
date: "2025-03-20"
category: "Video"
subject: "Topic"
tags: [lecture, topic]
thumbnail: "assets/images/video-still.jpg"
file: ""
external_link: "https://youtu.be/VIDEO_ID"
documents: "assets/documents/slides.pdf|Presentation slides"
featured: false
order: 10
published: true
---

Add context, a summary, or credits here.
```

For a local video, upload `content/videos/my-talk.mp4` and set `file: ""` (the adjacent file is discovered automatically). A YouTube/Vimeo URL is embedded; an external direct MP4/WebM/MOV URL is played as video. `documents` accepts comma-separated `path|Link title` values.

## Showcase a coding project

Create a Markdown file inside `content/coding-projects/`, such as `content/coding-projects/data-notebook.md`. Include project details in the body and metadata at the top:

```markdown
---
title: "Project name"
description: "One-sentence overview."
date: "2025-03-20"
category: "Coding project"
subject: "Data analysis"
tags: [Python, visualisation]
thumbnail: "assets/images/project-screenshot.png"
external_link: "https://github.com/your-name/project"
featured: true
order: 1
published: true
---

## The problem
What problem or question did you want to address?

## My approach
How did you work through it? What technologies did you use?

## Results and lessons
What did you build, learn, or change as a result?
```

Link to a live demonstration with `external_link` if useful. You may instead upload a screenshot or demo video and reference it with `thumbnail` or `file`. The example project currently in this folder is only a design demonstration—replace it or set `published: false`.

## Add other work or a new category

Put articles, presentations, certificates, research projects, case studies, or other Markdown entries in `content/other-work/`. To add a category, create a folder under `content/` (for example `content/presentations/`) and upload files there. It is discovered automatically and appears as a searchable/filterable category. For Markdown entries, put the metadata at the top of the entry; for PDF/audio/video files, add an optional sibling `.md` file with the same filename stem.

Use the common metadata keys:

```yaml
title: "Title shown on the site"
description: "Short summary"
date: "YYYY-MM-DD"
category: "Display category"
subject: "Filter subject"
institution: "Optional institution"
grade: ""
tags: [tag one, tag two]
keywords: [additional, search, terms]
thumbnail: "assets/images/example.jpg"
file: ""
external_link: ""
featured: false
order: 10
published: true
```

`title` falls back to the filename. A new supported file without a sidecar is published by default; add a sidecar with `published: false` to keep it out of the generated site. Set `featured: true` to place it in the featured area on the home page. Lower `order` values appear first among featured items; use unique values to set their order. The regular archive is ordered by category and date.

The build recognises PDF, Markdown, MP3, M4A, WAV, OGG, MP4, WebM, MOV, PNG, JPG/JPEG, WebP, and GIF files. Thumbnail and supporting-document paths are repository-relative.

## Hide or remove work

- **Hide but keep it in the repository:** edit the entry's sidecar or Markdown frontmatter and set `published: false`. It and its referenced media are omitted from the generated Pages artifact.
- **Remove it:** delete the entry file and its sidecar using GitHub's file menu. Commit the change; the next deployment removes it from the site.
- **Unfeature it:** set `featured: false`.

**Important privacy note:** this repository is public. Files committed to a public repository—including unpublished PDFs, audio, video, and prior versions in Git history—can still be accessed independently of the website. `published: false` only removes the file from the generated website; it does not make the repository copy private or erase Git history. Do not commit sensitive or confidential material.

## Customise the appearance

Edit `styles.css` to change the colour tokens, typography, spacing, and responsive layouts. The portfolio uses a warm ivory palette, deep navy text, restrained burgundy accents, serif display headings, and system-friendly sans-serif body text. `index.html` controls the home page structure. The site respects reduced-motion preferences and includes a keyboard skip link.

## Custom domain

1. Configure your domain's DNS records as described in GitHub's Pages documentation, then set the domain under **Settings → Pages → Custom domain**.
2. Add a repository **Actions variable** named `SITE_URL` with the full HTTPS origin, for example `https://portfolio.example.com`.
3. If you need a `CNAME` file, create `CNAME` in the repository root or `assets/CNAME` with your domain. The build copies it to the deployed site; the Pages custom-domain setting can also manage this file.

Setting `SITE_URL` makes the build use the domain root for asset links and canonical URLs. Remove the variable to return to the default `https://bronwen-g.github.io/bronwen-portfolio/` deployment path.

## Build locally (optional)

With Python 3.9 or later, run:

```sh
python3 scripts/build.py --repository bronwen-g/bronwen-portfolio
```

The generated site is written to `dist/`. No third-party Python or JavaScript dependencies are used.
