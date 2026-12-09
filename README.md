# AuxAir Southeast

Static website for Coast Guard Auxiliary aviation in the Southeast region. It replaces the previous Google Site at <https://sites.google.com/view/auxair-d07/home>.

The site is plain HTML, CSS, and a small amount of JavaScript. There is no build step. GitHub Pages will serve it from <https://joeego1-dotcom.github.io/auxair-se/> after the deploy workflow is enabled. Paths are relative, so the same files also work at the root of a custom domain.

No open-source license has been chosen yet.

## Preview on your computer

The document lists are loaded from `data/documents.json`. Opening an HTML file directly (`file://`) will not show those lists. Use a small local web server.

### Windows (PowerShell)

```powershell
git clone https://github.com/joeego1-dotcom/auxair-se.git
cd auxair-se
git checkout cursor/auxair-southeast-site-fab9
py -m http.server 8080
```

If `py` is not recognized, install Python from [python.org](https://www.python.org/downloads/) (check “Add python.exe to PATH”), open a new PowerShell window, and run:

```powershell
python -m http.server 8080
```

Then open <http://localhost:8080/>. Stop the server with Ctrl+C.

After this branch is merged, use `git checkout main` instead of the feature branch name above.

### macOS or Linux

```bash
git clone https://github.com/joeego1-dotcom/auxair-se.git
cd auxair-se
git checkout cursor/auxair-southeast-site-fab9
python3 -m http.server 8080
```

Open <http://localhost:8080/>.

## Edit a page

Each page is a folder with an `index.html`, except the home page, which is `index.html` at the root.

| Page | File |
| --- | --- |
| Home | `index.html` |
| New to AuxAir | `new-to-auxair/index.html` |
| Training & qualifications | `training/index.html` |
| Forms & currency | `forms-currency/index.html` |
| Operations & comms | `operations/index.html` |
| Air Stations | `air-stations/index.html` |
| Events & briefings | `events/index.html` |
| Library | `library/index.html` |
| FAQs and how-to | `help/index.html` |
| Policy and reference | `policy/index.html` |
| Contact | `contact/index.html` |
| Report a problem | `report/index.html` |

Change the words in that file and commit. Keep one `h1` per page. The header and footer are copied on every page; if you rename a section, update the nav on each page (search for `nav-list`).

Do not add personal email addresses. Do not add DHS or Coast Guard seals, flags, or official logos.

## Add or change a document

Edit `data/documents.json`. The library and the section pages read this file in the browser. Copy an existing object, give it a new `id`, and fill in the fields:

| Field | Meaning |
| --- | --- |
| `id` | Short unique name, letters, numbers, and hyphens. Used by `data-doc` links in the how-to pages. |
| `title` | The label visitors see. Keep the file’s real title, even when it still says D7. |
| `categories` | One or more of `new-to-auxair`, `training`, `forms`, `operations`, `events`, `policy`, `help`. The document shows on each of those section pages and in the library. |
| `url` | Full `https://` link. |
| `version` | Revision or manual number, or `""` if the file has none. |
| `date` | `YYYY-MM-DD`, `YYYY-MM`, or `YYYY`. Use `""` when the file has no date. Do not guess a day. |
| `type` | `PDF`, `Web page`, `Video`, `Folder`, or `Form`. |
| `featured` | `true` to also show it under What’s new on the home page. |
| `flags` | Any of `needs-update`, `generic-wow`, `sign-in`, `fragile`. Use `[]` when none apply. |
| `note` | One or two sentences shown under the title. Use `""` if there is nothing to add. |
| `embed` | Optional iframe URL. Used for the currency form and the 2025 D-Train folder. Otherwise `""`. |
| `legacyUrl` | Optional older URL to keep on record. Otherwise `""`. |

Order in the file does not matter. The site sorts by date, newest first.

Example:

```json
{
  "id": "example-memo",
  "title": "Example memo",
  "categories": ["operations"],
  "url": "https://drive.google.com/file/d/FILE_ID/view",
  "version": "v1.0",
  "date": "2026-09-24",
  "type": "PDF",
  "featured": false,
  "flags": [],
  "note": "",
  "embed": "",
  "legacyUrl": ""
}
```

A row badged **Category page** (`generic-wow`) still points at the shared WOW air-documents page. Replace `url` with a direct file link when you have one, and remove that flag.

## Images

Photos already on the site are in `assets/img/`. Resize a new photo before committing it (a hero image around 1600 pixels wide is enough). The home page uses the ramp photo. Station cards use the four unit patches from the previous site.

## Checks

`scripts/check_site.py` checks page structure (one heading, alt text, local files, the document catalog) and requests every outbound link.

```bash
python3 scripts/check_site.py
```

HTTP 404 and 410 fail the check. HTTP 401, 403, and network errors are reported and do not fail it, because a few real links (the currency form, the Auxiliary Manual on uscg.mil) behave that way for scripts. GitHub Actions runs this on pull requests.

## Publish

Merging to `main` runs `.github/workflows/pages.yml`, which deploys with the official GitHub Pages actions.

After the first merge, set **Settings → Pages → Build and deployment → Source** to **GitHub Actions**. That choice appears once the workflow file is on `main`. If the first run failed before the setting was changed, open the Actions tab and run **Deploy GitHub Pages** again.

The site will be at <https://joeego1-dotcom.github.io/auxair-se/>.

Items that still need a decision are listed in `TODO.md`.
