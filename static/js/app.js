
document.addEventListener("DOMContentLoaded", function () {

    console.log("LaunchPad is ready!");

    // Format saved interview timestamps for a clear, readable history.
    document.querySelectorAll(".interview-date[data-date]").forEach(function (cell) {
        const rawDate = cell.dataset.date;
        if (!rawDate) return;

        const normalizedDate = rawDate.includes("T")
            ? rawDate
            : rawDate.replace(" ", "T") + "Z";

        const parsedDate = new Date(normalizedDate);

        if (!Number.isNaN(parsedDate.getTime())) {
            cell.textContent = parsedDate.toLocaleString(undefined, {
                year: "numeric",
                month: "short",
                day: "numeric",
                hour: "numeric",
                minute: "2-digit"
            });
        }
    });

    // =====================================
    // 1. APPLICATION SEARCH AND FILTER
    // =====================================

    const applicationSearch =
        document.getElementById("application-search");

    const statusFilter =
        document.getElementById("status-filter");

    const applicationRows =
        document.querySelectorAll(
            "#applications-table .application-row"
        );

    const noSearchResults =
        document.getElementById("no-search-results");

    function filterApplications() {

        if (!applicationSearch || !statusFilter) return;

        const searchText =
            applicationSearch.value.toLowerCase().trim();

        const selectedStatus = statusFilter.value;
        let visibleCount = 0;

        applicationRows.forEach(function (row) {

            const company = row.dataset.company || "";
            const role = row.dataset.role || "";
            const status = row.dataset.status || "";

            const matchesSearch =
                company.includes(searchText) ||
                role.includes(searchText);

            const matchesStatus =
                selectedStatus === "" ||
                status === selectedStatus;

            const shouldShow =
                matchesSearch && matchesStatus;

            row.hidden = !shouldShow;

            if (shouldShow) visibleCount++;
        });

        if (noSearchResults) {
            noSearchResults.hidden = visibleCount !== 0;
        }
    }

    if (applicationSearch) {
        applicationSearch.addEventListener(
            "input",
            filterApplications
        );
    }

    if (statusFilter) {
        statusFilter.addEventListener(
            "change",
            filterApplications
        );
    }


    // =====================================
    // 2. CATEGORISED INTERVIEW QUESTIONS
    // =====================================

    const questionBank = {

        personal: [
            "Tell me about yourself.",
            "What are your greatest strengths?",
            "What is one weakness you are working to improve?",
            "Where do you see yourself in five years?",
            "What motivates you to achieve your goals?",
            "Why did you choose your current course?",
            "What makes you unique?",
            "How would your friends describe you?",
            "What achievement are you most proud of?",
            "How do you respond when you face a new challenge?",
            "What values are important to you in a workplace?",
            "What kind of work environment helps you do your best?"
        ],

        technical: [
            "Which programming languages are you familiar with?",
            "What is the difference between frontend and backend development?",
            "Explain the concept of a database.",
            "What is the purpose of version control?",
            "What is the difference between HTML and CSS?",
            "Explain the concept of an API.",
            "How do you approach debugging a program?",
            "Which technical skill would you like to improve?",
            "How would you explain a technical concept to a beginner?",
            "What is the purpose of testing in software development?",
            "What is the difference between an array and an object?",
            "How do you keep your technical knowledge up to date?"
        ],

        hr: [
            "Why should we hire you?",
            "Why do you want to work with our company?",
            "What do you know about our organisation?",
            "What are your career goals?",
            "How do you handle constructive criticism?",
            "Are you comfortable working in a team?",
            "What are your salary expectations?",
            "Why are you interested in this position?",
            "How would you describe your ideal manager?",
            "What would you hope to accomplish in your first three months?",
            "How do you decide whether a company is a good fit for you?",
            "What questions would you ask us at the end of an interview?"
        ],

        situational: [
            "How would you handle a disagreement with a teammate?",
            "What would you do if you missed an important deadline?",
            "How would you manage multiple tasks with the same deadline?",
            "What would you do if you made a mistake at work?",
            "How would you handle an unhappy client?",
            "What would you do if you did not understand an assigned task?",
            "How would you respond to unexpected changes in a project?",
            "How would you handle pressure during an important assignment?",
            "What would you do if two teammates asked for urgent help at once?",
            "How would you react if your first solution did not work?",
            "What would you do if you noticed a process could be improved?",
            "How would you prioritise quality when working with a tight deadline?"
        ],

        project: [
            "Tell me about a project you have worked on.",
            "What problem does your project solve?",
            "What technologies did you use in your project?",
            "What was your individual contribution?",
            "What challenges did you face while developing your project?",
            "How did you test your project?",
            "What improvements would you make to your project?",
            "What did you learn from completing your project?",
            "How did you decide which features to build first?",
            "How would you explain your project's architecture?",
            "What feedback did you receive about your project?",
            "How would your project handle more users in the future?"
        ],

        behavioural: [
            "Describe a time you worked successfully in a team.",
            "Tell me about a challenge you overcame.",
            "Describe a situation where you showed leadership.",
            "How do you manage your time?",
            "Tell me about a time you received feedback.",
            "Describe a time you had to learn something quickly.",
            "How do you stay organised?",
            "Tell me about a time you helped someone solve a problem.",
            "Describe a time you had to adapt to a change.",
            "Tell me about a time you took responsibility for a mistake.",
            "Describe how you handled competing priorities.",
            "Tell me about a time you contributed an idea to a group."
        ]
    };

    const categorySelect =
        document.getElementById("question-category");

    const questionElement =
        document.getElementById("question");

    const nextButton =
        document.getElementById("next-question");

    const answerBox =
        document.getElementById("answer");

    const evaluateButton =
        document.getElementById("evaluate-answer");

    const feedbackBox =
        document.getElementById("feedback");

    let shuffledQuestions = [];
    let currentIndex = 0;
    let currentQuestion = "";
    let evaluatedCurrentQuestion = false;

    function getSelectedQuestions() {

        const category =
            categorySelect ? categorySelect.value : "all";

        if (category === "all") {
            return Object.values(questionBank).flat();
        }

        return questionBank[category] || [];
    }

    function shuffleQuestions() {

        shuffledQuestions = [...getSelectedQuestions()];

        for (
            let i = shuffledQuestions.length - 1;
            i > 0;
            i--
        ) {

            const j = Math.floor(Math.random() * (i + 1));

            [
                shuffledQuestions[i],
                shuffledQuestions[j]
            ] = [
                shuffledQuestions[j],
                shuffledQuestions[i]
            ];
        }

        // Avoid showing the same question at the boundary between shuffled rounds.
        if (
            shuffledQuestions.length > 1 &&
            shuffledQuestions[0] === currentQuestion
        ) {
            const swapIndex =
                1 + Math.floor(Math.random() * (shuffledQuestions.length - 1));

            [
                shuffledQuestions[0],
                shuffledQuestions[swapIndex]
            ] = [
                shuffledQuestions[swapIndex],
                shuffledQuestions[0]
            ];
        }

        currentIndex = 0;
    }

    function showNextQuestion() {

        if (!questionElement) return;

        if (currentIndex >= shuffledQuestions.length) {
            shuffleQuestions();
        }

        if (shuffledQuestions.length === 0) return;

        currentQuestion =
            shuffledQuestions[currentIndex];

        currentIndex++;

        questionElement.textContent =
            currentQuestion;

        if (answerBox) {
            answerBox.value = "";
        }

        if (feedbackBox) {
            feedbackBox.textContent = "";
        }

        evaluatedCurrentQuestion = false;

        if (evaluateButton) {
            evaluateButton.disabled = false;
            evaluateButton.textContent =
                "Evaluate My Answer";
        }
    }

    if (questionElement && nextButton) {

        shuffleQuestions();
        showNextQuestion();

        nextButton.addEventListener(
            "click",
            showNextQuestion
        );
    }

    if (categorySelect) {

        categorySelect.addEventListener(
            "change",
            function () {

                shuffleQuestions();
                showNextQuestion();

            }
        );
    }


    // =====================================
    // 3. IMPROVED INTERVIEW EVALUATION
    // =====================================

    const answersCount =
        document.getElementById("answers-count");

    const averageScore =
        document.getElementById("average-score");

    const performanceLabel =
        document.getElementById("performance-label");

    const interviewProgress =
        document.getElementById("interview-progress");

    const scoreCard =
        document.querySelector(".score-card[data-total-score]");

    let totalAnswers = answersCount
        ? Number.parseInt(answersCount.textContent, 10) || 0
        : 0;

    let totalScore = scoreCard
        ? Number.parseInt(scoreCard.dataset.totalScore, 10) || 0
        : 0;

    function getAnswerFeedback(answer, question) {

        const lowerAnswer = answer.toLowerCase();
        const words = answer.split(/\s+/).filter(Boolean);
        const wordCount = words.length;

        const category =
            categorySelect ? categorySelect.value : "all";

        let score = 0;
        const strengths = [];
        const improvements = [];

        // 1. ANSWER DEVELOPMENT: 0–25 points

        let lengthScore = 0;

        if (wordCount >= 80) {
            lengthScore = 25;
            strengths.push("You provided a detailed response.");
        } else if (wordCount >= 50) {
            lengthScore = 21;
            strengths.push("Your answer has a useful amount of detail.");
        } else if (wordCount >= 30) {
            lengthScore = 16;
            improvements.push("Develop your explanation with a little more detail.");
        } else if (wordCount >= 15) {
            lengthScore = 10;
            improvements.push("Try expanding your answer with more explanation.");
        } else {
            lengthScore = 5;
            improvements.push("Your answer is very brief. Explain your ideas further.");
        }

        score += lengthScore;


        // 2. RELEVANCE SIGNALS: 0–30 points

        const categoryKeywords = {

            personal: [
                "experience", "strength", "weakness",
                "goal", "learn", "interest", "skill",
                "education", "myself", "motivate"
            ],

            technical: [
                "programming", "code", "database",
                "system", "software", "technology",
                "function", "testing", "development",
                "html", "css", "python", "javascript"
            ],

            hr: [
                "company", "team", "career",
                "opportunity", "work", "growth",
                "contribute", "responsibility",
                "role", "organisation"
            ],

            situational: [
                "would", "first", "solution",
                "communicate", "discuss", "priority",
                "resolve", "plan", "manage",
                "approach", "decision"
            ],

            project: [
                "project", "developed", "built",
                "created", "designed", "technology",
                "feature", "problem", "solution",
                "tested", "implemented"
            ],

            behavioural: [
                "team", "challenge", "experience",
                "situation", "helped", "learned",
                "managed", "responsibility",
                "achieved", "result"
            ]
        };

        const selectedKeywords =
            categoryKeywords[category] ||
            Object.values(categoryKeywords).flat();

        const matchedKeywords =
            selectedKeywords.filter(function (keyword) {
                return lowerAnswer.includes(keyword);
            });

        const relevanceScore =
            Math.min(30, matchedKeywords.length * 5);

        score += relevanceScore;

        if (matchedKeywords.length >= 3) {
            strengths.push("Your answer includes relevant topic-related points.");
        } else {
            improvements.push("Connect your answer more clearly to the question.");
        }


        // 3. EXAMPLES AND EVIDENCE: 0–20 points

        const exampleSignals = [
            "for example",
            "for instance",
            "such as",
            "i worked",
            "i created",
            "i developed",
            "i handled",
            "i experienced",
            "one time",
            "during my",
            "in my project"
        ];

        const hasExample =
            exampleSignals.some(function (signal) {
                return lowerAnswer.includes(signal);
            });

        const hasNumber =
            /\b\d+(\.\d+)?%?\b/.test(answer);

        let exampleScore = 0;

        if (hasExample) {
            exampleScore += 15;
            strengths.push("You included an example or personal experience.");
        } else {
            improvements.push("Include a real example to support your answer.");
        }

        if (hasNumber) {
            exampleScore += 5;
            strengths.push("You included a measurable detail.");
        }

        score += exampleScore;


        // 4. STRUCTURE: 0–15 points

        const structureSignals = [
            "first",
            "then",
            "because",
            "therefore",
            "finally",
            "as a result",
            "consequently",
            "my responsibility",
            "the outcome",
            "i learned"
        ];

        const structureMatches =
            structureSignals.filter(function (signal) {
                return lowerAnswer.includes(signal);
            });

        const structureScore =
            Math.min(15, structureMatches.length * 5);

        score += structureScore;

        if (structureMatches.length >= 2) {
            strengths.push("Your answer shows signs of organised structure.");
        } else {
            improvements.push("Organise your answer into a clear beginning, explanation and conclusion.");
        }


        // 5. CLARITY AND READABILITY: 0–10 points

        const sentences =
            answer.split(/[.!?]+/).filter(function (sentence) {
                return sentence.trim().length > 0;
            });

        let clarityScore = 0;

        if (sentences.length >= 2 && sentences.length <= 8) {
            clarityScore = 10;
            strengths.push("Your response is divided into multiple sentences.");
        } else if (sentences.length > 8) {
            clarityScore = 7;
            improvements.push("Try keeping your response more concise.");
        } else {
            clarityScore = 4;
            improvements.push("Use complete sentences to make your answer easier to follow.");
        }

        score += clarityScore;

        score = Math.min(100, score);

        return {
            score: score,
            wordCount: wordCount,
            strengths: strengths,
            improvements: improvements
        };
    }

    async function evaluateAnswer() {

        if (
            !answerBox ||
            !feedbackBox ||
            !evaluateButton
        ) return;

        if (evaluatedCurrentQuestion) {

            feedbackBox.textContent =
                "You've already evaluated this question. Try the next one!";

            return;
        }

        const answer = answerBox.value.trim();

        if (!answer) {

            feedbackBox.textContent =
                "Please write your answer first!";

            return;
        }

        const result =
            getAnswerFeedback(answer, currentQuestion);

        const score = result.score;

        totalAnswers++;
        totalScore += score;

        const average =
            Math.round(totalScore / totalAnswers);

        evaluatedCurrentQuestion = true;

        if (answersCount) {
            answersCount.textContent = totalAnswers;
        }

        if (averageScore) {
            averageScore.textContent = average + "%";
        }

        if (interviewProgress) {
            interviewProgress.style.width =
                average + "%";
        }

        if (performanceLabel) {

            if (average >= 80) {

                performanceLabel.textContent =
                    "Excellent progress! Keep it up!";

            } else if (average >= 60) {

                performanceLabel.textContent =
                    "Good progress! Keep improving!";

            } else {

                performanceLabel.textContent =
                    "Keep practising. You are getting started!";
            }
        }

        // DISPLAY DETAILED FEEDBACK

        feedbackBox.textContent =
            "PRACTICE EVALUATION\n\n" +
            "Score: " + score + "%\n" +
            "Answer length: " + result.wordCount + " words\n\n" +
            "STRENGTHS:\n" +
            (
                result.strengths.length
                    ? result.strengths.map(item => "✓ " + item).join("\n")
                    : "Keep practising to identify your strengths."
            ) +
            "\n\nAREAS TO IMPROVE:\n" +
            (
                result.improvements.length
                    ? result.improvements.map(item => "• " + item).join("\n")
                    : "Good work! Continue practising and refining your answers."
            ) +
            "\n\nThis is a guided, rule-based practice score. It does not judge the factual correctness of your answer.";

        evaluateButton.disabled = true;
        evaluateButton.textContent = "Saving score...";

        try {

            const response = await fetch("/save_score", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": document.querySelector('meta[name="csrf-token"]')?.content || ""
                },

                body: JSON.stringify({
                    score: score
                })

            });

            if (!response.ok) {
                throw new Error("Could not save score");
            }

            feedbackBox.textContent +=
                "\n\n✓ Your score has been saved!";

        } catch (error) {

            console.error(
                "Score saving error:",
                error
            );

            feedbackBox.textContent +=
                "\n\nWarning: score could not be saved.";

        } finally {

            evaluateButton.textContent =
                "Answer Evaluated";
        }
    }

    if (evaluateButton) {

        evaluateButton.addEventListener(
            "click",
            evaluateAnswer
        );
    }


    // =====================================
    // 4. RESUME BUILDER
    // =====================================

    const resumeForm =
        document.getElementById("resume-form");

    if (resumeForm) {

        function getValue(name) {

            const field =
                resumeForm.querySelector(`[name="${name}"]`);

            return field ? field.value.trim() : "";
        }

        function updatePreview(id, value, fallback) {

            const element =
                document.getElementById(id);

            if (element) {
                element.textContent = value || fallback;
            }
        }


        // =====================================
        // 5. RESUME COMPLETENESS TRACKER
        // =====================================

        let completenessTracker =
            document.getElementById("resume-completeness");

        if (!completenessTracker) {

            completenessTracker =
                document.createElement("div");

            completenessTracker.id =
                "resume-completeness";

            completenessTracker.className =
                "resume-card";

            completenessTracker.innerHTML = `
                <h2>Resume Completeness</h2>

                <p>
                    Complete the important sections to prepare your resume.
                </p>

                <h3 id="completeness-percentage">0% Complete</h3>

                <div class="progress-track">
                    <div
                        class="progress-fill"
                        id="completeness-progress"
                        style="width: 0%;"
                    ></div>
                </div>

                <ul id="completeness-list"></ul>
            `;

            const preview =
                document.querySelector(".resume-preview");

            if (preview) {
                preview.parentNode.insertBefore(
                    completenessTracker,
                    preview
                );
            } else {
                resumeForm.prepend(completenessTracker);
            }
        }


        // =====================================
        // 6. MULTIPLE PROJECTS
        // =====================================

        const projectsContainer =
            document.getElementById("projects-container");

        const addProjectButton =
            document.getElementById("add-project-btn");

        if (projectsContainer && addProjectButton) {

            addProjectButton.addEventListener(
                "click",
                function () {

                    const projectEntry =
                        document.createElement("div");

                    projectEntry.className =
                        "project-entry";

                    projectEntry.innerHTML = `
                        <hr>

                        <label>Project Name</label>

                        <input
                            type="text"
                            name="project_name[]"
                            placeholder="Enter project name"
                        >

                        <label>Project Description</label>

                        <textarea
                            name="project_description[]"
                            rows="4"
                            placeholder="Describe your project"
                        ></textarea>

                        <button
                            type="button"
                            class="remove-project-btn"
                        >
                            Remove Project
                        </button>
                    `;

                    projectsContainer.appendChild(projectEntry);

                    updateResumePreview();
                }
            );

            projectsContainer.addEventListener(
                "click",
                function (event) {

                    if (
                        event.target.classList.contains(
                            "remove-project-btn"
                        )
                    ) {

                        event.target
                            .closest(".project-entry")
                            .remove();

                        updateResumePreview();
                    }
                }
            );
        }


        // =====================================
        // 7. MULTIPLE WORK EXPERIENCES
        // =====================================

        const experienceContainer =
            document.getElementById("experience-container");

        const addExperienceButton =
            document.getElementById("add-experience-btn");

        if (experienceContainer && addExperienceButton) {

            addExperienceButton.addEventListener(
                "click",
                function () {

                    const experienceEntry =
                        document.createElement("div");

                    experienceEntry.className =
                        "experience-entry";

                    experienceEntry.innerHTML = `
                        <hr>

                        <label>Job Title / Internship Role</label>

                        <input
                            type="text"
                            name="experience[]"
                            placeholder="Enter your role"
                        >

                        <label>Company Name</label>

                        <input
                            type="text"
                            name="company_name[]"
                            placeholder="Enter company name"
                        >

                        <label>Experience Description</label>

                        <textarea
                            name="experience_description[]"
                            rows="4"
                            placeholder="Describe your responsibilities"
                        ></textarea>

                        <button
                            type="button"
                            class="remove-experience-btn"
                        >
                            Remove Experience
                        </button>
                    `;

                    experienceContainer.appendChild(
                        experienceEntry
                    );

                    updateResumePreview();
                }
            );

            experienceContainer.addEventListener(
                "click",
                function (event) {

                    if (
                        event.target.classList.contains(
                            "remove-experience-btn"
                        )
                    ) {

                        event.target
                            .closest(".experience-entry")
                            .remove();

                        updateResumePreview();
                    }
                }
            );
        }


        // =====================================
        // 8. MULTIPLE EDUCATION ENTRIES
        // =====================================

        const educationContainer =
            document.getElementById("education-container");

        const addEducationButton =
            document.getElementById("add-education-btn");

        if (educationContainer && addEducationButton) {

            addEducationButton.addEventListener(
                "click",
                function () {

                    const educationEntry =
                        document.createElement("div");

                    educationEntry.className =
                        "education-entry";

                    educationEntry.innerHTML = `
                        <hr>

                        <label>College / University</label>

                        <input
                            type="text"
                            name="college[]"
                            placeholder="College or university name"
                        >

                        <label>Course / Degree</label>

                        <input
                            type="text"
                            name="course[]"
                            placeholder="e.g. BSc Information Technology"
                        >

                        <label>Graduation Year</label>

                        <input
                            type="text"
                            name="graduation_year[]"
                            placeholder="e.g. 2027"
                        >

                        <button
                            type="button"
                            class="remove-education-btn"
                        >
                            Remove Education
                        </button>
                    `;

                    educationContainer.appendChild(
                        educationEntry
                    );

                    updateResumePreview();
                }
            );

            educationContainer.addEventListener(
                "click",
                function (event) {

                    if (
                        event.target.classList.contains(
                            "remove-education-btn"
                        )
                    ) {

                        event.target
                            .closest(".education-entry")
                            .remove();

                        updateResumePreview();
                    }
                }
            );
        }


        // =====================================
        // 9. UPDATE RESUME PREVIEW
        // =====================================

        function updateResumePreview() {

            updatePreview(
                "preview-name",
                getValue("full_name"),
                "Your Name"
            );

            const contact = [
                getValue("email"),
                getValue("phone"),
                getValue("location")
            ].filter(Boolean).join(" | ");

            updatePreview(
                "preview-contact",
                contact,
                "Email | Phone | Location"
            );

            updatePreview(
                "preview-summary",
                getValue("summary"),
                "Your professional summary will appear here."
            );


            // EDUCATION

            const educationEntries =
                educationContainer
                    ? educationContainer.querySelectorAll(
                        ".education-entry"
                    )
                    : [];

            const education =
                Array.from(educationEntries).map(
                    function (entry) {

                        const college =
                            entry.querySelector(
                                '[name="college[]"]'
                            ).value.trim();

                        const course =
                            entry.querySelector(
                                '[name="course[]"]'
                            ).value.trim();

                        const year =
                            entry.querySelector(
                                '[name="graduation_year[]"]'
                            ).value.trim();

                        return [
                            college,
                            course,
                            year
                                ? "Graduation Year: " + year
                                : ""
                        ].filter(Boolean).join("\n");
                    }
                ).filter(Boolean);

            updatePreview(
                "preview-education",
                education.join("\n\n"),
                "Your education details will appear here."
            );


            // SKILLS

            updatePreview(
                "preview-skills",
                getValue("skills"),
                "Your skills will appear here."
            );


            // PROJECTS

            const projectEntries =
                projectsContainer
                    ? projectsContainer.querySelectorAll(
                        ".project-entry"
                    )
                    : [];

            const projects =
                Array.from(projectEntries).map(
                    function (entry) {

                        const name =
                            entry.querySelector(
                                '[name="project_name[]"]'
                            ).value.trim();

                        const description =
                            entry.querySelector(
                                '[name="project_description[]"]'
                            ).value.trim();

                        return [name, description]
                            .filter(Boolean)
                            .join("\n");
                    }
                ).filter(Boolean);

            updatePreview(
                "preview-project",
                projects.join("\n\n"),
                "Your project details will appear here."
            );


            // WORK EXPERIENCE

            const experienceEntries =
                experienceContainer
                    ? experienceContainer.querySelectorAll(
                        ".experience-entry"
                    )
                    : [];

            const experiences =
                Array.from(experienceEntries).map(
                    function (entry) {

                        const role =
                            entry.querySelector(
                                '[name="experience[]"]'
                            ).value.trim();

                        const company =
                            entry.querySelector(
                                '[name="company_name[]"]'
                            ).value.trim();

                        const description =
                            entry.querySelector(
                                '[name="experience_description[]"]'
                            ).value.trim();

                        return [role, company, description]
                            .filter(Boolean)
                            .join("\n");
                    }
                ).filter(Boolean);

            updatePreview(
                "preview-experience",
                experiences.join("\n\n"),
                "Your experience details will appear here."
            );

            updateResumeCompleteness();
        }


        // =====================================
        // 10. RESUME COMPLETENESS CALCULATION
        // =====================================

        function updateResumeCompleteness() {

            const percentageElement =
                document.getElementById(
                    "completeness-percentage"
                );

            const progressElement =
                document.getElementById(
                    "completeness-progress"
                );

            const listElement =
                document.getElementById(
                    "completeness-list"
                );

            if (
                !percentageElement ||
                !progressElement ||
                !listElement
            ) return;

            const educationComplete =
                Array.from(
                    educationContainer
                        ? educationContainer.querySelectorAll(
                            ".education-entry"
                        )
                        : []
                ).some(function (entry) {

                    return (
                        entry.querySelector(
                            '[name="college[]"]'
                        ).value.trim() &&
                        entry.querySelector(
                            '[name="course[]"]'
                        ).value.trim()
                    );
                });

            const projectsComplete =
                Array.from(
                    projectsContainer
                        ? projectsContainer.querySelectorAll(
                            ".project-entry"
                        )
                        : []
                ).some(function (entry) {

                    return (
                        entry.querySelector(
                            '[name="project_name[]"]'
                        ).value.trim() &&
                        entry.querySelector(
                            '[name="project_description[]"]'
                        ).value.trim()
                    );
                });

            const sections = [

                {
                    name: "Personal Information",
                    complete: Boolean(
                        getValue("full_name") &&
                        getValue("email")
                    )
                },

                {
                    name: "Education",
                    complete: educationComplete
                },

                {
                    name: "Skills",
                    complete: Boolean(getValue("skills"))
                },

                {
                    name: "Projects",
                    complete: projectsComplete
                }

            ];

            const completed =
                sections.filter(
                    section => section.complete
                ).length;

            const percentage =
                Math.round(
                    (completed / sections.length) * 100
                );

            percentageElement.textContent =
                percentage + "% Complete";

            progressElement.style.width =
                percentage + "%";

            listElement.innerHTML = "";

            sections.forEach(function (section) {

                const item =
                    document.createElement("li");

                item.textContent =
                    (section.complete ? "✓ " : "○ ") +
                    section.name;

                listElement.appendChild(item);
            });
        }


        // =====================================
        // 11. LIVE RESUME PREVIEW
        // =====================================

        resumeForm.addEventListener(
            "input",
            updateResumePreview
        );

        updateResumePreview();


        // =====================================
        // 12. RESUME PDF DOWNLOAD
        // =====================================

        const generateResumeBtn =
            document.getElementById(
                "generate-resume-btn"
            );

        const resumeSuccessMessage =
            document.getElementById(
                "resume-success-message"
            );

        if (
            generateResumeBtn &&
            resumeSuccessMessage
        ) {

            resumeForm.addEventListener(
                "submit",
                async function (event) {

                    event.preventDefault();

                    generateResumeBtn.disabled = true;

                    generateResumeBtn.textContent =
                        "Generating Resume...";

                    resumeSuccessMessage.style.display =
                        "block";

                    resumeSuccessMessage.style.color =
                        "#24483f";

                    resumeSuccessMessage.textContent =
                        "Please wait while your resume is being generated...";

                    try {

                        const response = await fetch(
                            resumeForm.action,
                            {
                                method: "POST",
                                body: new FormData(resumeForm)
                            }
                        );

                        if (!response.ok) {
                            throw new Error(
                                "Resume generation failed."
                            );
                        }

                        const contentType =
                            response.headers.get(
                                "content-type"
                            ) || "";

                        if (
                            !contentType.includes(
                                "application/pdf"
                            )
                        ) {
                            throw new Error(
                                "The server did not return a PDF."
                            );
                        }

                        const pdfBlob =
                            await response.blob();

                        if (pdfBlob.size === 0) {
                            throw new Error(
                                "The generated PDF is empty."
                            );
                        }

                        const downloadURL =
                            window.URL.createObjectURL(
                                pdfBlob
                            );

                        const downloadLink =
                            document.createElement("a");

                        downloadLink.href = downloadURL;

                        const studentName =
                            getValue("full_name") || "Student";

                        const safeFileName =
                            studentName
                                .replace(/[^a-z0-9]/gi, "_")
                                .replace(/_+/g, "_");

                        downloadLink.download =
                            safeFileName + "_Resume.pdf";

                        document.body.appendChild(
                            downloadLink
                        );

                        downloadLink.click();
                        downloadLink.remove();

                        window.URL.revokeObjectURL(
                            downloadURL
                        );

                        resumeSuccessMessage.style.color =
                            "#24483f";

                        resumeSuccessMessage.textContent =
                            "✓ Your resume has been generated successfully! Check your Downloads folder.";

                    } catch (error) {

                        console.error(
                            "Resume download error:",
                            error
                        );

                        resumeSuccessMessage.style.color =
                            "#a65f50";

                        resumeSuccessMessage.textContent =
                            "Something went wrong while generating your resume. Please try again.";

                    } finally {

                        generateResumeBtn.disabled = false;

                        generateResumeBtn.textContent =
                            "Generate My Resume PDF";
                    }
                }
            );
        }


        // =====================================
        // 13. CLEAR RESUME FORM
        // =====================================

        const clearResumeBtn =
            document.getElementById(
                "clear-resume-btn"
            );

        if (clearResumeBtn) {

            clearResumeBtn.addEventListener(
                "click",
                function () {

                    const confirmClear =
                        window.confirm(
                            "Are you sure you want to clear all resume details?"
                        );

                    if (!confirmClear) return;

                    resumeForm.reset();

                    [
                        projectsContainer,
                        experienceContainer,
                        educationContainer
                    ].forEach(function (container) {

                        if (!container) return;

                        while (container.children.length > 1) {
                            container.lastElementChild.remove();
                        }
                    });

                    updateResumePreview();

                    if (resumeSuccessMessage) {

                        resumeSuccessMessage.style.display =
                            "none";

                        resumeSuccessMessage.textContent = "";
                    }
                }
            );
        }

    }

    console.log(
        "All LaunchPad features loaded successfully!"
    );

});
