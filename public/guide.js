// "Help me choose": the robot asks a few questions, one at a time,
// then sends the answers to our backend's /recommend route.
//
// To change a question, edit this list. The code below draws whatever is in it.
// Each option is [value sent to the backend, text shown to the visitor].

const QUESTIONS = [
  {
    name: "want",
    ask: "First question, human. What do you want to watch?",
    options: [
      ["movie", "A movie"],
      ["tv", "A web or TV series"],
      ["anime", "Anime"],
      ["any", "Surprise me"],
    ],
  },
  {
    name: "genres",
    ask: "Which genres do you enjoy? Choose up to three.",
    many: 3,
    options: [
      ["action", "Action"], ["adventure", "Adventure"], ["comedy", "Comedy"],
      ["crime", "Crime"], ["documentary", "Documentary"], ["drama", "Drama"],
      ["family", "Family"], ["fantasy", "Fantasy"], ["history", "History"],
      ["horror", "Horror"], ["mystery", "Mystery"], ["romance", "Romance"],
      ["scifi", "Science fiction"], ["thriller", "Thriller"],
    ],
  },
  {
    name: "era",
    ask: "From which period of human history?",
    options: [
      ["any", "Any time"],
      ["new", "2020 or later"],
      ["2000s", "2000 to 2019"],
      ["classic", "Before 2000"],
    ],
  },
  {
    name: "language",
    ask: "In which original language?",
    skipIf: (answers) => answers.want === "anime",   // our anime is always Japanese
    options: [
      ["any", "Any language"], ["en", "English"], ["hi", "Hindi"], ["ko", "Korean"],
      ["ja", "Japanese"], ["es", "Spanish"], ["fr", "French"],
    ],
  },
  {
    name: "fame",
    ask: "Last question. Something famous, or a hidden gem?",
    options: [
      ["popular", "Popular with everyone"],
      ["hidden", "A hidden gem"],
    ],
  },
];

function drawGuide() {
  const answers = {};
  let step = 0;

  function drawStep() {
    const questions = QUESTIONS.filter((question) => !question.skipIf?.(answers));

    if (step >= questions.length) {
      // Only send answers to questions that were really asked.
      const asked = questions.map(({ name }) => [name, answers[name]]);
      location.hash = `#picks/${new URLSearchParams(asked)}`;
      return;
    }

    const question = questions[step];
    const isLast = step === questions.length - 1;
    setRobot("idle", question.ask);

    const box = element("form", "guide");

    // Filled segments show how far along you are.
    const progress = element("div", "progress");
    progress.setAttribute("role", "img");
    progress.setAttribute("aria-label", `Question ${step + 1} of ${questions.length}`);
    questions.forEach((_, index) => {
      progress.append(element("span", index <= step ? "lit" : ""));
    });

    // The robot already shows the question, so the legend is for screen readers.
    const group = element("fieldset");
    group.append(element("legend", "visually-hidden", question.ask));

    const saved = (answers[question.name] || "").split(",");
    const options = element("div", "options");
    for (const [value, text] of question.options) {
      const label = element("label", "option");
      const choice = element("input");
      choice.type = question.many ? "checkbox" : "radio";
      choice.name = question.name;
      choice.value = value;
      choice.checked = saved.includes(value);
      label.append(choice, element("span", "", text));
      options.append(label);
    }
    group.append(options);

    const buttons = element("div", "guide-buttons");
    if (step > 0) {
      const back = element("button", "text-button", "Previous question");
      back.type = "button";
      back.addEventListener("click", () => { step--; drawStep(); });
      buttons.append(back);
    }
    const next = element("button", "button");
    next.type = "submit";
    buttons.append(next);

    // Runs after every click: updates the button and the "up to three" limit.
    function update() {
      const chosen = options.querySelectorAll("input:checked").length;
      if (isLast) next.textContent = "Show my matches";
      else if (question.many && chosen === 0) next.textContent = "Any genre is fine";
      else next.textContent = "Next question";

      next.disabled = !question.many && chosen === 0;
      if (question.many) {
        for (const choice of options.querySelectorAll("input:not(:checked)")) {
          choice.disabled = chosen >= question.many;
        }
      }
    }
    options.addEventListener("change", update);
    update();

    box.addEventListener("submit", (event) => {
      event.preventDefault();
      const chosen = [...options.querySelectorAll("input:checked")].map((choice) => choice.value);
      answers[question.name] = chosen.join(",");
      step++;
      drawStep();
    });

    box.append(progress, group, buttons);
    content.replaceChildren(box);
    options.querySelector("input:checked, input").focus({ preventScroll: true });
  }

  drawStep();
}


// ---------- The recommendations ----------

// "want=anime&genres=comedy" -> "anime, comedy"
function describeAnswers(params) {
  const words = [];
  for (const question of QUESTIONS) {
    for (const value of (params.get(question.name) || "").split(",")) {
      const option = question.options.find(([id]) => id === value);
      if (option && value !== "any") words.push(option[1]);
    }
  }
  return words.join(", ");
}

function drawPicks(data, params) {
  const parts = [];

  // The "Popular movies" links have no era, so this is only for the questions.
  if (params.has("era")) {
    const summary = element("p", "picks-summary");
    const change = element("a", "", "Change my answers");
    change.href = "#guide";
    const answers = describeAnswers(params);
    summary.append(answers ? `You asked for: ${answers}. ` : "", change);
    parts.push(summary);
  }
  if (data.picks.length > 0) parts.push(cardList(data.picks, "result"));
  content.replaceChildren(...parts);

  const count = data.picks.length;
  const genreCount = (params.get("genres") || "").split(",").filter(Boolean).length;

  if (count === 0) {
    setRobot("idle", "My archives hold nothing with all of those answers. Change one of them and I shall search again.");
  } else if (genreCount > 1 && data.exact_count === 0) {
    setRobot("idle", "Nothing has all your genres at once, so each of these has at least one.");
  } else if (genreCount > 1 && data.exact_count < count) {
    setRobot("idle", `The first ${data.exact_count} have all your genres. The others have at least one.`);
  } else {
    setRobot("idle", `Calculation complete, human. I suggest ${count === 1 ? "this one" : `these ${count}`}.`);
  }
}
