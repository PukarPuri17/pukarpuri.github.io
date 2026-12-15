# Pukar Puri: Portfolio

Personal portfolio site, live at **[pukarpuri17.github.io](https://pukarpuri17.github.io)**.

I'm a Computer Science graduate from St. Cloud State University (December 2026), looking for entry-level software, data, QA or IT support roles anywhere in the U.S.

## What's on the site

- **Case studies:** the job application tracker (live app, N+1 fix, load test, resume matching), a Redis-compatible
  server in Java, the H-1B sponsor pipeline and dashboard, and the QA suite that tests the tracker. Each shows what
  was measured, with the numbers taken from that project's README.
- **More projects:** retail sales analysis, an email A/B test, a Windows Server domain lab and an encrypted chat server
- **Background:** education, work and the tools used in these projects
- **Resumes:** a general PDF plus one per role

## Built with

Plain HTML and one stylesheet (`site.css`), with no frameworks and no JavaScript. Public Sans from Google Fonts.
Hosted on GitHub Pages.

- Responsive down to phone width; light and dark follow the system setting
- Accessible: skip link, a native `<details>` resume menu that works with the keyboard, real headings and table headers
- Screenshots in `img/` are WebP captures of the real projects

## Structure

- `index.html`: the home page
- `software.html`, `data-analyst.html`, `data-engineer.html`, `qa.html`, `it-support.html`: one page per role, each with its own projects and resume
- `cards/`: one file per project; its first line lists the pages it appears on
- `resumes/`: the resume PDF for each role
- `build_roles.py`: rebuilds the home page's "More projects" list and the role pages from `cards/`

## Adding a project

1. Copy a file in `cards/` to `cards/<project>.html` and edit it.
2. Set its first line to the pages it belongs on, for example `<!-- roles: home data-analyst data-engineer -->`.
3. Run `python build_roles.py`, then commit.
