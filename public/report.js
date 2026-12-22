// The full report about one movie, series or anime.
//
// The main facts are drawn first. Your rating, awards and reviews come from
// separate requests, so a slow one never holds up the rest of the page.


function drawReport(title, others = []) {
  const parts = [];

  if (title.backdrop_path) {
    const backdrop = element("img", "backdrop");
    backdrop.alt = "";
    backdrop.src = `${IMAGE_URL}/w1280${title.backdrop_path}`;
    parts.push(backdrop);
  }

  // ----- Poster, title, facts, storyline -----
  const text = element("div", "report-text");
  const heading = element("h1", "", title.title);
  heading.tabIndex = -1;   // lets us move the keyboard focus here below
  text.append(heading);
  if (title.tagline) text.append(element("p", "tagline", title.tagline));

  const facts = [
    ["Type", title.label],
    ["Genre", title.genres.join(", ") || "Not available"],
    [title.kind === "movie" ? "Released" : "First aired", formatDate(title.date)],
  ];
  if (title.kind === "movie") {
    facts.push(["Runtime", formatRuntime(title.runtime)]);
  } else {
    facts.push(["Length", `${plural(title.seasons || 0, "season")}, ${plural(title.episodes || 0, "episode")}`]);
    if (title.status) facts.push(["Status", title.status]);
  }
  facts.push(["TMDB rating", title.rating
    ? `${title.rating.toFixed(1)}/10 from ${plural(title.votes, "vote")}`
    : "Not rated yet"]);

  const storyline = element("p", "storyline");
  const story = title.overview || "No storyline available.";
  text.append(factList(facts), element("h2", "", "Storyline"), storyline);

  const side = element("div", "report-side");
  side.append(
    picture(title.poster_path, "w500", `Poster of ${title.title}`, "No poster"),
    ratingPanel(title),
  );
  const report = element("article", "report");
  report.append(side, text);
  parts.push(report);

  // ----- Crew and awards, side by side -----
  const crew = section("Behind the camera");
  crew.append(title.crew.length > 0
    ? factList(title.crew.map((entry) => [entry.job, entry.names.join(", ")]))
    : element("p", "facts", "No crew information available."));
  const pair = element("div", "pair");
  pair.append(crew, awardsSection(title));
  parts.push(pair);

  parts.push(castSection(title.cast), reviewsSection(title));

  if (title.next.length > 0) {
    const next = section("What to watch next");
    next.append(cardList(title.next, "tile"));
    parts.push(next);
  }

  if (others.length > 0) {
    const more = section("Other titles matching your search");
    more.id = "others";
    more.append(cardList(others.slice(0, 16), "tile"));
    parts.push(more);
  }

  content.replaceChildren(...parts);

  // Longer stories are typed faster, so it never takes more than 3 seconds.
  typeText(storyline, story, Math.max(120, story.length / 3));
  heading.focus({ preventScroll: true });
}


// [["Runtime", "2h 49m"], ...] -> a two-column list
function factList(facts) {
  const list = element("dl", "fact-list");
  for (const [name, value] of facts) {
    list.append(element("dt", "", name), element("dd", "", value));
  }
  return list;
}


function castSection(cast) {
  const node = section("Cast and their roles");
  if (cast.length === 0) {
    node.append(element("p", "facts", "No cast information available."));
    return node;
  }
  const list = element("ul", "cast");
  for (const actor of cast) {
    const item = element("li");
    item.append(
      picture(actor.profile_path, "w185", "", "No photo"),
      element("h3", "", actor.name),
      element("p", "facts", actor.character ? `as ${actor.character}` : "Role not listed"),
    );
    list.append(item);
  }
  node.append(list);
  return node;
}


// ---------- Your rating ----------

// There are no accounts, so each browser gets a random id. localStorage keeps
// it on this computer, even after the browser is closed.
function visitorId() {
  let id = localStorage.getItem("visitor");
  if (!id) {
    // 16 random bytes written as text, e.g. "9f03..."
    id = Array.from(crypto.getRandomValues(new Uint8Array(16)),
      (byte) => byte.toString(16).padStart(2, "0")).join("");
    localStorage.setItem("visitor", id);
  }
  return id;
}

function ratingPanel(title) {
  const path = `/titles/${title.kind}/${title.id}/rating`;

  // <fieldset> + <legend> + radio buttons: the normal HTML way to "pick one".
  // It works with the keyboard and screen readers without extra code.
  const panel = element("fieldset", "rate");
  panel.append(element("legend", "", "Rate it yourself"));

  const cells = element("div", "cells");
  for (let score = 1; score <= 10; score++) {
    const label = element("label");
    const radio = element("input");
    radio.type = "radio";
    radio.name = "score";
    radio.value = score;
    label.append(radio, element("span", "", String(score)));
    cells.append(label);
  }
  const result = element("p", "facts", "Pick a number from 1 to 10.");
  result.setAttribute("role", "status");
  panel.append(cells, result);

  function show(rating) {
    for (const radio of cells.querySelectorAll("input")) {
      radio.checked = Number(radio.value) === rating.mine;
      radio.parentElement.classList.toggle("lit", Number(radio.value) <= (rating.mine || 0));
    }
    const everyone = rating.count > 0
      ? `CineMatch average: ${rating.average.toFixed(1)}/10 from ${plural(rating.count, "rating")}.`
      : "";
    result.textContent = rating.mine
      ? `You gave it ${rating.mine}/10. ${everyone}`
      : `${everyone || "Nobody has rated this here yet."} Pick a number from 1 to 10.`;
  }

  let latest = 0;   // so a slow, older answer cannot replace a newer one
  cells.addEventListener("change", async (event) => {
    const thisClick = ++latest;
    result.textContent = "Saving your rating...";
    try {
      const rating = await askBackend(path, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ visitor: visitorId(), score: Number(event.target.value) }),
      });
      if (thisClick === latest) show(rating);
    } catch (error) {
      if (thisClick === latest) result.textContent = `Your rating was not saved. ${error.message}`;
    }
  });

  askBackend(`${path}?visitor=${visitorId()}`)
    .then((rating) => { if (latest === 0) show(rating); })
    .catch(() => {});   // the panel still works without the old rating

  return panel;
}


// ---------- Awards ----------

function awardsSection(title) {
  const node = section("Awards won");
  const status = element("p", "facts", "Searching the award archives...");
  node.append(status);
  loadAwards(title, status);   // no "await": let it finish on its own
  return node;
}

async function loadAwards(title, status) {
  try {
    const awards = title.wikidata_id ? await getJson(`/awards/${title.wikidata_id}`) : [];
    if (awards.length === 0) {
      status.textContent = "No awards found on Wikidata. Smaller awards are sometimes missing there.";
      return;
    }
    const list = element("ul", "awards");
    for (const award of awards) {
      const item = element("li", "", award.name);
      if (award.year) item.append(element("span", "facts", ` ${award.year}`));
      list.append(item);
    }
    status.replaceWith(list);
    showMore(list, 6, "awards");
  } catch (error) {
    status.textContent = error.message;
  }
}


// ---------- Reviews ----------

function reviewsSection(title) {
  const node = section("Honest reviews", "reviews");
  const status = element("p", "facts", "Collecting human opinions...");
  node.append(status);
  loadReviews(title, node, status);
  return node;
}

async function loadReviews(title, node, status) {
  try {
    const reviews = await getJson(`/titles/${title.kind}/${title.id}/reviews`);
    if (reviews.good.length + reviews.mixed.length + reviews.bad.length === 0) {
      status.textContent = "Nobody has reviewed this on TMDB yet.";
      return;
    }
    status.textContent =
      "Sorted by the score each reviewer gave: 7 or more is good, below 5 is bad. Reviews may contain spoilers.";

    const columns = element("div", "review-columns");
    node.append(columns);
    drawReviews(columns, "Good", "good", reviews.good);
    drawReviews(columns, "Bad", "bad", reviews.bad);
    if (reviews.mixed.length > 0) drawReviews(columns, "Mixed or no score", "mixed", reviews.mixed);
  } catch (error) {
    status.textContent = error.message;
  }
}

function drawReviews(columns, name, className, reviews) {
  const column = element("div", `review-column ${className}`);
  column.append(element("h3", "", `${name} (${reviews.length})`));
  columns.append(column);

  if (reviews.length === 0) {
    column.append(element("p", "facts", `No ${className} reviews yet.`));
    return;
  }

  const list = element("ul", "review-list");
  for (const review of reviews) {
    const item = element("li", "review");
    const by = element("p", "review-by");
    by.append(
      element("strong", "", review.score === null ? "No score" : `${review.score}/10`),
      ` by ${review.author}`,
    );
    const text = element("p", "review-text", review.text);
    item.append(by, text);

    if (review.text.length > 200) {
      text.classList.add("short");
      const button = element("button", "text-button", "Read all");
      button.type = "button";
      button.addEventListener("click", () => {
        const isShort = text.classList.toggle("short");
        button.textContent = isShort ? "Read all" : "Show less";
      });
      item.append(button);
    }
    list.append(item);
  }
  column.append(list);
  showMore(list, 3, "reviews");
}

// Hide everything after the first few items behind a "Show all" button.
function showMore(list, limit, word) {
  const extra = [...list.children].slice(limit);
  if (extra.length === 0) return;

  for (const item of extra) item.hidden = true;
  const button = element("button", "text-button", `Show all ${list.children.length} ${word}`);
  button.type = "button";
  button.addEventListener("click", () => {
    for (const item of extra) item.hidden = false;
    button.remove();
  });
  list.after(button);
}
