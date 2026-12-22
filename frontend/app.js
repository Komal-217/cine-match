// The heart of the website: decides what to show.
//
//   1. The address bar says what to show:
//        (nothing)               -> home
//        #search/inception       -> report of the best match
//        #movie/157336           -> report of one movie
//        #tv/1396                -> report of one series or anime
//        #guide                  -> the questions
//        #picks/want=anime&...   -> recommendations
//   2. When the address changes, showPage() runs.
//   3. It asks our FastAPI backend for data and draws it inside <main>.
//
// Because every view has its own address, the browser's Back button,
// refresh and bookmarks all work.

const GREETING = "Greetings, human. I am CINE-01. Name a title and I shall analyse it, or let me choose for you.";

const form = document.getElementById("search-form");
const input = document.getElementById("search-input");
const content = document.getElementById("content");

let pageNumber = 0;    // goes up by one every time the page changes

async function showPage() {
  // If the visitor moves on while we wait for an answer, the number no longer
  // matches, and we throw the old answer away.
  const thisPage = ++pageNumber;
  const isOld = () => thisPage !== pageNumber;

  // "#movie/157336" -> view "movie", value "157336"
  const address = location.hash.slice(1);
  const [view, ...rest] = address.split("/");
  const value = rest.join("/");

  content.replaceChildren();
  document.title = "CineMatch";
  document.body.dataset.view = view || "home";
  window.scrollTo(0, 0);

  try {
    if (view === "search" && value) {
      const query = decodeURIComponent(value);
      input.value = query;
      setRobot("scanning", `Scanning the archives for "${query}"...`);

      const found = await getJson(`/titles?query=${encodeURIComponent(query)}`);
      if (isOld()) return;
      if (!found.best) {
        setRobot("idle", `No match for "${query}". Check the spelling or try another title, human.`);
        return;
      }

      const title = await getJson(`/titles/${found.best.kind}/${found.best.id}`);
      if (isOld()) return;
      drawReport(title, found.others);
      document.title = `${title.title} | CineMatch`;
      setRobot("idle", `Match found: ${title.title}. Here is my full report.`);
      if (found.others.length > 0) content.prepend(notThisOne());

    } else if ((view === "movie" || view === "tv") && /^\d+$/.test(value)) {
      setRobot("scanning", "Analysing this title...");

      const title = await getJson(`/titles/${view}/${value}`);
      if (isOld()) return;
      drawReport(title);
      document.title = `${title.title} | CineMatch`;
      setRobot("idle", `Analysis complete. Here is my full report on ${title.title}.`);

    } else if (view === "guide") {
      drawGuide();

    } else if (view === "picks") {
      const params = new URLSearchParams(value);
      setRobot("scanning", "Calculating the best matches for you...");

      const data = await getJson(`/recommend?${params}`);
      if (isOld()) return;
      drawPicks(data, params);

    } else {
      document.body.dataset.view = "home";
      input.value = "";
      setRobot("idle", GREETING);
    }

  } catch (error) {
    if (isOld()) return;
    setRobot("error", error.message);

    const retry = element("button", "button", "Try again");
    retry.type = "button";
    retry.addEventListener("click", showPage);
    const box = element("p", "retry");
    box.append(retry);
    content.replaceChildren(box);
  }
}

// Two titles can share a name, so give people a quick way to the others.
function notThisOne() {
  const line = element("p", "not-this", "Not the one you meant? ");
  const button = element("button", "text-button", "See the other matches");
  button.type = "button";
  button.addEventListener("click", () => {
    document.getElementById("others").scrollIntoView();
    document.querySelector("#others a").focus({ preventScroll: true });
  });
  line.append(button);
  return line;
}


// ---------- Events: when to run the code above ----------

form.addEventListener("submit", (event) => {
  event.preventDefault();   // stop the browser from reloading the page

  const query = input.value.trim();
  if (!query) {
    setRobot("error", "Type a name first, human.");
    input.focus();
    return;
  }

  const address = `#search/${encodeURIComponent(query)}`;
  if (location.hash === address) {
    showPage();                 // same search again: the address does not change
  } else {
    location.hash = address;    // this triggers "hashchange" below
  }
});

window.addEventListener("hashchange", showPage);

showPage();   // draw the first page
