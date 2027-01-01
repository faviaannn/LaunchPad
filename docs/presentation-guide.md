# LaunchPad — Portfolio Presentation and Demo Guide

## 30-second introduction

"LaunchPad is a web-based placement assistant I built to help students manage their placement journey in one place. It brings together application tracking, skills management, interview practice, resume creation and placement analytics. I built the backend with Python and Flask, used HTML, CSS and JavaScript for the interface, and PostgreSQL for the deployed application."

## Suggested five-minute live demo

Use a demo account with fictional sample data. Do not display private information.

| Time | Screen | Demonstration |
| --- | --- | --- |
| 0:00–0:30 | Login | Explain that each student signs in to a personal workspace. |
| 0:30–1:15 | Dashboard | Point out application, interview, selection and skills summaries. |
| 1:15–2:00 | Applications | Add a fictional application, change its status and show search/filtering. |
| 2:00–2:35 | Skills | Add a skill and choose a proficiency level. |
| 2:35–3:25 | Interview Prep | Choose a category, answer a question, review rule-based feedback and saved score history. |
| 3:25–4:20 | Resume Builder | Show form sections and generate a PDF. If available, demonstrate upload/download. |
| 4:20–5:00 | Analytics | Explain how saved records become a quick progress overview, then describe the deployed architecture. |

### Before presenting
- Open the live app and sign in to the demo account before the review.
- Check that Render has started; a free instance may need time to wake after inactivity.
- Use fictional company names and sample records.
- Prepare a sample PDF/DOCX containing no personal data.
- Keep a few screenshots available in case the network is unreliable.
- Never show browser-saved passwords, environment variables, database consoles or secret values.

## Technical explanations to practise

**Why Flask?**  
"Flask is lightweight and lets me define routes and application logic clearly in Python. It was a good fit for building a full-stack project while keeping the backend understandable."

**Why PostgreSQL in production and SQLite locally?**  
"SQLite makes local setup simple because it does not require a separate database server. For deployment, I used PostgreSQL as the managed relational database. The app selects the database connection using the DATABASE_URL environment variable."

**How are accounts protected?**  
"Passwords are stored as hashes using Werkzeug rather than plain text. Authenticated routes check the session, and POST requests require a session-bound CSRF token. The production secret key is supplied through the hosting environment."

**How does resume storage survive redeployment?**  
"Uploaded resume bytes are stored in the database rather than only on the web server's local filesystem. The deployed workflow was checked by downloading an already-uploaded resume after a redeployment."

**How is interview feedback calculated?**  
"The current evaluator is rule-based. It looks at signals such as answer length, relevant terms and answer structure. It is practice guidance, not an AI assessment or a check of factual accuracy."

**What would you improve next?**  
"I would add browser-based end-to-end tests, PostgreSQL integration tests in CI, accessibility refinements and potentially external object storage if resume volume grows."

## Common review questions

**What problem does LaunchPad solve?**  
Students often use separate tools to track applications, skills, interview practice and resumes. LaunchPad brings these placement tasks into one workspace.

**What happens when a student adds an application?**  
The Flask route validates the submitted fields and saves the record with the current account association. The dashboard then displays updated progress.

**What is JavaScript used for?**  
It handles browser interactions such as filtering application rows and selecting interview questions.

**What does the database store?**  
Accounts, applications, skills, interview scores, profile details and uploaded resume files.

**What was a challenging technical issue?**  
"Making uploaded resumes persistent on a hosted service. A web server's local filesystem may be replaced during redeployment, so I stored uploaded file bytes in the database and then verified that an existing file could still be downloaded after a redeployment."

**How is the project tested?**  
"GitHub Actions runs the pytest suite and checks Python syntax on pushes and pull requests to main. I also manually exercised the main live workflows."

**What are the limitations?**  
"Interview feedback is heuristic rather than AI-based. The project would benefit from broader automated browser testing and a dedicated accessibility review."

## Closing statement

"Building LaunchPad helped me connect frontend development, backend routing, database design, authentication, file handling, deployment and testing in one practical application. I also learned that deploying a feature is not the end of the work — it needs to be checked in the live environment."
