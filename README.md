# Case Review

A small web app for clinicians: log in, see the cases assigned to you, and review a 3D hip model for each case.
Take-home project for the Applications Development Specialist role. All patients are made up.

## Run it

You need Python 3.10 to 3.14. No internet is needed after the `pip install` step.

```
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Then open http://127.0.0.1:8000/ and log in with one of the test logins below.

- Run the tests: `python manage.py test`
- While changing the code, start the server with `DJANGO_DEBUG=1 python manage.py runserver` to get detailed error pages.

## Test logins

| Username | Password | Role | Cases |
|---|---|---|---|
| `dwhitfield` | `hip-demo-2026` | Orthopaedic surgeon | P-1001, P-1002 |
| `sokafor` | `hip-demo-2026` | Radiologist | P-1003, P-1004 |

`python manage.py seed` creates these users and cases. Running it again resets them.

## What it does

- **Login and profile:** log in and out; a profile page with name, role and email, where only the name can be edited.
- **Case list:** a table of the cases assigned to you, each with a Review button.
- **Case review:** the case details and a 3D hip model. Rotate, zoom and pan with the mouse; Reset, Front, Side and Back view buttons; show or hide each bone; an opacity slider; measure a distance in millimetres, with a numbered label on each line.
- **Extras:** a note and a status saved with the case; measurements saved with the case, each with its own number that is never reused; a history of who changed what, and when, down to the numbered measurement.

## Main design decisions

- **Django, with its built-in login.** Passwords, sessions and forgery protection come from Django, so I wrote no security code where a well-tested one already exists.
- **Login is required by default.** Django's login-required middleware protects every page, so a new page is safe even if I forget to mark it. Only the login page is public.
- **One ownership check.** Every address that opens a case calls `get_own_case` in `cases/views.py`. Someone else's case and a case that does not exist give the same "not found" page, so a user cannot learn that another case is there. Each of the four case addresses has a test for this.
- **Pages rendered by Django plus one plain JavaScript file.** There is no build step. The three.js files are saved in the repository, so the viewer works without internet.
- **A real hip model with one file per bone.** That is what makes show/hide per bone simple, and the model is in millimetres, so a measurement is a real distance.
- **Debug mode is off by default.** The "not found" page is the app's own, and no internal details are shown. WhiteNoise serves the CSS, JavaScript and model files.
- **History is written in plain view code** (`record_change`), so it is easy to see when a row is added.
- **Each measurement keeps its own number.** The server assigns it and never reuses it, so the label on the line, the list and the history always mean the same measurement, even after one is deleted.

Where things are: `config/urls.py` lists every address; `accounts/` has the user and the profile page; `cases/` has the cases, the review pages, the tests and the seed command; `templates/` has the pages; `static/viewer.js` is the 3D viewer.

## AI use

I use Claude Code as an AI coding assistant. I defined the spec (architectural decisions, functional requirements, non-functional requirements, edge cases and test cases), then went through the code and the implementation steps one part at a time.

## What I would improve with more time

- Hospital single sign-on in place of local passwords, HTTPS, and automatic log-out after a period without activity.
- A model per case, made from that patient's scans. Here every case shows the same generic model as a public static file; a real patient model would have to go through the same ownership check as the case page.
- Roles that control access, and a screen for assigning cases to clinicians.
- More tools: angle measurement and a cut-through view.
- Browser tests for the 3D viewer. The current tests cover the server side.

## Credits

- [three.js](https://threejs.org/) r187, MIT licence, in `static/vendor/three`.
- Icons: based on [Feather](https://feathericons.com/), MIT licence; the three cube icons are drawn for this app. All are in `templates/icons.html`.
- Hip model: BodyParts3D, © The Database Center for Life Science, licensed under CC Attribution 4.0 International. Details are in `static/models/hip/CREDITS.txt`.
