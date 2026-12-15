# Pukar Puri: Portfolio

Personal portfolio site, live at **[pukarpuri17.github.io](https://pukarpuri17.github.io)**.

I'm a Computer Science graduate from St. Cloud State University (December 2026), open to software development, data, QA and IT roles. Open to relocation anywhere in the U.S.

## What's on the site

- **Experience:** student supervisor in campus dining with Chartwells (Compass Group), and part-time concessions with Sodexo
- **Projects:** including the [LLM Code Review Assistant](https://github.com/PukarPuri17/llm-code-reviewer), [SecureChat](https://github.com/PukarPuri17/securechatsystem) and a soccer match prediction engine
- **Skills and education:** B.S. Computer Science, relevant coursework and tools
- **Resume:** downloadable PDF

## Built with

Plain HTML, CSS, and JavaScript, with no frameworks or build step. Hosted on GitHub Pages.

- Responsive layout down to phone width
- Light and dark themes (follows the system setting, with a manual toggle)
- Accessible navigation: skip link, keyboard-friendly menu, reduced-motion support

## Structure

- `index.html`: the home page
- `software.html`, `data-analyst.html`, `data-engineer.html`, `qa.html`, `it-support.html`: one page per role, each with its own projects and resume
- `cards/`: one file per project; its first line lists the pages it appears on
- `resumes/`: the resume PDF for each role
- `build_roles.py`: rebuilds the home page's project grid and the role pages from `cards/`

## Adding a project

1. Copy a file in `cards/` to `cards/<project>.html` and edit it.
2. Set its first line to the pages it belongs on, for example `<!-- roles: home data-analyst data-engineer -->`.
3. Run `python build_roles.py`, then commit.
